export interface Group {
  key: string
  title: string
  subtitle: string
  count: number
}

export interface ToolBrief {
  id: string
  title: string
  description: string
  category: string
  group: string
  group_title: string
  risk: 'low' | 'medium' | 'high' | 'critical'
  template: string
  catalog_refs: string[]
  output_kind: string
}

export interface Field {
  path: string
  label: string
  widget: string
  required: boolean
  description: string
  choices: unknown[]
  value: unknown
  fieldType: string
}

export interface ToolDetail {
  tool: ToolBrief
  fields: Field[]
  schema: Record<string, unknown>
  ui_schema: Record<string, unknown>
}

export interface Artifact {
  name: string
  path: string
  size: number
}

export interface TaskRecord {
  id: string
  tool_id: string
  status: 'running' | 'succeeded' | 'failed'
  detail: string
  artifacts: Artifact[]
  payload: Record<string, unknown>
  error: { code: string; message: string } | null
  started: number
  finished: number | null
}

export interface Preview {
  name: string
  size: number
  sha256: string
  page_count?: number
  preview_page?: number
  image?: string
}

export interface PageInfo {
  index: number
  width: number
  height: number
  rotation: number
}

export interface PageCatalog {
  name: string
  page_count: number
  pages: PageInfo[]
}

export interface Thumbnail {
  page: number
  image: string
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init)
  const data = await response.json()
  if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`)
  return data as T
}

function post<T>(url: string, body: unknown): Promise<T> {
  return request<T>(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export const api = {
  health: () => request<{ ok: boolean; tools: number; default_output: string }>('/api/health'),
  groups: () => request<{ groups: Group[] }>('/api/groups').then((r) => r.groups),
  tools: () => request<{ tools: ToolBrief[] }>('/api/tools').then((r) => r.tools),
  tool: (id: string) => request<ToolDetail>(`/api/tools/${encodeURIComponent(id)}`),
  tasks: () => request<{ tasks: TaskRecord[] }>('/api/tasks').then((r) => r.tasks),
  run: (tool_id: string, params: Record<string, unknown>) =>
    post<{ task_id: string }>('/api/run', { tool_id, params }),
  pick: (kind: 'file' | 'directory' | 'files', title: string, filter: 'pdf' | 'images' | 'all') =>
    post<{ path?: string; paths?: string[] }>('/api/pick', { kind, title, filter }),
  open: (path: string) => post<{ ok: boolean }>('/api/open', { path }),
  preview: (path: string, page = 0) => post<Preview>('/api/preview', { path, page }),
  pages: (path: string) => request<PageCatalog>(`/api/pages?path=${encodeURIComponent(path)}`),
  thumbnails: (path: string, pages?: number[], size = 96) =>
    post<{ page_count: number; thumbs: Thumbnail[] }>('/api/thumbnails', { path, pages, size }),
}
