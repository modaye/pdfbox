import {
  FileText, Search, Wrench, Layers, ListChecks, Lock, Compass,
  Minimize2, ShieldCheck, RotateCw, Combine, Scissors, ScanText,
  PenLine, FileCode2, Sparkles, FolderOpen, Clock, LayoutGrid, BookOpen,
  type LucideIcon,
} from 'lucide-react'
import type { ToolBrief } from './api'

const DIRECT: Record<string, LucideIcon> = {
  'pdf.rotate': RotateCw,
  'pdf.merge': Combine,
  'pdf.split': Scissors,
  'pdf.compress_preset': Minimize2,
  'pdf.compress_lossy': Minimize2,
  'pdf.compress_lossless': Minimize2,
  'pdf.encrypt': Lock,
  'pdf.decrypt': Lock,
  'pdf.inspect': ShieldCheck,
  'pdf.structure_report': ShieldCheck,
  'pdf.scan_sensitive': ScanText,
  'pdf.extract_text': FileText,
  'pdf.header_footer': PenLine,
  'pdf.add_text': PenLine,
  'pdf.bates': PenLine,
  'pdf.add_page_numbers': PenLine,
  'pdf.watermark': PenLine,
  'pdf.list_fonts': FileCode2,
  'pdf.hash': ShieldCheck,
  'pdf.sanitize': ShieldCheck,
  'pdf.from_images': Layers,
  'pdf.to_images': Layers,
  'pdf.to_tiff': Layers,
  'pdf.cover_image': Layers,
}

export function toolIcon(tool: Pick<ToolBrief, 'id' | 'category'>): LucideIcon {
  if (DIRECT[tool.id]) return DIRECT[tool.id]
  switch (tool.category) {
    case 'page_selection': return Layers
    case 'multi_file_queue': return Combine
    case 'image_queue': return Sparkles
    case 'inspection': return Compass
    case 'security_workflow': return Lock
    case 'conversion': return FileText
    default: return Wrench
  }
}

export const NAV_ICONS = { workbench: LayoutGrid, tools: Wrench, tasks: ListChecks }
export const SEARCH_ICON = Search
export const FOLDER_ICON = FolderOpen
export const CLOCK_ICON = Clock
export const BOOK_ICON = BookOpen
