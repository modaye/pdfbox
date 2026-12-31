import { useEffect, useMemo, useRef, useState } from 'react'
import { Check, Lightning, PencilSimple, X } from '@phosphor-icons/react'
import { api, type PageCatalog, type Thumbnail } from '../../api'

export function parseRanges(text: string): number[] {
  const result = new Set<number>()
  for (const part of String(text || '').split(',')) {
    const trimmed = part.trim()
    if (!trimmed) continue
    const match = /^(\d+)\s*-\s*(\d+)$/.exec(trimmed)
    if (match) {
      const a = Math.min(Number(match[1]), Number(match[2]))
      const b = Math.max(Number(match[1]), Number(match[2]))
      for (let i = a; i <= Math.min(b, a + 500); i++) result.add(i)
    } else if (/^\d+$/.test(trimmed)) {
      result.add(Number(trimmed))
    }
  }
  return [...result].sort((a, b) => a - b)
}

export function formatRanges(pages: number[]): string {
  const sorted = [...new Set(pages)].sort((a, b) => a - b)
  if (sorted.length === 0) return ''
  const parts: string[] = []
  let start = sorted[0]
  let prev = sorted[0]
  for (const n of sorted.slice(1)) {
    if (n === prev + 1) { prev = n; continue }
    parts.push(start === prev ? `${start}` : `${start}-${prev}`)
    start = prev = n
  }
  parts.push(start === prev ? `${start}` : `${start}-${prev}`)
  return parts.join(',')
}

interface Props {
  label: string
  value: string
  onChange: (value: string) => void
  sourcePath: string
  description?: string
}

export function PagePicker({ label, value, onChange, sourcePath, description }: Props) {
  const [catalog, setCatalog] = useState<PageCatalog | null>(null)
  const [thumbs, setThumbs] = useState<Record<number, string>>({})
  const [manual, setManual] = useState(false)
  const [anchor, setAnchor] = useState<number | null>(null)
  const loadedFor = useRef('')

  useEffect(() => {
    if (!sourcePath) { setCatalog(null); setThumbs({}); loadedFor.current = ''; return }
    if (loadedFor.current === sourcePath) return
    loadedFor.current = sourcePath
    let alive = true
    api.pages(sourcePath).then(async (info) => {
      if (!alive) return
      setCatalog(info)
      try {
        const res = await api.thumbnails(sourcePath, undefined, 96)
        if (alive) setThumbs(Object.fromEntries(res.thumbs.map((t) => [t.page, t.image])))
      } catch { /* thumbnails optional */ }
    }).catch(() => { if (alive) setCatalog(null) })
    return () => { alive = false }
  }, [sourcePath])

  const selected = useMemo(() => new Set(parseRanges(value)), [value])
  const count = catalog?.page_count || 0

  const toggle = (page: number, shift: boolean) => {
    if (anchor !== null && shift) {
      const next = new Set(selected)
      const lo = Math.min(anchor, page)
      const hi = Math.max(anchor, page)
      for (let i = lo; i <= hi; i++) next.add(i)
      onChange(formatRanges([...next]))
    } else {
      const next = new Set(selected)
      if (next.has(page)) next.delete(page)
      else next.add(page)
      setAnchor(page)
      onChange(formatRanges([...next]))
    }
  }

  const preset = (kind: 'all' | 'odd' | 'even' | 'first' | 'last' | 'clear') => {
    if (!count) return
    const all = Array.from({ length: count }, (_, i) => i + 1)
    let next: number[] = []
    if (kind === 'all') next = all
    if (kind === 'odd') next = all.filter((p) => p % 2 === 1)
    if (kind === 'even') next = all.filter((p) => p % 2 === 0)
    if (kind === 'first') next = all.slice(0, Math.min(3, count))
    if (kind === 'last') next = all.slice(-Math.min(3, count))
    onChange(formatRanges(next))
  }

  return (
    <div className="field page-picker">
      <div className="page-picker-head">
        <label>{label}</label>
        {count > 0 && <span className="page-summary">已选 {selected.size} / {count} 页</span>}
      </div>
      {!catalog ? (
        <div className="page-empty">
          <Lightning size={16} /> 选择 PDF 文件后，即可在这里直接点选页码（支持 Shift 连选）
        </div>
      ) : (
        <>
          <div className="preset-chips">
            <button type="button" className="chip" onClick={() => preset('all')}>全部</button>
            <button type="button" className="chip" onClick={() => preset('odd')}>奇数页</button>
            <button type="button" className="chip" onClick={() => preset('even')}>偶数页</button>
            <button type="button" className="chip" onClick={() => preset('first')}>前 3 页</button>
            <button type="button" className="chip" onClick={() => preset('last')}>后 3 页</button>
            <button type="button" className="chip" onClick={() => preset('clear')}>清空</button>
          </div>
          <div className="thumb-grid">
            {catalog.pages.slice(0, 36).map((p) => {
              const active = selected.has(p.index)
              return (
                <button
                  key={p.index}
                  type="button"
                  className={`thumb-tile ${active ? 'active' : ''}`}
                  onClick={(e) => toggle(p.index, e.shiftKey)}
                  title={`第 ${p.index} 页 · Shift 连选`}
                >
                  {thumbs[p.index] ? <img src={thumbs[p.index]} alt={`第 ${p.index} 页`} /> : <span className="thumb-placeholder">{p.index}</span>}
                  <span className="thumb-num">{p.index}</span>
                  {active && <span className="thumb-check"><Check size={10} weight="bold" /></span>}
                </button>
              )
            })}
          </div>
          {count > 36 && <span className="hint">共 {count} 页，可视化显示前 36 页；其余可用下方范围输入。</span>}
          <div className="range-line">
            <button type="button" className="link-btn" onClick={() => setManual((m) => !m)}>
              <PencilSimple size={13} /> {manual ? '收起范围输入' : '手动输入范围'}
            </button>
            {value && <span className="range-value">{value}</span>}
            {manual && <input className="input" value={value} placeholder="例如 1-3,5,8-10" onChange={(e) => onChange(e.target.value)} />}
          </div>
        </>
      )}
      {description && <span className="hint">{description}</span>}
    </div>
  )
}

export function PageOrderPicker({ label, value, onChange, sourcePath }: Props) {
  const [catalog, setCatalog] = useState<PageCatalog | null>(null)
  const [thumbs, setThumbs] = useState<Record<number, string>>({})

  useEffect(() => {
    if (!sourcePath) { setCatalog(null); return }
    let alive = true
    api.pages(sourcePath).then(async (info) => {
      if (!alive) return
      setCatalog(info)
      try {
        const res = await api.thumbnails(sourcePath, undefined, 80)
        if (alive) setThumbs(Object.fromEntries(res.thumbs.map((t) => [t.page, t.image])))
      } catch { /* optional */ }
    }).catch(() => { if (alive) setCatalog(null) })
    return () => { alive = false }
  }, [sourcePath])

  const order = parseRanges(value)
  const append = (page: number) => onChange(order.join(',') ? `${order.join(',')},${page}` : `${page}`)
  const removeAt = (i: number) => onChange(order.filter((_, idx) => idx !== i).join(','))

  return (
    <div className="field page-picker">
      <div className="page-picker-head">
        <label>{label}</label>
        {order.length > 0 && <span className="page-summary">当前顺序：{order.join(' → ')}</span>}
      </div>
      {!catalog ? (
        <div className="page-empty"><Lightning size={16} /> 选择 PDF 后，依次点击页面缩略图即可重排</div>
      ) : (
        <>
          {order.length > 0 && (
            <div className="order-strip">
              {order.map((p, i) => (
                <span className="order-chip" key={`${p}-${i}`} onClick={() => removeAt(i)} title="点击移除">
                  <b>{i + 1}</b> · 第 {p} 页 <X size={11} />
                </span>
              ))}
            </div>
          )}
          <div className="preset-chips">
            <button type="button" className="chip" onClick={() => onChange('')}>清空</button>
            <button type="button" className="chip" onClick={() => onChange(catalog.pages.map((p) => p.index).join(','))}>恢复原序</button>
            <button type="button" className="chip" onClick={() => onChange(catalog.pages.map((p) => p.index).reverse().join(','))}>倒序</button>
          </div>
          <div className="thumb-grid">
            {catalog.pages.slice(0, 36).map((p) => (
              <button key={p.index} type="button" className="thumb-tile" onClick={() => append(p.index)} title={`追加第 ${p.index} 页`}>
                {thumbs[p.index] ? <img src={thumbs[p.index]} alt={`第 ${p.index} 页`} /> : <span className="thumb-placeholder">{p.index}</span>}
                <span className="thumb-num">{p.index}</span>
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
