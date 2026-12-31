import { useState } from 'react'
import { FilePdf, Image, UploadSimple, X } from '@phosphor-icons/react'
import { api } from '../../api'

interface Props {
  label: string
  path: string
  value: string
  onChange: (value: string) => void
  filter: 'pdf' | 'images' | 'all'
  currentDoc: string
  compact?: boolean
}

export function FileDrop({ label, path, value, onChange, filter, currentDoc, compact }: Props) {
  const [over, setOver] = useState(false)
  const Icon = filter === 'images' ? Image : FilePdf
  const showCurrent = !value && currentDoc && filter === 'pdf' && path !== 'image_path'

  const browse = async () => {
    try {
      const res = await api.pick('file', label, filter)
      if (res.path) onChange(res.path)
    } catch { /* cancelled */ }
  }

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setOver(false)
    const file = e.dataTransfer.files?.[0] as (File & { path?: string }) | undefined
    if (file?.path) onChange(file.path)
  }

  const name = value ? value.split(/[\\/]/).pop() : ''

  return (
    <div className={`field ${compact ? 'compact-field' : ''}`}>
      <label>{label}</label>
      <div
        className={`dropzone ${over ? 'over' : ''} ${value ? 'filled' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setOver(true) }}
        onDragLeave={() => setOver(false)}
        onDrop={onDrop}
        onClick={browse}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => { if (e.key === 'Enter') browse() }}
      >
        <span className="drop-icon"><Icon size={20} weight="duotone" /></span>
        {value ? (
          <span className="drop-copy">
            <strong>{name}</strong>
            <small>{value}</small>
          </span>
        ) : (
          <span className="drop-copy">
            <strong>拖入文件到这里，或点击选择</strong>
            <small>{filter === 'images' ? '支持 PNG / JPG / WebP / TIFF' : '支持本地 PDF，文件不会离开本机'}</small>
          </span>
        )}
        {value ? (
          <button type="button" className="drop-action" title="更换文件" onClick={(e) => { e.stopPropagation(); browse() }}>
            <UploadSimple size={15} />
          </button>
        ) : (
          <span className="drop-action static"><UploadSimple size={15} /></span>
        )}
        {value && (
          <button type="button" className="drop-clear" title="清除" onClick={(e) => { e.stopPropagation(); onChange('') }}>
            <X size={13} />
          </button>
        )}
      </div>
      {showCurrent && (
        <button type="button" className="use-current" onClick={() => onChange(currentDoc)}>
          <FilePdf size={13} /> 使用当前文档：{currentDoc.split(/[\\/]/).pop()}
        </button>
      )}
    </div>
  )
}
