import { useEffect, useMemo, useState } from 'react'
import { CaretDown, FolderOpen, GearSix, Lightning, Play } from '@phosphor-icons/react'
import { api, type Field, type ToolDetail } from '../api'
import { FileDrop } from './controls/FileDrop'
import { PageOrderPicker, PagePicker } from './controls/PagePicker'
import {
  ChipMultiSelect, ColorControl, FileListControl, JsonObjectControl, PasswordControl,
  PositionGrid, PresetCards, SegmentedControl, SliderControl, StepperControl,
  TextControl, ToggleControl,
} from './controls/Controls'
import {
  fieldLabel, isAdvanced, isColor, isOutputSetting, isPageOrder, isPageRange, isPosition,
  sliderSpec, TOOL_PRESETS,
} from './controls/fieldControls'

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

const MULTI_FILES = new Set(['inputs', 'images', 'files'])

export function SchemaForm({ detail, onRun, error, running, onReset, defaultOutput, defaultSourcePath }: Props) {
  const [values, setValues] = useState<Record<string, unknown>>(() =>
    defaults(detail.fields, defaultOutput, defaultSourcePath),
  )
  const [localError, setLocalError] = useState<string | null>(null)
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [showOutput, setShowOutput] = useState(false)

  useEffect(() => {
    setValues(defaults(detail.fields, defaultOutput, defaultSourcePath))
    setLocalError(null)
    setShowAdvanced(false)
    setShowOutput(false)
  }, [detail.tool.id, defaultOutput, defaultSourcePath])

  const set = (path: string, value: unknown) => {
    setValues((prev) => ({ ...prev, [path]: value }))
    setLocalError(null)
  }
  const applyPreset = (patch: Record<string, unknown>) => {
    setValues((prev) => ({ ...prev, ...patch }))
    setLocalError(null)
  }

  const missing = useMemo(
    () => detail.fields.find((f) => f.required && !isOutputSetting(f.path) && (values[f.path] === '' || values[f.path] === undefined)),
    [detail.fields, values],
  )

  const sourcePath = String(values['source.path'] || defaultSourcePath || '')
  const presets = TOOL_PRESETS[detail.tool.id]
  const primary = detail.fields.filter((f) => !isAdvanced(f.path) && !isPageRange(f.path) && !isPageOrder(f.path))
  const pageFields = detail.fields.filter((f) => isPageRange(f.path) || isPageOrder(f.path))
  const advanced = detail.fields.filter((f) => isAdvanced(f.path) && !isOutputSetting(f.path))
  const outputFields = detail.fields.filter((f) => isOutputSetting(f.path))

  const pick = (kind: 'file' | 'directory' | 'files', title: string, filter: 'pdf' | 'images' | 'all') =>
    api.pick(kind, title, filter)

  function renderControl(f: Field) {
    const value = values[f.path]
    const common = { path: f.path, label: fieldLabel(f), value, onChange: (v: unknown) => set(f.path, v), description: f.description }

    if (f.widget === 'file' || f.widget === 'directory') {
      return (
        <FileDrop
          label={fieldLabel(f)}
          path={f.path}
          value={String(value ?? '')}
          onChange={(v) => set(f.path, v)}
          filter={f.path === 'image_path' || f.path.includes('image') ? 'images' : 'pdf'}
          currentDoc={defaultSourcePath}
        />
      )
    }
    if (f.widget === 'combo') {
      if (isPosition(f.path, f.choices)) return <PositionGrid {...common} />
      if (detail.tool.id === 'pdf.compress_preset' && f.path === 'preset') return null
      return <SegmentedControl {...common} choices={f.choices} />
    }
    if (f.widget === 'checkbox') return <ToggleControl {...common} />
    if (f.widget === 'multichoice') return <ChipMultiSelect {...common} choices={f.choices} />
    if (f.widget === 'password') return <PasswordControl {...common} />
    if (f.widget === 'json') {
      if (MULTI_FILES.has(f.path)) {
        return <FileListControl {...common} filter={f.path === 'images' ? 'images' : 'pdf'} onPick={pick} />
      }
      return <JsonObjectControl {...common} />
    }
    if (f.widget === 'number') {
      const spec = sliderSpec(f.path, f.choices)
      if (spec && (spec.presets || spec.max - spec.min <= 40)) return <SliderControl {...common} spec={spec} />
      if (spec) return <StepperControl {...common} spec={spec} />
      return <TextControl {...common} placeholder="输入数字" />
    }
    if (isColor(f.path)) return <ColorControl {...common} />
    if (f.widget === 'text') {
      return <TextControl {...common} placeholder={f.description || undefined} />
    }
    return <TextControl {...common} />
  }

  function submit() {
    if (missing) {
      setLocalError(`请填写必填项：${fieldLabel(missing)}`)
      return
    }
    onRun(buildParams(detail.fields, values))
  }

  return (
    <form className="form" onSubmit={(e) => { e.preventDefault(); submit() }}>
      {presets && (
        <div className="quick-setup">
          <div className="quick-setup-head"><Lightning size={14} weight="fill" /> 快速预设</div>
          <PresetCards presets={presets} values={values} onApply={applyPreset} />
        </div>
      )}

      <div className="form-section">
        {primary.map((f) => <div key={f.path}>{renderControl(f)}</div>)}
      </div>

      {pageFields.length > 0 && (
        <div className="form-section page-section">
          <div className="section-title">页面范围 · 点选即可</div>
          {pageFields.map((f) => (
            isPageOrder(f.path) ? (
              <PageOrderPicker key={f.path} label={fieldLabel(f)} value={String(values[f.path] ?? '')} onChange={(v) => set(f.path, v)} sourcePath={sourcePath} />
            ) : (
              <PagePicker key={f.path} label={fieldLabel(f)} value={String(values[f.path] ?? '')} onChange={(v) => set(f.path, v)} sourcePath={sourcePath} description={f.description} />
            )
          ))}
        </div>
      )}

      {advanced.length > 0 && (
        <div className="collapse-block">
          <button type="button" className="collapse-head" onClick={() => setShowAdvanced((v) => !v)}>
            <GearSix size={15} /> 更多选项 <CaretDown size={13} className={showAdvanced ? 'open' : ''} />
          </button>
          {showAdvanced && <div className="collapse-body">{advanced.map((f) => <div key={f.path}>{renderControl(f)}</div>)}</div>}
        </div>
      )}

      {outputFields.length > 0 && (
        <div className="collapse-block">
          <button type="button" className="collapse-head" onClick={() => setShowOutput((v) => !v)}>
            <FolderOpen size={15} /> 输出设置
            <span className="collapse-note">自动保存到临时目录 · 自动重命名</span>
            <CaretDown size={13} className={showOutput ? 'open' : ''} />
          </button>
          {showOutput && (
            <div className="collapse-body">
              {outputFields.map((f) => f.widget === 'file' || f.widget === 'directory'
                ? <FileDrop key={f.path} label={fieldLabel(f)} path={f.path} value={String(values[f.path] ?? '')} onChange={(v) => set(f.path, v)} filter="pdf" currentDoc={defaultSourcePath} compact />
                : renderControl(f))}
            </div>
          )}
        </div>
      )}

      {(localError || error) && <div className="error-box">{localError || error}</div>}

      <div className="form-footer">
        <span className="note">生成新文件，源 PDF 保持不变 · 参数由同一份 Schema 驱动</span>
        <button type="button" className="btn btn-quiet" onClick={() => {
          setValues(defaults(detail.fields, defaultOutput, defaultSourcePath)); setLocalError(null); onReset()
        }}>重置</button>
        <button type="submit" className="btn btn-primary" disabled={running || Boolean(missing)}>
          <Play size={14} weight="fill" /> {running ? '运行中…' : '运行工具'}
        </button>
      </div>
    </form>
  )
}
