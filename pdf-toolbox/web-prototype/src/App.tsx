import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  ChevronRight, Clock, ExternalLink, FileText, FolderOpen, LayoutGrid,
  ListChecks, Search, Wrench, X,
} from 'lucide-react'
import { api, type Preview, type TaskRecord, type ToolBrief, type ToolDetail } from './api'
import { NAV_ICONS, toolIcon } from './icons'
import { CommandPalette } from './components/CommandPalette'
import { SchemaForm } from './components/SchemaForm'

type View = 'workbench' | 'tools' | 'tasks'

function initialView(): View {
  const hash = window.location.hash.replace(/^#/, '')
  return hash === 'tools' || hash === 'tasks' ? hash : 'workbench'
}

const CATEGORY_TABS: Record<string, string> = {
  all: '全部',
  page_selection: '页面选择',
  multi_file_queue: '文件队列',
  image_queue: '图片队列',
  simple_form: '参数表单',
  inspection: '检查报告',
  security_workflow: '安全流程',
  conversion: '转换',
}

const QUICK_TOOLS = [
  'pdf.rotate', 'pdf.split', 'pdf.merge', 'pdf.compress_preset', 'pdf.encrypt', 'pdf.inspect',
]

function formatSize(bytes: number): string {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`
}

export default function App() {
  const [view, setView] = useState<View>(initialView)

  useEffect(() => {
    const next = `#${view}`
    if (window.location.hash !== next) window.history.replaceState(null, '', next)
  }, [view])
  const [tools, setTools] = useState<ToolBrief[]>([])
  const [selectedToolId, setSelectedToolId] = useState('pdf.rotate')
  const [detail, setDetail] = useState<ToolDetail | null>(null)
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('all')
  const [tasks, setTasks] = useState<TaskRecord[]>([])
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null)
  const [preview, setPreview] = useState<Preview | null>(null)
  const [runError, setRunError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [currentDoc, setCurrentDoc] = useState('')
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [status, setStatus] = useState('就绪 · 本地桥接模式')
  const [defaultOutput, setDefaultOutput] = useState('')

  const refreshTasks = useCallback(async () => {
    try { setTasks(await api.tasks()) } catch { /* bridge not ready */ }
  }, [])

  useEffect(() => {
    api.health().then((h) => setDefaultOutput(h.default_output)).catch(() => setDefaultOutput(''))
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
    if (!selectedToolId) return
    api.tool(selectedToolId).then((d) => { setDetail(d); setRunError(null) }).catch((e) => setStatus(String(e)))
  }, [selectedToolId])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault(); setPaletteOpen(true)
      }
      if (e.key === 'Escape') setPaletteOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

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
      if (category !== 'all' && t.category !== category) return false
      if (!q) return true
      return `${t.title} ${t.description} ${t.id} ${t.catalog_refs.join(' ')}`.toLowerCase().includes(q)
    })
  }, [tools, query, category])

  const toolMap = useMemo(() => new Map(tools.map((t) => [t.id, t])), [tools])

  async function openTool(id: string) {
    setSelectedToolId(id)
    setView('tools')
    setStatus(`已选择 ${toolMap.get(id)?.title || id}`)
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
      setStatus('任务已提交到本地执行内核')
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

  const Nav = NAV_ICONS as Record<string, typeof LayoutGrid>
  const running = tasks.filter((t) => t.status === 'running').length

  return (
    <div className="app">
      <nav className="rail" aria-label="主导航">
        {(['workbench', 'tools', 'tasks'] as View[]).map((key) => {
          const Icon = Nav[key]
          const label = key === 'workbench' ? '工作台' : key === 'tools' ? '工具' : '任务'
          return (
            <button key={key} className={`rail-item ${view === key ? 'active' : ''}`} onClick={() => setView(key)}>
              <Icon size={20} />
              <span>{label}</span>
              {key === 'tasks' && running > 0 && <span className="risk-dot risk-medium" style={{ position: 'absolute', top: 4, right: 6 }} />}
            </button>
          )
        })}
        <div className="rail-spacer" />
        <div className="rail-offline"><span className="dot" /><span>离线</span></div>
      </nav>

      <div className="shell">
        <header className="topbar">
          <div className="brand">
            <div className="brand-mark"><FileText size={17} /></div>
            <div>
              <div className="brand-name">PDF Toolbox</div>
              <div className="brand-sub">本地文档工作台 · Web 原型</div>
            </div>
          </div>
          <div className="vrule" />
          <div className={`topbar-title ${currentDoc ? '' : 'empty'}`}>
            {currentDoc || '打开或拖入 PDF，所有处理都在本机完成'}
          </div>
          <button className="btn btn-quiet" onClick={() => setPaletteOpen(true)}>
            <Search size={15} /> 搜索工具 <span className="kbd">Ctrl+K</span>
          </button>
          <button className="btn btn-primary" onClick={pickDocument}>打开 PDF</button>
        </header>

        <main style={{ minHeight: 0 }}>
          {view === 'workbench' && (
            <div className="view">
              <div className="hero">
                <h1>工作台</h1>
                <p>本地优先 · 离线可用 · 文件只在本机处理</p>
              </div>

              <div className="paper-entry">
                <div className="entry-icon"><FileText size={22} /></div>
                <div className="entry-copy">
                  <h2>{currentDoc ? '当前文档' : '打开或拖入 PDF 开始'}</h2>
                  <p>{currentDoc || '选择本地 PDF 后，所有 50 个工具都能直接复用这份输入'}</p>
                  {currentDoc && <small>{currentDoc}</small>}
                </div>
                <button className="btn btn-primary" onClick={pickDocument}>{currentDoc ? '换一个文件' : '打开 PDF'}</button>
              </div>

              <section className="section">
                <div className="section-head">
                  <h2>常用操作</h2><p>按任务快速开始，不会修改源文件</p>
                </div>
                <div className="quick-grid">
                  {QUICK_TOOLS.map((id) => {
                    const tool = toolMap.get(id)
                    if (!tool) return null
                    const Icon = toolIcon(tool)
                    return (
                      <button key={id} className="quick-row" onClick={() => openTool(id)}>
                        <Icon size={19} />
                        <div className="copy"><strong>{tool.title}</strong><span>{tool.description}</span></div>
                        <ChevronRight className="chev" size={16} />
                      </button>
                    )
                  })}
                </div>
              </section>

              <section className="section">
                <div className="section-head">
                  <h2>最近任务</h2><p>{tasks.length} 条记录</p><div className="spacer" />
                  <button className="btn btn-quiet" onClick={() => setView('tasks')}>查看全部任务</button>
                </div>
                {tasks.length === 0 ? (
                  <div className="empty"><h3>还没有任务记录</h3><p>运行任意工具后，进度与产物会出现在这里</p></div>
                ) : tasks.slice(0, 4).map((task) => (
                  <div className="list-row" key={task.id} onClick={() => { setSelectedTaskId(task.id); setView('tasks') }}>
                    <Clock size={17} color="var(--stone-dark)" />
                    <div className="copy">
                      <strong>{toolMap.get(task.tool_id)?.title || task.tool_id}</strong>
                      <small>{task.detail}</small>
                    </div>
                    <span className={`badge ${task.status}`}>{task.status === 'succeeded' ? '已完成' : task.status === 'failed' ? '失败' : '进行中'}</span>
                  </div>
                ))}
              </section>
            </div>
          )}

          {view === 'tools' && (
            <div className="tools-view">
              <aside className="catalog">
                <div className="catalog-head">
                  <div className="row">
                    <h2>工具库</h2>
                    <span className="meta">{filteredTools.length} 项 · <span className="kbd">Ctrl+K</span></span>
                  </div>
                  <div className="search">
                    <Search size={16} />
                    <input value={query} placeholder="搜索名称、用途或编号…" onChange={(e) => setQuery(e.target.value)} />
                    {query && <button onClick={() => setQuery('')}><X size={14} /></button>}
                  </div>
                </div>
                <div className="tabs">
                  {Object.entries(CATEGORY_TABS).map(([key, title]) => (
                    <button key={key} className={`tab ${category === key ? 'active' : ''}`} onClick={() => setCategory(key)}>{title}</button>
                  ))}
                </div>
                <div className="tool-list">
                  {filteredTools.map((tool) => {
                    const Icon = toolIcon(tool)
                    return (
                      <button
                        key={tool.id}
                        className={`tool-item ${selectedToolId === tool.id ? 'active' : ''}`}
                        onClick={() => setSelectedToolId(tool.id)}
                      >
                        <span className="tool-icon"><Icon size={18} /></span>
                        <span className="copy"><strong>{tool.title}</strong><span>{tool.description}</span></span>
                        {tool.risk !== 'low' && <span className={`risk-dot risk-${tool.risk}`} title={tool.risk} />}
                      </button>
                    )
                  })}
                  {filteredTools.length === 0 && <div className="empty"><h3>没有匹配的工具</h3><p>换一个关键词或分类</p></div>}
                </div>
              </aside>

              <section className="workspace">
                {detail ? (
                  <>
                    <div className="ws-head">
                      <div className="copy">
                        <h1>{detail.tool.title}</h1>
                        <p>{detail.tool.description}</p>
                      </div>
                      <div className="ws-meta">
                        <span className={`risk-label ${detail.tool.risk}`}>
                          {detail.tool.risk === 'critical' ? '严重风险' : detail.tool.risk === 'high' ? '高风险' : detail.tool.risk === 'medium' ? '需确认' : '低风险'}
                        </span>
                        <span>{detail.tool.id}</span>
                        <span>{detail.tool.catalog_refs.join(' · ')}</span>
                      </div>
                    </div>
                    <SchemaForm
                      detail={detail}
                      onRun={run}
                      error={runError}
                      running={submitting}
                      onReset={() => setRunError(null)}
                      defaultOutput={defaultOutput}
                    />
                  </>
                ) : <div className="empty"><h3>选择一个工具</h3><p>从左侧目录选择操作，配置参数后即可执行</p></div>}
              </section>
            </div>
          )}

          {view === 'tasks' && (
            <div className="view">
              <div className="hero"><h1>任务中心</h1><p>查看工具执行状态与产物；产物由 PDFium 渲染预览</p></div>
              <div className="tasks-view">
                <div>
                  <div className="section-head">
                    <h2>执行记录</h2><p>{running > 0 ? `${running} 个进行中` : `${tasks.length} 条`}</p>
                  </div>
                  {tasks.length === 0 ? (
                    <div className="empty"><h3>还没有任务记录</h3><p>在工具中心运行任意工具后，状态与产物会汇总到这里</p></div>
                  ) : tasks.map((task) => (
                    <div
                      key={task.id}
                      className={`task-row ${selectedTask?.id === task.id ? 'selected' : ''}`}
                      onClick={() => setSelectedTaskId(task.id)}
                    >
                      <div className="line">
                        <strong>{toolMap.get(task.tool_id)?.title || task.tool_id}</strong>
                        <span className={`badge ${task.status}`}>
                          {task.status === 'succeeded' ? '已完成' : task.status === 'failed' ? '失败' : '进行中'}
                        </span>
                      </div>
                      <small>{task.detail} · {task.id}</small>
                    </div>
                  ))}
                </div>

                <aside className="detail-panel">
                  {selectedTask ? (
                    <>
                      <div className="detail-head">
                        <h2>{toolMap.get(selectedTask.tool_id)?.title || selectedTask.tool_id}</h2>
                        <span className={`badge ${selectedTask.status}`}>
                          {selectedTask.status === 'succeeded' ? '已完成' : selectedTask.status === 'failed' ? '失败' : '进行中'}
                        </span>
                      </div>
                      <div className="detail-body">
                        {selectedTask.error && <div className="error-box">{selectedTask.error.code} · {selectedTask.error.message}</div>}
                        {preview?.image && (
                          <div className="paper-preview">
                            <img src={preview.image} alt="PDF 首页预览" />
                          </div>
                        )}
                        <div className="meta-grid">
                          <div><span>任务 ID</span><strong>{selectedTask.id}</strong></div>
                          <div><span>状态</span><strong>{selectedTask.detail}</strong></div>
                          {preview && <div><span>页数</span><strong>{preview.page_count ?? '—'}</strong></div>}
                          {preview && <div><span>大小</span><strong>{formatSize(preview.size)}</strong></div>}
                          {preview && <div style={{ gridColumn: '1 / -1' }}><span>SHA-256</span><strong>{preview.sha256.slice(0, 32)}…</strong></div>}
                        </div>
                        {selectedTask.artifacts.length > 0 && (
                          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                            {selectedTask.artifacts.map((a) => (
                              <button key={a.path} className="btn btn-secondary" onClick={() => openArtifact(a.path)}>
                                <FolderOpen size={15} /> 打开 {a.name} <ExternalLink size={13} />
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    </>
                  ) : <div className="empty"><h3>暂无任务详情</h3><p>运行工具后在这里查看产物与预览</p></div>}
                </aside>
              </div>
            </div>
          )}
        </main>

        <footer className="statusbar">
          <span className={`dot ${status.startsWith('加载失败') ? '' : ''}`} />
          <span>{status}</span>
          <span className="spacer" />
          <span>同一执行内核 · 共 {tools.length} 工具</span>
          <span className="quiet">本地离线</span>
        </footer>
      </div>

      {paletteOpen && <CommandPalette tools={tools} onSelect={openTool} onClose={() => setPaletteOpen(false)} />}
    </div>
  )
}
