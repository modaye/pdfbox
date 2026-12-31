export interface SliderSpec {
  min: number
  max: number
  step: number
  unit?: string
  presets?: number[]
}

export interface Preset {
  id: string
  title: string
  subtitle: string
  values: Record<string, unknown>
}

const LABELS: Record<string, string> = {
  fail: '失败（不覆盖）',
  auto_rename: '自动重命名',
  replace_with_backup: '备份后替换',
  print: '打印',
  modify: '修改内容',
  extract: '复制文本',
  annotate: '添加批注',
  fill_forms: '填写表单',
  accessibility: '无障碍读取',
  assemble: '组装页面',
  print_high_res: '高清打印',
  web: '网页',
  email: '邮件',
  archive: '归档',
  a4: 'A4',
  a3: 'A3',
  a5: 'A5',
  letter: 'Letter',
  legal: 'Legal',
  custom: '自定义',
  auto: '自动',
  portrait: '纵向',
  landscape: '横向',
  contain: '等比适配',
  stretch: '拉伸填满',
  cover: '裁切填满',
  all: '全部页',
  odd: '奇数页',
  even: '偶数页',
  png: 'PNG',
  jpg: 'JPG',
  webp: 'WebP',
  tiff: 'TIFF',
  bmp: 'BMP',
  none: '无压缩',
  deflate: 'Deflate',
  vertical: '纵向长图',
  horizontal: '横向长图',
  white: '白底',
  black: '黑底',
  keep: '保留匹配页',
  remove: '删除匹配页',
  plain: '自然顺序',
  layout: '版面顺序',
  form_feed: '分页符',
  blank_line: '空行',
  first: '第一个文件',
  second: '第二个文件',
  text: '文字水印',
  image: '图片水印',
  left: '左对齐',
  center: '居中',
  right: '右对齐',
  'bottom-center': '底部居中',
  'bottom-right': '右下角',
  'bottom-left': '左下角',
  'top-center': '顶部居中',
  'top-right': '右上角',
  'top-left': '左上角',
}

const CONTEXT_LABELS: Record<string, Record<string, string>> = {
  angle: {
    '90': '顺时针 90°', '180': '旋转 180°', '270': '顺时针 270°',
    '-90': '逆时针 90°', '-180': '逆时针 180°', '-270': '逆时针 270°',
  },
  'pages_per_sheet': { '2': '2 页/张', '4': '4 页/张', '6': '6 页/张', '9': '9 页/张' },
}

export function choiceLabel(path: string, value: unknown): string {
  const key = String(value)
  return CONTEXT_LABELS[path]?.[key] || LABELS[key] || key
}

export function isPageRange(path: string): boolean {
  return /^(ranges|ranges_first|ranges_second|replacement_ranges)$/.test(path)
}

export function isPageOrder(path: string): boolean {
  return path === 'order'
}

export function isColor(path: string): boolean {
  return path === 'color'
}

export function isPosition(path: string, choices: unknown[]): boolean {
  return path === 'position' && choices.some((c) => String(c).includes('bottom-'))
}

export function isAdvanced(path: string): boolean {
  return (
    path === 'source.password_ref' ||
    path === 'insert_from.password_ref' ||
    path === 'first.password_ref' ||
    path === 'second.password_ref' ||
    path === 'replacement.password_ref' ||
    path === 'output.directory' ||
    path === 'output.conflict' ||
    path === 'name_template' ||
    path === 'filename' ||
    path === 'filename_prefix'
  )
}

export function isOutputSetting(path: string): boolean {
  return path === 'output.directory' || path === 'output.conflict'
}

const SLIDERS: Record<string, SliderSpec> = {
  dpi: { min: 72, max: 300, step: 12, unit: 'dpi', presets: [72, 96, 150, 200, 300] },
  quality: { min: 40, max: 100, step: 5, unit: '%', presets: [55, 65, 75, 90] },
  opacity: { min: 0.05, max: 1, step: 0.05, presets: [0.1, 0.15, 0.3, 0.5] },
  font_size: { min: 6, max: 96, step: 1, unit: 'pt', presets: [9, 10, 14, 24, 48] },
  margin_mm: { min: 0, max: 40, step: 1, unit: 'mm', presets: [0, 6, 10, 15, 20] },
  margin_top_mm: { min: 0, max: 40, step: 1, unit: 'mm', presets: [0, 10, 20] },
  margin_bottom_mm: { min: 0, max: 40, step: 1, unit: 'mm', presets: [0, 10, 20] },
  margin_left_mm: { min: 0, max: 40, step: 1, unit: 'mm', presets: [0, 10, 20] },
  margin_right_mm: { min: 0, max: 40, step: 1, unit: 'mm', presets: [0, 10, 20] },
  gap_mm: { min: 0, max: 30, step: 1, unit: 'mm', presets: [0, 4, 6, 10] },
  rotation: { min: -180, max: 180, step: 5, unit: '°', presets: [-45, 0, 45, 90, 180] },
  x_mm: { min: 0, max: 200, step: 1, unit: 'mm', presets: [10, 20, 40] },
  y_mm: { min: 0, max: 280, step: 1, unit: 'mm', presets: [10, 20, 40] },
  width_mm: { min: 0, max: 297, step: 1, unit: 'mm' },
  height_mm: { min: 0, max: 420, step: 1, unit: 'mm' },
  box_width_mm: { min: 20, max: 210, step: 5, unit: 'mm' },
  pages_per_file: { min: 1, max: 100, step: 1, unit: '页', presets: [2, 5, 10, 20] },
  max_size_mb: { min: 1, max: 50, step: 1, unit: 'MB', presets: [2, 5, 10, 20] },
  width_px: { min: 100, max: 1600, step: 50, unit: 'px', presets: [300, 400, 800, 1200] },
  image_scale: { min: 0.1, max: 1, step: 0.05, presets: [0.2, 0.3, 0.5] },
  threshold: { min: 0.0001, max: 0.02, step: 0.0002, presets: [0.0005, 0.001, 0.005] },
  min_pixels: { min: 0, max: 500000, step: 5000, presets: [0, 10000, 50000] },
  context_chars: { min: 0, max: 100, step: 4, unit: '字符' },
  digits: { min: 3, max: 10, step: 1, unit: '位', presets: [4, 6, 8] },
  times: { min: 1, max: 5, step: 1, unit: '次' },
  level: { min: 1, max: 5, step: 1, unit: '级' },
  start: { min: 1, max: 999999, step: 1 },
  start_at: { min: 1, max: 9999, step: 1 },
  page: { min: 1, max: 999, step: 1 },
  position: { min: 1, max: 999, step: 1 },
}

export function sliderSpec(path: string, choices: unknown[]): SliderSpec | null {
  if (choices.length > 0) return null
  return SLIDERS[path] || null
}

export const TOOL_PRESETS: Record<string, Preset[]> = {
  'pdf.compress_preset': [
    { id: 'web', title: '网页发布', subtitle: '96 dpi · JPEG 55 · 最小体积', values: { preset: 'web' } },
    { id: 'email', title: '邮件附件', subtitle: '150 dpi · JPEG 65 · 均衡', values: { preset: 'email' } },
    { id: 'print', title: '高清打印', subtitle: '无损优化 · 保留文字与矢量', values: { preset: 'print' } },
    { id: 'archive', title: '无损归档', subtitle: '保留全部结构 · 仅清理冗余', values: { preset: 'archive' } },
  ],
  'pdf.compress_lossy': [
    { id: 'web', title: '网页分享', subtitle: '96 dpi · 质量 55', values: { dpi: 96, quality: 55, grayscale: false } },
    { id: 'email', title: '邮件附件', subtitle: '150 dpi · 质量 65', values: { dpi: 150, quality: 65, grayscale: false } },
    { id: 'scan', title: '黑白扫描', subtitle: '150 dpi · 灰度 · 质量 75', values: { dpi: 150, quality: 75, grayscale: true } },
  ],
  'pdf.to_images': [
    { id: 'screen', title: '屏幕预览', subtitle: 'PNG · 96 dpi', values: { format: 'png', dpi: 96, quality: 90 } },
    { id: 'share', title: '轻量分享', subtitle: 'JPG · 150 dpi · 75%', values: { format: 'jpg', dpi: 150, quality: 75 } },
    { id: 'print', title: '高清打印', subtitle: 'PNG · 300 dpi', values: { format: 'png', dpi: 300, quality: 90 } },
  ],
  'pdf.watermark': [
    { id: 'copyright', title: '轻量版权', subtitle: '斜向平铺 · 15% 透明', values: { opacity: 0.15, rotation: 45, tile: true, font_size: 48, pages_mode: 'all' } },
    { id: 'center', title: '居中醒目', subtitle: '不平铺 · 30% 透明', values: { opacity: 0.3, rotation: 0, tile: false, font_size: 64, pages_mode: 'all' } },
    { id: 'draft', title: '草稿斜纹', subtitle: '10% 透明 · 大字平铺', values: { opacity: 0.1, rotation: 45, tile: true, font_size: 36, pages_mode: 'all' } },
  ],
  'pdf.add_page_numbers': [
    { id: 'bottom', title: '底部居中', subtitle: '经典页码', values: { position: 'bottom-center', format: '{page}', font_size: 10, skip_first: false } },
    { id: 'corner', title: '右下角', subtitle: '页脚角落', values: { position: 'bottom-right', format: '{page}', font_size: 9, skip_first: false } },
    { id: 'total', title: '第 X / 共 Y 页', subtitle: '显示总页数', values: { position: 'bottom-center', format: '{page} / {total}', font_size: 10, skip_first: true } },
  ],
  'pdf.to_tiff': [
    { id: 'fax', title: '传真件', subtitle: '200 dpi · 灰度', values: { format: 'tiff', dpi: 200, grayscale: true, compression: 'none', multi_page: true } },
    { id: 'archive', title: '扫描归档', subtitle: '300 dpi · 灰度 · Deflate', values: { format: 'tiff', dpi: 300, grayscale: true, compression: 'deflate', multi_page: true } },
    { id: 'preview', title: '彩色预览', subtitle: '150 dpi · 彩色', values: { format: 'tiff', dpi: 150, grayscale: false, compression: 'none', multi_page: true } },
  ],
  'pdf.cover_image': [
    { id: 'thumb', title: '缩略图', subtitle: '400 px · PNG', values: { width_px: 400, format: 'png', dpi: 150 } },
    { id: 'cover', title: '封面图', subtitle: '800 px · JPG', values: { width_px: 800, format: 'jpg', dpi: 150, quality: 90 } },
    { id: 'hd', title: '高清封面', subtitle: '1200 px · PNG', values: { width_px: 1200, format: 'png', dpi: 200 } },
  ],
  'pdf.header_footer': [
    { id: 'page', title: '仅页脚页码', subtitle: '{page} / {total}', values: { footer_text: '{page} / {total}', header_text: '', alignment: 'center', skip_first: false } },
    { id: 'title', title: '页眉标题 + 页码', subtitle: '{title} · {page}', values: { header_text: '{title}', footer_text: '{page}', alignment: 'center', skip_first: true } },
  ],
  'pdf.sanitize': [
    { id: 'strict', title: '彻底清理', subtitle: '移除元数据、脚本、附件与链接', values: { remove_metadata: true, remove_xmp: true, remove_thumbnails: true, remove_scripts: true, remove_attachments: true, remove_links: true } },
    { id: 'safe', title: '保留链接', subtitle: '仅清理隐藏信息与脚本', values: { remove_metadata: true, remove_xmp: true, remove_thumbnails: true, remove_scripts: true, remove_attachments: true, remove_links: false } },
  ],
}

export const COLOR_SWATCHES = ['#000000', '#333333', '#808080', '#D97757', '#6A9BCC', '#788C5D', '#B4432A', '#FFFFFF']

const FIELD_LABELS: Record<string, string> = {
  'source.path': '源 PDF 文件',
  'source.password_ref': '源文件密码',
  'insert_from.path': '插入来源 PDF',
  'insert_from.password_ref': '插入来源密码',
  'first.path': '第一个 PDF',
  'first.password_ref': '第一个文件密码',
  'second.path': '第二个 PDF',
  'second.password_ref': '第二个文件密码',
  'replacement.path': '替换用 PDF',
  'replacement.password_ref': '替换文件密码',
  'output.directory': '输出目录',
  'output.conflict': '同名冲突策略',
  angle: '旋转角度',
  ranges: '页码范围',
  ranges_first: '第一个文件的页码',
  ranges_second: '第二个文件的页码',
  replacement_ranges: '替换文件的页码',
  order: '页面顺序',
  position: '位置',
  start_at: '起始页码',
  skip_first: '跳过首页',
  font_size: '字号',
  color: '颜色',
  grayscale: '灰度模式',
  margin_mm: '边距',
  margin_top_mm: '上边距',
  margin_bottom_mm: '下边距',
  margin_left_mm: '左边距',
  margin_right_mm: '右边距',
  gap_mm: '间距',
  dpi: '分辨率',
  quality: '图像质量',
  opacity: '不透明度',
  rotation: '旋转角度',
  tile: '平铺水印',
  behind: '置于正文下方',
  page: '目标页码',
  all_pages: '应用到全部页',
  bold: '加粗',
  align: '对齐方式',
  alignment: '对齐方式',
  keep_aspect: '保持宽高比',
  threshold: '空白判定阈值',
  dry_run: '仅检测不修改',
  keyword: '关键词',
  regex: '正则表达式',
  case_sensitive: '区分大小写',
  mode: '处理方式',
  dedupe: '去重',
  min_pixels: '最小像素数',
  remove_metadata: '移除基本信息',
  remove_xmp: '移除 XMP 元数据',
  remove_thumbnails: '移除缩略图',
  remove_scripts: '移除脚本与动作',
  remove_attachments: '移除内嵌附件',
  remove_links: '移除超链接',
  include_page_geometry: '包含页面尺寸',
  include_metadata: '包含元数据',
  context_chars: '上下文字符数',
  keywords: '关键词列表',
  expected_sha256: '预期 SHA-256',
  multi_page: '输出多页 TIFF',
  compression: '压缩方式',
  odd_even_different: '奇偶页内容不同',
  header_text: '页眉文字',
  footer_text: '页脚文字',
  even_header_text: '偶数页页眉',
  even_footer_text: '偶数页页脚',
  name_template: '命名模板',
  filename: '输出文件名',
  filename_prefix: '文件名前缀',
  import_outline: '导入书签目录',
  clear_existing: '清空原有信息',
  title: '标题',
  author: '作者',
  subject: '主题',
  creator: '创建者',
  producer: '生成器',
  first: '起始文件',
  second: '插入来源',
  pages_per_sheet: '每张页数',
  pages_per_file: '每文件页数',
  max_size_mb: '单文件上限',
  level: '书签层级',
  paper: '纸张尺寸',
  orientation: '页面方向',
  fit: '适配方式',
  direction: '拼接方向',
  background: '背景色',
  start_with: '起始文件',
  join_with: '分页符形式',
  reading_order: '阅读顺序',
  preset: '压缩预设',
  image_scale: '图片缩放',
  width_px: '输出宽度',
  images: '图片列表',
  inputs: 'PDF 文件列表',
  files: '附件列表',
  prefix: '编号前缀',
  suffix: '编号后缀',
  digits: '编号位数',
  start: '起始编号',
  times: '重复次数',
  password: '密码',
  user_password: '打开密码',
  owner_password: '权限密码',
  permissions: '允许的权限',
}

export function fieldLabel(field: { path: string; label: string }): string {
  return FIELD_LABELS[field.path] || field.label
}
