import { useEffect, useMemo, useRef, useState } from 'react'
import { MagnifyingGlass } from '@phosphor-icons/react'
import type { ToolBrief } from '../api'
import { toolIcon } from '../icons'

interface Props {
  tools: ToolBrief[]
  onSelect: (id: string) => void
  onClose: () => void
}

export function CommandPalette({ tools, onSelect, onClose }: Props) {
  const [query, setQuery] = useState('')
  const [active, setActive] = useState(0)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => { inputRef.current?.focus() }, [])

  const matches = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return tools.slice(0, 12)
    return tools.filter((t) =>
      `${t.title} ${t.description} ${t.id} ${t.catalog_refs.join(' ')} ${t.category}`.toLowerCase().includes(q),
    ).slice(0, 15)
  }, [query, tools])

  useEffect(() => { setActive(0) }, [query])

  return (
    <div className="palette-backdrop" onClick={onClose}>
      <div className="palette" onClick={(e) => e.stopPropagation()}>
        <div className="search">
          <MagnifyingGlass size={16} />
          <input
            ref={inputRef}
            value={query}
            placeholder="搜索工具、用途或清单编号…"
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape') onClose()
              if (e.key === 'ArrowDown') { e.preventDefault(); setActive((i) => Math.min(matches.length - 1, i + 1)) }
              if (e.key === 'ArrowUp') { e.preventDefault(); setActive((i) => Math.max(0, i - 1)) }
              if (e.key === 'Enter' && matches[active]) { onSelect(matches[active].id); onClose() }
            }}
          />
          <span className="kbd">Esc</span>
        </div>
        <div className="palette-list">
          {matches.map((t, i) => {
            const Icon = toolIcon(t)
            return (
              <button
                key={t.id}
                className={`palette-item ${i === active ? 'active' : ''}`}
                onMouseEnter={() => setActive(i)}
                onClick={() => { onSelect(t.id); onClose() }}
              >
                <span className="tool-icon"><Icon size={17} /></span>
                <span className="copy">
                  <strong>{t.title}</strong>
                  <span>{t.description}</span>
                </span>
                {t.risk !== 'low' && <span className={`risk-dot risk-${t.risk}`} />}
              </button>
            )
          })}
          {matches.length === 0 && <div className="empty"><h3>没有匹配的工具</h3><p>换一个关键词试试</p></div>}
        </div>
        <div className="palette-foot"><span>↑↓ 选择</span><span>Enter 打开</span><span>Esc 关闭</span></div>
      </div>
    </div>
  )
}
