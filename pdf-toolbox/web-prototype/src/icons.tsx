import type { ComponentType } from 'react'
import type { IconWeight } from '@phosphor-icons/react'
import {
  FilePdf, FileText, MagnifyingGlass, Wrench, ListChecks, Lock, Compass,
  ArrowsInSimple, ShieldCheck, ArrowsCounterClockwise, Files, Scissors,
  FileMagnifyingGlass, PencilSimple, FileCode, Sparkle, FolderOpen, ClockCounterClockwise,
  SquaresFour, BookOpen, FileArrowDown, FilePlus, Copy, Crop, ArrowsLeftRight,
  Printer, Image, Paperclip, Stamp, Hash, CheckCircle, Key, Eraser, Fingerprint,
  TreeStructure, TextT, ArrowsOut, Trash, Funnel, Columns, Rows, MagnifyingGlassPlus,
  Palette, Stack, Lightning, SlidersHorizontal, Envelope, Package, Scan,
  TextAlignLeft, ArrowsDownUp, CaretRight,
} from '@phosphor-icons/react'
import type { ToolBrief } from './api'

export type ToolboxIcon = ComponentType<{
  size?: number | string
  weight?: IconWeight
  color?: string
  className?: string
}>

const DIRECT: Record<string, ToolboxIcon> = {
  // 拆分与合并
  'pdf.split': Scissors,
  'pdf.merge': Files,
  'pdf.split_fixed': Scissors,
  'pdf.split_odd_even': Columns,
  'pdf.split_bookmarks': BookOpen,
  'pdf.split_size': Scissors,
  // 页面整理
  'pdf.extract': FileArrowDown,
  'pdf.delete_pages': Trash,
  'pdf.insert': FilePlus,
  'pdf.rotate': ArrowsCounterClockwise,
  'pdf.duplicate_pages': Copy,
  'pdf.reorder': ArrowsDownUp,
  'pdf.crop': Crop,
  'pdf.resize': ArrowsOut,
  'pdf.nup': SquaresFour,
  'pdf.interleave': Stack,
  'pdf.booklet': BookOpen,
  'pdf.stitch': Rows,
  'pdf.replace_pages': ArrowsLeftRight,
  'pdf.filter_pages': Funnel,
  'pdf.remove_blank_pages': Eraser,
  // 格式转换
  'pdf.extract_text': FileText,
  'pdf.to_images': Image,
  'pdf.from_images': Stack,
  'pdf.extract_images': Image,
  'pdf.extract_attachments': Paperclip,
  'pdf.to_tiff': Printer,
  'pdf.cover_image': Sparkle,
  // 内容与标记
  'pdf.watermark': Stamp,
  'pdf.add_page_numbers': Hash,
  'pdf.add_text': TextT,
  'pdf.add_image': Image,
  'pdf.header_footer': TextAlignLeft,
  'pdf.bates': Hash,
  'pdf.fill_form': CheckCircle,
  'pdf.flatten_form': CheckCircle,
  'pdf.set_metadata': FileCode,
  'pdf.add_attachments': Paperclip,
  // 压缩优化
  'pdf.compress_lossless': ArrowsInSimple,
  'pdf.compress_lossy': ArrowsInSimple,
  'pdf.compress_preset': Lightning,
  // 安全检查
  'pdf.encrypt': Lock,
  'pdf.decrypt': Key,
  'pdf.sanitize': Eraser,
  'pdf.scan_sensitive': Scan,
  'pdf.hash': Fingerprint,
  // 检查与报告
  'pdf.inspect': ShieldCheck,
  'pdf.validate_structure': TreeStructure,
  'pdf.structure_report': TreeStructure,
  'pdf.list_fonts': FileCode,
}

const GROUP_ICONS: Record<string, ToolboxIcon> = {
  split_merge: Scissors,
  pages: SquaresFour,
  convert: FileArrowDown,
  content: PencilSimple,
  optimize: ArrowsInSimple,
  security: Lock,
  inspect: Compass,
}

const TEMPLATE_ICONS: Record<string, ToolboxIcon> = {
  page_selection: SquaresFour,
  multi_file_queue: Files,
  image_queue: Stack,
  inspection: Compass,
  security_workflow: Lock,
  conversion: FileArrowDown,
}

export function toolIcon(tool: Pick<ToolBrief, 'id' | 'category'>): ToolboxIcon {
  return DIRECT[tool.id] || GROUP_ICONS[tool.category] || TEMPLATE_ICONS[tool.category] || Wrench
}

export function groupIcon(key: string): ToolboxIcon {
  return GROUP_ICONS[key] || Wrench
}

export const NAV_ICONS = { workbench: SquaresFour, tools: Wrench, tasks: ListChecks }
export const BRAND_ICON = FilePdf
export const SEARCH_ICON = MagnifyingGlass
export const FOLDER_ICON = FolderOpen
export const CLOCK_ICON = ClockCounterClockwise
export const CHEVRON_ICON = CaretRight
export const PALETTE_ICON = Palette
export const SLIDERS_ICON = SlidersHorizontal
export const MAIL_ICON = Envelope
export const PACKAGE_ICON = Package
export const MAGNIFY_ICON = MagnifyingGlassPlus
