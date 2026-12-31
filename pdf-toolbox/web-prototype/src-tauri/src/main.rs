#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::env;
use std::io::{BufRead, BufReader};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::{Arc, Mutex};

use tauri::{Manager, RunEvent, WebviewUrl, WebviewWindowBuilder};
use url::Url;

struct Sidecar(Arc<Mutex<Option<Child>>>);

const HANDSHAKE_PREFIX: &str = "PDFBOX_WEB_BRIDGE_URL ";

/// Resolve (python, server.py) in priority order: env overrides, bundled runtime, dev venv.
fn locate_runtime(resource_dir: &Path) -> Option<(PathBuf, PathBuf)> {
    if let (Ok(py), Ok(server)) = (env::var("PDFBOX_PYTHON"), env::var("PDFBOX_SERVER")) {
        let py = PathBuf::from(py);
        let server = PathBuf::from(server);
        if py.is_file() && server.is_file() {
            return Some((py, server));
        }
    }

    let bundled_py = resource_dir.join("runtime").join("python.exe");
    let bundled_server = resource_dir.join("server.py");
    if bundled_py.is_file() && bundled_server.is_file() {
        return Some((bundled_py, bundled_server));
    }

    let mut roots: Vec<PathBuf> = Vec::new();
    if let Ok(root) = env::var("PDFBOX_ROOT") {
        roots.push(PathBuf::from(root));
    }
    if let Ok(cwd) = env::current_dir() {
        roots.push(cwd);
    }
    if let Ok(exe) = env::current_exe() {
        roots.extend(exe.ancestors().take(8).map(|p| p.to_path_buf()));
    }
    for root in roots {
        let python = [
            root.join("web-prototype/.venv/Scripts/python.exe"),
            root.join(".venv/Scripts/python.exe"),
            root.join("pdf-toolbox/.venv/Scripts/python.exe"),
        ]
        .into_iter()
        .find(|p| p.is_file());
        let server = [
            root.join("web-prototype/server.py"),
            root.join("server.py"),
            root.join("pdf-toolbox/web-prototype/server.py"),
        ]
        .into_iter()
        .find(|p| p.is_file());
        if let (Some(py), Some(server)) = (python, server) {
            return Some((py, server));
        }
    }
    None
}

/// Start the Python bridge on an ephemeral port and read its handshake URL.
fn spawn_sidecar(python: &Path, server: &Path) -> std::io::Result<(Child, Url)> {
    let mut cmd = Command::new(python);
    cmd.arg(server)
        .arg("--port")
        .arg("0")
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null());
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x0800_0000); // CREATE_NO_WINDOW
    }
    let mut child = cmd.spawn()?;
    let stdout = child.stdout.take().ok_or_else(|| {
        std::io::Error::new(std::io::ErrorKind::Other, "sidecar stdout unavailable")
    })?;
    let mut line = String::new();
    BufReader::new(stdout).read_line(&mut line)?;
    let raw = line.trim().strip_prefix(HANDSHAKE_PREFIX).ok_or_else(|| {
        std::io::Error::new(
            std::io::ErrorKind::InvalidData,
            format!("unexpected sidecar handshake: {line:?}"),
        )
    })?;
    let mut url = Url::parse(raw)
        .map_err(|e| std::io::Error::new(std::io::ErrorKind::InvalidData, e))?;
    url.set_query(Some("shell=desktop"));
    Ok((child, url))
}

fn main() {
    #[cfg(windows)]
    if env::var_os("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS").is_none() {
        // Some Windows/VM GPU stacks break WebView2 compositing; software rendering is reliable here.
        env::set_var("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", "--disable-gpu --no-sandbox");
    }

    let app = tauri::Builder::default()
        .setup(|app| {
            let resource_dir = app.path().resource_dir()?;
            let (python, server) = locate_runtime(&resource_dir).ok_or_else(|| {
                std::io::Error::new(
                    std::io::ErrorKind::NotFound,
                    "Python runtime not found. Set PDFBOX_PYTHON and PDFBOX_SERVER, or bundle runtime/.",
                )
            })?;
            let (child, url) = spawn_sidecar(&python, &server)?;
            app.manage(Sidecar(Arc::new(Mutex::new(Some(child)))));
            WebviewWindowBuilder::new(app, "main", WebviewUrl::External(url))
                .title("PDF Toolbox")
                .inner_size(1360.0, 860.0)
                .min_inner_size(960.0, 640.0)
                .center()
                .build()?;
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("PDF Toolbox desktop shell failed to build");

    app.run(|app, event| {
        if matches!(event, RunEvent::Exit) {
            if let Some(state) = app.try_state::<Sidecar>() {
                if let Ok(mut guard) = state.0.lock() {
                    if let Some(mut child) = guard.take() {
                        let _ = child.kill();
                        let _ = child.wait();
                    }
                }
            }
        }
    });
}
