import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'
import App from './App.jsx'

const CODES = {
  categories: [{ code: 'PRH000', name: '지갑' }],
  regions: [{ code: 'LCA000', name: '서울특별시' }],
}

export const ITEM = {
  atc_id: 'F2026120100000001',
  fd_sn: 1,
  name: '검정색 반지갑',
  place: '서울마포경찰서',
  found_date: '2026-12-01',
  image_url: 'http://localhost:8000/media/items/a.jpg',
  similarity: 0.91,
}

export const reply = (status, body) =>
  new Response(body === undefined ? null : JSON.stringify(body), { status })

// 백엔드 없이 돌 수 있도록 fetch를 가짜로 바꾼다. routes의 키는 "METHOD /경로".
export function mockFetch(routes) {
  const fetch = vi.fn(async (url, options = {}) => {
    const key = `${options.method || 'GET'} ${new URL(url).pathname}`
    if (key === 'GET /api/codes/') return reply(200, CODES)
    if (!routes[key]) throw new Error(`no mock: ${key}`)
    return routes[key]()
  })
  vi.stubGlobal('fetch', fetch)
  URL.createObjectURL = () => 'blob:test'
  URL.revokeObjectURL = () => {}
  return fetch
}

export function renderAt(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

export async function search() {
  await screen.findByRole('option', { name: '지갑' })
  const photo = new File(['x'], 'wallet.jpg', { type: 'image/jpeg' })
  fireEvent.change(screen.getByLabelText('+ 사진 추가'), { target: { files: [photo] } })
  fireEvent.change(screen.getByLabelText('분실일'), { target: { value: '2026-01-01' } })
  fireEvent.change(screen.getByLabelText('분류'), { target: { value: 'PRH000' } })
  fireEvent.click(screen.getByRole('button', { name: '닮은 습득물 찾기' }))
}
