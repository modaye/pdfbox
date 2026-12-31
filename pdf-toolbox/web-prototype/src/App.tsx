import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  ArrowLeft, ChevronRight, Clock, ExternalLink, FileText, FolderOpen,
  History, Search, Wrench, X,
} from 'lucide-react'
import { api, type Group, type Preview, type TaskRecord, type ToolBrief, type ToolDetail } from './api'
import { NAV_ICONS, toolIcon } from './icons'
import { CommandPalette } from './components/CommandPalette'
import { SchemaForm } from './components/SchemaForm'

const DESKTOP = new URLSearchParams(window.location.search).get('shell') === 'desktop'

function formatSize(bytes: number): string {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`
}

function statusText(status: TaskRecord['status']): string {
  return status === 'succeeded' ? '已完成' : status === 'failed' ? '失败' : '进行中'
}

function riskText(risk: ToolBrief['risk']): string {
  return risk === 'critical' ? '严重风险' : risk === 'high' ? '高风险' : risk === 'medium' ? '需确认' : '低风险'
}

interface ResultPanelProps {
  task: TaskRecord | null
  preview: Preview | null
  toolTitle: string
  onOpenArtifact: (path: string) => void
  onAllTasks?: () => void
  compact?: boolean
}

function ResultPanel({ task, preview, toolTitle, onOpenArtifact, onAllTasks, compact }: ResultPanelProps) {
  return (
    <div className={`result-panel ${compact ? 'compact' : ''}`}>
      <div className="result-head">
        <h2>执行结果</h2>
        {onAllTasks && <button className="btn btn-quiet" onClick={onAllTasks}>全部任务 <ChevronRight size={14} /></button>}
      </div>
      {!task ? (
        <div className="empty small">
          <Clock size={20} />
          <h3>还没有运行结果</h3>
          <p>配置参数并运行工具后，产物与预览会出现在这里</p>
        </div>
      ) : (
        <div className="result-body">
          <div className="result-title">
            <strong>{toolTitle}</strong>
            <span className={`badge ${task.status}`}>{statusText(task.status)}</span>
          </div>
          <p className="result-detail">{task.detail}</p>
          {task.error && <div className="error-box">{task.error.code} · {task.error.message}</div>}
          {preview?.image && (
            <div className="paper-preview">
              <img src={preview.image} alt="PDF 产物预览" />
            </div>
          )}
          {(preview || task.artifacts.length > 0) && (
            <div className="meta-grid">
              <div><span>任务 ID</span><strong>{task.id}</strong></div>
              {preview && <div><span>页数</span><strong>{preview.page_count ?? '—'}</strong></div>}
              {preview && <div><span>大小</span><strong>{formatSize(preview.size)}</strong></div>}
              <div><span>文件数</span><strong>{task.artifacts.length}</strong></div>
              {preview && <div style={{ gridColumn: '1 / -1' }}><span>SHA-256</span><strong>{preview.sha256.slice(0, 40)}…</strong></div>}
            </div>
          )}
          {task.artifacts.map((a) => (
            <button key={a.path} className="btn btn-secondary artifact-btn" onClick={() => onOpenArtifact(a.path)}>
              <FolderOpen size={15} /> 打开 {a.name} <ExternalLink size={13} />
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

export default function App() {
  const [groups, setGroups] = useState<Group[]>([])
  const [tools, setTools] = useState<ToolBrief[]>([])
  const [selectedToolId, setSelectedToolId] = useState<string | null>(() => {
    const hash = window.location.hash.replace(/^#/, '')
    return hash.startsWith('tool/') ? decodeURIComponent(hash.slice(5)) : null
  })
  const [detail, setDetail] = useState<ToolDetail | null>(null)
  const [query, setQuery] = useState('')
  const [activeGroup, setActiveGroup] = useState('all')
  const [tasks, setTasks] = useState<TaskRecord[]>([])
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null)
  const [preview, setPreview] = useState<Preview | null>(null)
  const [drawerOpen, setDrawerOpen] = useState(() => window.location.hash === '#tasks')
  const [defaultOutput, setDefaultOutput] = useState('')
  const [currentDoc, setCurrentDoc] = useState('')
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [runError, setRunError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [status, setStatus] = useState(DESKTOP ? '就绪 · 桌面应用' : '就绪 · 本地工具箱')

  const refreshTasks = useCallback(async () => {
    try { setTasks(await api.tasks()) } catch { /* bridge not ready */ }
  }, [])

  useEffect(() => {
    api.health().then((h) => setDefaultOutput(h.default_output)).catch(() => setDefaultOutput(''))
    api.groups().then(setGroups).catch(() => setGroups([]))
    api.tools().then(setTools).catch((e) => setStatus(`加载失败：${e}`))
    refreshTasks()
  }, [refreshTasks])

  useEffect(() => {
    if (tasks.some((t) => t.status === 'running')) {
      const timer = window.setInterval(refreshTasks, 700)
      return () => window.clearInterval(timer)
    }
  }, [tasks, refreshTasks])

  useEffect(() => {
    const hash = selectedToolId ? `#tool/${encodeURIComponent(selectedToolId)}` : drawerOpen ? '#tasks' : '#'
    if (window.location.hash !== hash) window.history.replaceState(null, '', hash)
  }, [selectedToolId, drawerOpen])

  useEffect(() => {
    if (!selectedToolId) { setDetail(null); return }
    api.tool(selectedToolId).then((d) => { setDetail(d); setRunError(null) }).catch((e) => setStatus(String(e)))
  }, [selectedToolId])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault(); setPaletteOpen(true)
      }
      if (e.key === 'Escape') { setPaletteOpen(false); setDrawerOpen(false) }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const toolMap = useMemo(() => new Map(tools.map((t) => [t.id, t])), [tools])
  const selectedTask = useMemo(
    () => tasks.find((t) => t.id === selectedTaskId) || tasks[0] || null,
    [tasks, selectedTaskId],
  )

  useEffect(() => {
    const pdf = selectedTask?.artifacts.find((a) => a.name.toLowerCase().endsWith('.pdf'))
    if (!pdf) { setPreview(null); return }
    api.preview(pdf.path, 0).then(setPreview).catch(() => setPreview(null))
  }, [selectedTask?.id, selectedTask?.status])

  const filteredTools = useMemo(() => {
    const q = query.trim().toLowerCase()
    return tools.filter((t) => {
      if (activeGroup !== 'all' && t.group !== activeGroup) return false
      if (!q) return true
      return `${t.title} ${t.description} ${t.id} ${t.group_title} ${t.catalog_refs.join(' ')}`.toLowerCase().includes(q)
    })
  }, [tools, query, activeGroup])

  const groupedTools = useMemo(() => {
    const map = new Map<string, ToolBrief[]>()
    for (const g of groups) map.set(g.key, [])
    for (const t of filteredTools) {
      if (!map.has(t.group)) map.set(t.group, [])
      map.get(t.group)!.push(t)
    }
    return groups
      .map((g) => ({ group: g, items: map.get(g.key) || [] }))
      .filter((entry) => entry.items.length > 0)
  }, [groups, filteredTools])

  const running = tasks.filter((t) => t.status === 'running').length

  function openTool(id: string) {
    setSelectedToolId(id)
    setPaletteOpen(false)
    setDrawerOpen(false)
    setStatus(`已取出工具：${toolMap.get(id)?.title || id}`)
  }

  async function pickDocument() {
    try {
      const res = await api.pick('file', '打开 PDF 文档', 'pdf')
      if (res.path) {
        setCurrentDoc(res.path)
        setStatus(`已载入 ${res.path.split(/[\\/]/).pop()}`)
      }
    } catch (e) { setStatus(String(e)) }
  }

  async function run(params: Record<string, unknown>) {
    if (!detail) return
    setSubmitting(true)
    setRunError(null)
    try {
      const { task_id } = await api.run(detail.tool.id, params)
      setSelectedTaskId(task_id)
      setStatus('已提交到本地执行内核')
      await refreshTasks()
    } catch (e) {
      setRunError(String(e))
    } finally {
      setSubmitting(false)
    }
  }

  async function openArtifact(path: string) {
    try { await api.open(path); setStatus('已用系统程序打开产物') }
    catch (e) { setStatus(String(e)) }
  }

  const Nav = NAV_ICONS as Record<string, typeof Wrench>
  const activeTask = selectedTask
  const activeTaskTitle = activeTask ? toolMap.get(activeTask.tool_id)?.title || activeTask.tool_id : ''

  return (
    <div className="app">
      <nav className="rail" aria-label="主导航">
        <button className="rail-item active" title="工具箱">
          <Nav.workbench size={20} />
          <span>工具箱</span>
        </button>
        <button className={`rail-item ${drawerOpen ? 'active' : ''}`} title="任务记录" onClick={() => setDrawerOpen(true)}>
          <History size={20} />
          <span>任务</span>
          {running > 0 && <span className="rail-badge" />}
        </button>
        <div className="rail-spacer" />
        <div className="rail-offline"><span className="dot" /><span>离线</span></div>
      </nav>

      <div className="shell">
        <header className="topbar">
          <div className="brand">
            <div className="brand-mark"><FileText size={17} /></div>
            <div>
              <div className="brand-name">PDF Toolbox</div>
              <div className="brand-sub">{DESKTOP ? '本地工具箱 · 桌面版' : '本地工具箱 · Web 版'}</div>
            </div>
          </div>
          <div className="vrule" />
          <div className={`topbar-title ${currentDoc ? '' : 'empty'}`}>
            {currentDoc || `${tools.length} 件工具 · 全部在本机离线运行，源文件保持不变`}
          </div>
          <button className="btn btn-quiet" onClick={() => setPaletteOpen(true)}>
            <Search size={15} /> 搜索工具 <span className="kbd">Ctrl+K</span>
          </button>
          <button className="btn btn-primary" onClick={pickDocument}>打开 PDF</button>
        </header>

        <main className="toolbox">
          <aside className="catalog">
            <div className="catalog-head">
              <div className="row">
                <h2>工具目录</h2>
                <span className="meta">{filteredTools.length} / {tools.length}</span>
              </div>
              <div className="search">
                <Search size={16} />
                <input value={query} placeholder="搜索工具、用途或编号…" onChange={(e) => setQuery(e.target.value)} />
                {query && <button onClick={() => setQuery('')}><X size={14} /></button>}
              </div>
            </div>

            <div className="group-nav">
              <button className={`group-nav-item ${activeGroup === 'all' ? 'active' : ''}`} onClick={() => setActiveGroup('all')}>
                <span>全部工具</span><span className="count">{tools.length}</span>
              </button>
              {groups.map((g) => (
                <button key={g.key} className={`group-nav-item ${activeGroup === g.key ? 'active' : ''}`} onClick={() => setActiveGroup(g.key)}>
                  <span>{g.title}</span><span className="count">{g.count}</span>
                </button>
              ))}
            </div>

            <div className="tool-list">
              {filteredTools.map((tool) => {
                const Icon = toolIcon(tool)
                return (
                  <button
                    key={tool.id}
                    className={`tool-item ${selectedToolId === tool.id ? 'active' : ''}`}
                    onClick={() => openTool(tool.id)}
                    title={tool.description}
                  >
                    <span className="tool-icon"><Icon size={17} /></span>
                    <span className="copy"><strong>{tool.title}</strong><span>{tool.description}</span></span>
                    {tool.risk !== 'low' && <span className={`risk-dot risk-${tool.risk}`} title={riskText(tool.risk)} />}
                  </button>
                )
              })}
              {filteredTools.length === 0 && <div className="empty small"><h3>没有匹配的工具</h3><p>换一个关键词或分组</p></div>}
            </div>
          </aside>

          <section className="stage">
            {selectedToolId && detail ? (
              <div className="workbench">
                <div className="ws-head">
                  <button className="back-btn" onClick={() => setSelectedToolId(null)}>
                    <ArrowLeft size={16} /> 工具箱
                  </button>
                  <div className="tool-icon lg">{(() => { const Icon = toolIcon(detail.tool); return <Icon size={24} /> })()}</div>
                  <div className="copy">
                    <h1>{detail.tool.title}</h1>
                    <p>{detail.tool.description}</p>
                  </div>
                  <div className="ws-meta">
                    <span className={`risk-label ${detail.tool.risk}`}>{riskText(detail.tool.risk)}</span>
                    <span>{detail.tool.id}</span>
                    <span>{detail.tool.catalog_refs.join(' · ')}</span>
                  </div>
                </div>
                <div className="workbench-grid">
                  <div className="form-col">
                    <SchemaForm
                      key={detail.tool.id}
                      detail={detail}
                      onRun={run}
                      error={runError}
                      running={submitting}
                      onReset={() => setRunError(null)}
                      defaultOutput={defaultOutput}
                      defaultSourcePath={currentDoc}
                    />
                  </div>
                  <aside className="result-col">
                    <ResultPanel
                      task={activeTask}
                      preview={preview}
                      toolTitle={activeTaskTitle}
                      onOpenArtifact={openArtifact}
                      onAllTasks={() => setDrawerOpen(true)}
                    />
                  </aside>
                </div>
              </div>
            ) : (
              <div className="overview">
                <div className="overview-head">
                  <div>
                    <h1>工具箱</h1>
                    <p>选一件工具开始 · 所有处理都在本机完成，不上传任何文件</p>
                  </div>
                  <div className="overview-stat">
                    <strong>{groups.length}</strong> 个分组 · <strong>{tools.length}</strong> 件工具
                  </div>
                </div>
                {groupedTools.map(({ group, items }) => (
                  <section className="overview-section" key={group.key}>
                    <div className="group-head">
                      <h2>{group.title}</h2>
                      <span className="subtitle">{group.subtitle}</span>
                      <span className="count">{items.length} 件</span>
                    </div>
                    <div className="tool-grid">
                      {items.map((tool) => {
                        const Icon = toolIcon(tool)
                        return (
                          <button key={tool.id} className="tool-card" onClick={() => openTool(tool.id)}>
                            <span className="tool-icon"><Icon size={19} /></span>
                            <span className="copy">
                              <strong>{tool.title}</strong>
                              <span>{tool.description}</span>
                            </span>
                            {tool.risk !== 'low' && <span className={`risk-dot risk-${tool.risk}`} title={riskText(tool.risk)} />}
                            <ChevronRight className="chev" size={15} />
                          </button>
                        )
                      })}
                    </div>
                  </section>
                ))}
                {groupedTools.length === 0 && <div className="empty"><h3>没有匹配的工具</h3><p>换一个关键词或在左侧选择分组</p></div>}
              </div>
            )}
          </section>
        </main>

        <footer className="statusbar">
          <span className="dot" />
          <span>{status}</span>
          <span className="spacer" />
          <span>同一执行内核 · 共 {tools.length} 件工具</span>
          <span className="quiet">{DESKTOP ? '原生桌面壳 · 本地离线' : '本地离线'}</span>
        </footer>
      </div>

      {drawerOpen && (
        <div className="drawer-backdrop" onClick={() => setDrawerOpen(false)}>
          <aside className="drawer" onClick={(e) => e.stopPropagation()}>
            <div className="drawer-head">
              <h2>任务记录</h2>
              <span className="meta">{tasks.length} 条{running > 0 ? ` · ${running} 进行中` : ''}</span>
              <button className="icon-btn" onClick={() => setDrawerOpen(false)}><X size={17} /></button>
            </div>
            <div className="drawer-list">
              {tasks.length === 0 && <div className="empty small"><h3>还没有任务</h3><p>运行任意工具后记录会出现在这里</p></div>}
              {tasks.map((task) => (
                <button
                  key={task.id}
                  className={`task-row ${activeTask?.id === task.id ? 'selected' : ''}`}
                  onClick={() => setSelectedTaskId(task.id)}
                >
                  <div className="line">
                    <strong>{toolMap.get(task.tool_id)?.title || task.tool_id}</strong>
                    <span className={`badge ${task.status}`}>{statusText(task.status)}</span>
                  </div>
                  <small>{task.detail} · {task.id}</small>
                </button>
              ))}
            </div>
            {activeTask && (
              <ResultPanel
                compact
                task={activeTask}
                preview={preview}
                toolTitle={activeTaskTitle}
                onOpenArtifact={openArtifact}
              />
            )}
          </aside>
        </div>
      )}

      {paletteOpen && <CommandPalette tools={tools} onSelect={openTool} onClose={() => setPaletteOpen(false)} />}
    </div>
  )
}
