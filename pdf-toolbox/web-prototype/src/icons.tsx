import {
  FileText, Search, Wrench, Layers, ListChecks, Lock, Compass,
  Minimize2, ShieldCheck, RotateCw, Combine, Scissors, ScanText,
  PenLine, FileCode2, Sparkles, FolderOpen, Clock, LayoutGrid, BookOpen,
  FileOutput, FilePlus2, Copy, Crop, ArrowLeftRight, Printer, Image,
  Paperclip, Stamp, FileCheck2, KeyRound, Eraser, Fingerprint, ListTree,
  Type, Hash, Maximize2, Move, Trash2, Filter,
  type LucideIcon,
} from 'lucide-react'
import type { ToolBrief } from './api'

const DIRECT: Record<string, LucideIcon> = {
  // 拆分与合并
  'pdf.split': Scissors,
  'pdf.merge': Combine,
  'pdf.split_fixed': Scissors,
  'pdf.split_odd_even': Scissors,
  'pdf.split_bookmarks': BookOpen,
  'pdf.split_size': Scissors,
  // 页面整理
  'pdf.extract': FileOutput,
  'pdf.delete_pages': Trash2,
  'pdf.insert': FilePlus2,
  'pdf.rotate': RotateCw,
  'pdf.duplicate_pages': Copy,
  'pdf.reorder': ArrowLeftRight,
  'pdf.crop': Crop,
  'pdf.resize': Maximize2,
  'pdf.nup': LayoutGrid,
  'pdf.interleave': Layers,
  'pdf.booklet': BookOpen,
  'pdf.stitch': Move,
  'pdf.replace_pages': FileOutput,
  'pdf.filter_pages': Filter,
  'pdf.remove_blank_pages': Eraser,
  // 格式转换
  'pdf.extract_text': FileText,
  'pdf.to_images': Image,
  'pdf.from_images': Layers,
  'pdf.extract_images': Image,
  'pdf.extract_attachments': Paperclip,
  'pdf.to_tiff': Printer,
  'pdf.cover_image': Sparkles,
  // 内容与标记
  'pdf.watermark': Stamp,
  'pdf.add_page_numbers': Hash,
  'pdf.add_text': Type,
  'pdf.add_image': Image,
  'pdf.header_footer': PenLine,
  'pdf.bates': Hash,
  'pdf.fill_form': FileCheck2,
  'pdf.flatten_form': FileCheck2,
  'pdf.set_metadata': FileCode2,
  'pdf.add_attachments': Paperclip,
  // 压缩优化
  'pdf.compress_lossless': Minimize2,
  'pdf.compress_lossy': Minimize2,
  'pdf.compress_preset': Minimize2,
  // 安全检查
  'pdf.encrypt': Lock,
  'pdf.decrypt': KeyRound,
  'pdf.sanitize': Eraser,
  'pdf.scan_sensitive': ScanText,
  'pdf.hash': Fingerprint,
  // 检查与报告
  'pdf.inspect': ShieldCheck,
  'pdf.validate_structure': ListTree,
  'pdf.structure_report': ListTree,
  'pdf.list_fonts': FileCode2,
}

const GROUP_ICONS: Record<string, LucideIcon> = {
  split_merge: Scissors,
  pages: Layers,
  convert: FileOutput,
  content: PenLine,
  optimize: Minimize2,
  security: Lock,
  inspect: Compass,
}

const TEMPLATE_ICONS: Record<string, LucideIcon> = {
  page_selection: Layers,
  multi_file_queue: Combine,
  image_queue: Sparkles,
  inspection: Compass,
  security_workflow: Lock,
  conversion: FileText,
}

export function toolIcon(tool: Pick<ToolBrief, 'id' | 'category'>): LucideIcon {
  if (DIRECT[tool.id]) return DIRECT[tool.id]
  return GROUP_ICONS[tool.category] || TEMPLATE_ICONS[tool.category] || Wrench
}

export const NAV_ICONS = { workbench: LayoutGrid, tools: Wrench, tasks: ListChecks }
export const SEARCH_ICON = Search
export const FOLDER_ICON = FolderOpen
export const CLOCK_ICON = Clock
export const BOOK_ICON = BookOpen
