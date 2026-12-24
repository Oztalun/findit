const BASE = (import.meta.env.VITE_API_BASE || 'http://localhost:8000').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

async function request(path, options) {
  let response
  try {
    response = await fetch(BASE + path, options)
  } catch {
    throw new ApiError('서버에 연결할 수 없습니다. 네트워크를 확인한 뒤 다시 시도해 주세요.', 0)
  }
  if (response.status === 204) return null

  const data = await response.json().catch(() => null)
  if (!response.ok || data === null) {
    throw new ApiError(
      data?.detail || '요청을 처리하지 못했습니다. 잠시 후 다시 시도해 주세요.',
      response.status,
    )
  }
  return data
}

// 검색과 알림 신청이 같은 필드를 쓴다.
function searchForm({ photos, lostDate, category, region }) {
  const form = new FormData()
  photos.forEach((photo) => form.append('photos', photo))
  form.append('lost_date', lostDate)
  form.append('category', category)
  if (region) form.append('region', region)
  return form
}

export const getCodes = () => request('/api/codes/')

export const searchItems = (query) =>
  request('/api/search/', { method: 'POST', body: searchForm(query) })

export const getItem = (atcId, fdSn) =>
  request(`/api/items/${encodeURIComponent(atcId)}/${encodeURIComponent(fdSn)}/`)

export function createAlert(query, email) {
  const form = searchForm(query)
  form.append('email', email)
  form.append('consent', 'true')
  return request('/api/alerts/', { method: 'POST', body: form })
}

export const cancelAlert = (token) =>
  request(`/api/alerts/${encodeURIComponent(token)}/`, { method: 'DELETE' })
