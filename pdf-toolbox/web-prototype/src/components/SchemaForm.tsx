import { useEffect, useMemo, useState } from 'react'
import { api, type Field, type ToolDetail } from '../api'

const CHOICE_LABELS: Record<string, string> = {
  fail: '失败（不覆盖）',
  auto_rename: '自动重命名',
  replace_with_backup: '替换并备份',
  print: '打印',
  modify: '修改内容',
  extract: '复制文本',
  annotate: '添加批注',
  fill_forms: '填写表单',
  accessibility: '无障碍读取',
  assemble: '组装页面',
  print_high_res: '高清打印',
  web: '网页（小体积）',
  email: '邮件（均衡）',
  archive: '归档（无损）',
}

function label(value: unknown): string {
  const key = String(value)
  return CHOICE_LABELS[key] || key
}

function defaults(fields: Field[], defaultOutput: string, sourcePath: string): Record<string, unknown> {
  const out: Record<string, unknown> = {}
  for (const f of fields) {
    out[f.path] = f.value ?? (f.widget === 'checkbox' ? false : '')
  }
  if (defaultOutput && 'output.directory' in out && !out['output.directory']) {
    out['output.directory'] = defaultOutput
    if (out['output.conflict'] === 'fail') out['output.conflict'] = 'auto_rename'
  }
  if (sourcePath && 'source.path' in out && !out['source.path']) {
    out['source.path'] = sourcePath
  }
  return out
}

function buildParams(fields: Field[], values: Record<string, unknown>): Record<string, unknown> {
  const params: Record<string, unknown> = {}
  for (const f of fields) {
    const raw = values[f.path]
    if (raw === '' || raw === null || raw === undefined) continue
    if (Array.isArray(raw) && raw.length === 0) continue
    if (f.widget === 'json' && typeof raw === 'string') {
      try {
        const parsed = JSON.parse(raw)
        if (parsed && typeof parsed === 'object' && Object.keys(parsed).length === 0) continue
        assign(params, f.path, parsed)
      } catch {
        continue
      }
      continue
    }
    if (f.widget === 'number' && raw !== '') {
      const num = Number(raw)
      if (!Number.isNaN(num)) assign(params, f.path, num)
      continue
    }
    assign(params, f.path, raw)
  }
  return params
}

function assign(target: Record<string, unknown>, path: string, value: unknown): void {
  const parts = path.split('.')
  let node = target
  for (let i = 0; i < parts.length - 1; i++) {
    if (!node[parts[i]] || typeof node[parts[i]] !== 'object') node[parts[i]] = {}
    node = node[parts[i]] as Record<string, unknown>
  }
  node[parts[parts.length - 1]] = value
}

interface Props {
  detail: ToolDetail
  onRun: (params: Record<string, unknown>) => void
  error: string | null
  running: boolean
  onReset: () => void
  defaultOutput: string
  defaultSourcePath: string
}

export function SchemaForm({ detail, onRun, error, running, onReset, defaultOutput, defaultSourcePath }: Props) {
  const [values, setValues] = useState<Record<string, unknown>>(() =>
    defaults(detail.fields, defaultOutput, defaultSourcePath),
  )
  const [localError, setLocalError] = useState<string | null>(null)

  useEffect(() => {
    setValues(defaults(detail.fields, defaultOutput, defaultSourcePath))
    setLocalError(null)
  }, [detail.tool.id, defaultOutput, defaultSourcePath])

  const set = (path: string, value: unknown) => {
    setValues((prev) => ({ ...prev, [path]: value }))
    setLocalError(null)
  }

  const missing = useMemo(
    () => detail.fields.find((f) => f.required && (values[f.path] === '' || values[f.path] === undefined)),
    [detail.fields, values],
  )

  async function browse(field: Field) {
    try {
      const res = await api.pick(
        field.widget === 'directory' ? 'directory' : 'file',
        field.label,
        field.path.includes('image') ? 'images' : 'pdf',
      )
      if (res.path) set(field.path, res.path)
    } catch (err) {
      setLocalError(String(err))
    }
  }

  function submit() {
    if (missing) {
      setLocalError(`请填写必填项：${missing.label}`)
      return
    }
    const params = buildParams(detail.fields, values)
    onRun(params)
  }

  return (
    <form className="form" onSubmit={(e) => { e.preventDefault(); submit() }}>
      {detail.fields.map((field) => (
        <div className="field" key={field.path}>
          <label htmlFor={`f-${field.path}`}>
            {field.label}
            {field.required && <span className="req"> *</span>}
          </label>
          {field.widget === 'file' || field.widget === 'directory' ? (
            <div className="picker">
              <input
                id={`f-${field.path}`}
                className="input"
                readOnly
                value={String(values[field.path] ?? '')}
                placeholder={field.widget === 'directory' ? '选择输出目录' : '选择文件路径'}
              />
              <button type="button" className="btn btn-secondary" onClick={() => browse(field)}>
                浏览…
              </button>
            </div>
          ) : field.widget === 'combo' ? (
            <select
              id={`f-${field.path}`}
              className="select"
              value={String(values[field.path] ?? '')}
              onChange={(e) => set(field.path, e.target.value)}
            >
              {field.choices.map((choice) => (
                <option key={String(choice)} value={String(choice)}>{label(choice)}</option>
              ))}
            </select>
          ) : field.widget === 'checkbox' ? (
            <label className="checkbox">
              <input
                type="checkbox"
                checked={Boolean(values[field.path])}
                onChange={(e) => set(field.path, e.target.checked)}
              />
              {Boolean(values[field.path]) ? '启用' : '未启用'}
            </label>
          ) : field.widget === 'multichoice' ? (
            <div className="choices">
              {field.choices.map((choice) => {
                const current = String(values[field.path] ?? '').split(',').filter(Boolean)
                const checked = current.includes(String(choice))
                return (
                  <label className="checkbox" key={String(choice)}>
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => {
                        const next = checked
                          ? current.filter((c) => c !== String(choice))
                          : [...current, String(choice)]
                        set(field.path, next.join(','))
                      }}
                    />
                    {label(choice)}
                  </label>
                )
              })}
            </div>
          ) : field.widget === 'json' ? (
            <textarea
              id={`f-${field.path}`}
              className="textarea"
              value={String(values[field.path] ?? '')}
              onChange={(e) => set(field.path, e.target.value)}
            />
          ) : (
            <input
              id={`f-${field.path}`}
              className="input"
              type={field.widget === 'password' ? 'password' : field.widget === 'number' ? 'number' : 'text'}
              value={String(values[field.path] ?? '')}
              placeholder={field.widget === 'list' ? '多个值用英文逗号分隔' : ''}
              onChange={(e) => set(field.path, e.target.value)}
            />
          )}
          {field.description && <span className="hint">{field.description}</span>}
        </div>
      ))}

      {(localError || error) && <div className="error-box">{localError || error}</div>}

      <div className="form-footer">
        <span className="note">将生成新文件，源 PDF 保持不变 · 参数由同一份 Pydantic Schema 驱动</span>
        <button type="button" className="btn btn-quiet" onClick={() => {
          setValues(defaults(detail.fields, defaultOutput, defaultSourcePath)); setLocalError(null); onReset()
        }}>重置</button>
        <button type="submit" className="btn btn-primary" disabled={running || Boolean(missing)}>
          {running ? '运行中…' : '运行工具'}
        </button>
      </div>
    </form>
  )
}
