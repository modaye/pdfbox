import { useState } from 'react'
import {
  Check, DiceFive, Eye, EyeSlash, Lightning, Minus, Plus,
} from '@phosphor-icons/react'
import { choiceLabel, COLOR_SWATCHES, type Preset, type SliderSpec } from './fieldControls'

interface Common {
  path?: string
  label: string
  value: unknown
  onChange: (value: unknown) => void
  description?: string
}

export function PresetCards({
  presets, values, onApply,
}: {
  presets: Preset[]
  values: Record<string, unknown>
  onApply: (values: Record<string, unknown>) => void
}) {
  return (
    <div className="preset-row">
      {presets.map((p) => {
        const active = Object.entries(p.values).every(([k, v]) => String(values[k] ?? '') === String(v))
        return (
          <button key={p.id} type="button" className={`preset-card ${active ? 'active' : ''}`} onClick={() => onApply(p.values)}>
            <span className="preset-icon"><Lightning size={15} weight={active ? 'fill' : 'regular'} /></span>
            <span className="preset-copy"><strong>{p.title}</strong><small>{p.subtitle}</small></span>
            {active && <Check size={15} weight="bold" className="preset-check" />}
          </button>
        )
      })}
    </div>
  )
}

export function SegmentedControl({ path, value, choices, onChange }: Common & { choices: unknown[] }) {
  const compact = choices.length <= 4
  return (
    <div className={`segmented ${compact ? 'compact' : ''}`} role="radiogroup">
      {choices.map((choice) => {
        const selected = String(value ?? '') === String(choice)
        return (
          <button
            key={String(choice)}
            type="button"
            role="radio"
            aria-checked={selected}
            className={`seg-item ${selected ? 'active' : ''}`}
            onClick={() => onChange(choice)}
          >
            {choiceLabel(path || "", choice)}
          </button>
        )
      })}
    </div>
  )
}

export function PositionGrid({ value, onChange }: Common) {
  const positions = ['top-left', 'top-center', 'top-right', 'bottom-left', 'bottom-center', 'bottom-right']
  return (
    <div className="position-grid">
      {positions.map((pos) => {
        const selected = String(value ?? '') === pos
        const [v, h] = pos.split('-')
        return (
          <button key={pos} type="button" className={`position-cell ${selected ? 'active' : ''}`} onClick={() => onChange(pos)}>
            <span className="mini-page">
              <span className={`mini-dot ${v} ${h}`} />
            </span>
            <span>{choiceLabel('position', pos)}</span>
          </button>
        )
      })}
    </div>
  )
}

export function SliderControl({ path, label, value, onChange, spec }: Common & { spec: SliderSpec }) {
  const numeric = value === '' || value === null || value === undefined ? spec.presets?.[0] ?? spec.min : Number(value)
  const current = Number.isFinite(numeric) ? numeric : spec.min
  const pct = Math.max(0, Math.min(100, ((current - spec.min) / (spec.max - spec.min)) * 100))
  const display = Number.isInteger(spec.step) ? String(Math.round(current)) : String(Math.round(current * 100) / 100)
  return (
    <div className="slider-control">
      <div className="slider-head">
        <span className="slider-label">{label}</span>
        <span className="slider-value">{display}{spec.unit || ''}</span>
      </div>
      <input
        className="range"
        type="range"
        min={spec.min}
        max={spec.max}
        step={spec.step}
        value={current}
        style={{ '--fill': `${pct}%` } as React.CSSProperties}
        onChange={(e) => onChange(Number(e.target.value))}
        aria-label={label}
      />
      {spec.presets && (
        <div className="preset-chips">
          {spec.presets.map((v) => (
            <button
              key={v}
              type="button"
              className={`chip ${Math.abs(current - v) < 1e-6 ? 'active' : ''}`}
              onClick={() => onChange(v)}
            >{v}{spec.unit || ''}</button>
          ))}
        </div>
      )}
    </div>
  )
}

export function StepperControl({ path, label, value, onChange, spec }: Common & { spec: SliderSpec }) {
  const current = value === '' || value === null || value === undefined ? spec.min : Number(value) || spec.min
  const clamp = (n: number) => Math.max(spec.min, Math.min(spec.max, n))
  return (
    <div className="stepper">
      <span className="slider-label">{label}</span>
      <div className="stepper-box">
        <button type="button" onClick={() => onChange(clamp(current - spec.step))} aria-label="减少"><Minus size={13} /></button>
        <input
          type="number"
          min={spec.min}
          max={spec.max}
          value={current}
          onChange={(e) => { const n = Number(e.target.value); if (!Number.isNaN(n)) onChange(clamp(n)) }}
        />
        <button type="button" onClick={() => onChange(clamp(current + spec.step))} aria-label="增加"><Plus size={13} /></button>
      </div>
    </div>
  )
}

export function ToggleControl({ label, value, onChange, description }: Common) {
  return (
    <button type="button" className="toggle-row" role="switch" aria-checked={Boolean(value)} onClick={() => onChange(!value)}>
      <span className="toggle-copy">
        <strong>{label}</strong>
        {description && <small>{description}</small>}
      </span>
      <span className={`switch ${value ? 'on' : ''}`}><span className="knob" /></span>
    </button>
  )
}

export function ChipMultiSelect({ path, value, choices, onChange }: Common & { choices: unknown[] }) {
  const selected = Array.isArray(value) ? value.map(String) : String(value ?? '').split(',').filter(Boolean)
  const toggle = (choice: unknown) => {
    const key = String(choice)
    const next = selected.includes(key) ? selected.filter((c) => c !== key) : [...selected, key]
    onChange(next)
  }
  return (
    <div className="chips-wrap">
      <div className="chips">
        {choices.map((choice) => (
          <button
            key={String(choice)}
            type="button"
            className={`chip ${selected.includes(String(choice)) ? 'active' : ''}`}
            onClick={() => toggle(choice)}
          >
            {selected.includes(String(choice)) && <Check size={12} weight="bold" />}
            {choiceLabel(path || "", choice)}
          </button>
        ))}
      </div>
      <div className="chip-actions">
        <button type="button" onClick={() => onChange(choices.map(String))}>全选</button>
        <button type="button" onClick={() => onChange([])}>清空</button>
      </div>
    </div>
  )
}

export function ColorControl({ label, value, onChange }: Common) {
  const color = String(value || '#333333')
  return (
    <div className="color-control">
      <span className="slider-label">{label}</span>
      <div className="swatches">
        {COLOR_SWATCHES.map((c) => (
          <button
            key={c}
            type="button"
            className={`swatch ${color.toLowerCase() === c.toLowerCase() ? 'active' : ''}`}
            style={{ background: c }}
            title={c}
            onClick={() => onChange(c)}
          />
        ))}
        <label className="color-custom" title="自定义颜色">
          <input type="color" value={/^#[0-9a-fA-F]{6}$/.test(color) ? color : '#333333'} onChange={(e) => onChange(e.target.value)} />
          <span>{color}</span>
        </label>
      </div>
    </div>
  )
}

export function PasswordControl({ label, value, onChange, description }: Common) {
  const [visible, setVisible] = useState(false)
  const text = String(value ?? '')
  const generate = () => {
    const alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%'
    const bytes = new Uint8Array(12)
    crypto.getRandomValues(bytes)
    onChange(Array.from(bytes, (b) => alphabet[b % alphabet.length]).join(''))
    setVisible(true)
  }
  return (
    <div className="field">
      <label>{label}</label>
      <div className="picker">
        <input
          className="input"
          type={visible ? 'text' : 'password'}
          value={text}
          placeholder="点击右侧按钮生成或输入"
          onChange={(e) => onChange(e.target.value)}
        />
        <button type="button" className="btn btn-secondary" onClick={() => setVisible((v) => !v)} title={visible ? '隐藏' : '显示'}>
          {visible ? <EyeSlash size={15} /> : <Eye size={15} />}
        </button>
        <button type="button" className="btn btn-secondary" onClick={generate} title="生成随机密码">
          <DiceFive size={15} /> 生成
        </button>
      </div>
      {description && <span className="hint">{description}</span>}
    </div>
  )
}

export function TextControl({ label, value, onChange, description, placeholder, multiline }: Common & { placeholder?: string; multiline?: boolean }) {
  const text = String(value ?? '')
  return (
    <div className="field">
      <label>{label}</label>
      {multiline ? (
        <textarea className="textarea" value={text} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
      ) : (
        <input className="input" value={text} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
      )}
      {description && <span className="hint">{description}</span>}
    </div>
  )
}

export function FileListControl({ label, value, onChange, filter, onPick }: Common & { filter: 'pdf' | 'images' | 'all'; onPick: (kind: 'file' | 'files', title: string, filter: 'pdf' | 'images' | 'all') => Promise<{ path?: string; paths?: string[] }> }) {
  const items: string[] = Array.isArray(value) ? value.map(String) : (() => {
    try { const parsed = JSON.parse(String(value || '[]')); return Array.isArray(parsed) ? parsed.map(String) : [] } catch { return [] }
  })()
  const commit = (next: string[]) => onChange(JSON.stringify(next))

  const add = async () => {
    const res = await onPick('files', label, filter)
    if (res.paths?.length) commit([...items, ...res.paths])
  }
  const move = (i: number, delta: number) => {
    const j = i + delta
    if (j < 0 || j >= items.length) return
    const next = [...items]
    ;[next[i], next[j]] = [next[j], next[i]]
    commit(next)
  }

  return (
    <div className="field">
      <label>{label}</label>
      <div className="file-list">
        {items.map((p, i) => (
          <div className="file-list-row" key={`${p}-${i}`}>
            <span className="file-index">{i + 1}</span>
            <span className="file-name" title={p}>{p.split(/[\\/]/).pop()}</span>
            <button type="button" onClick={() => move(i, -1)} title="上移">↑</button>
            <button type="button" onClick={() => move(i, 1)} title="下移">↓</button>
            <button type="button" onClick={() => commit(items.filter((_, idx) => idx !== i))} title="移除">×</button>
          </div>
        ))}
        <button type="button" className="add-file-btn" onClick={add}>
          <Plus size={14} /> 添加{filter === 'images' ? '图片' : 'PDF'}文件
        </button>
      </div>
    </div>
  )
}

export function JsonObjectControl({ label, value, onChange, description }: Common) {
  const text = typeof value === 'string' ? value : JSON.stringify(value ?? {}, null, 2)
  return <TextControl label={label} value={text} onChange={onChange} description={description} multiline placeholder='{"字段名": "值"}' />
}

