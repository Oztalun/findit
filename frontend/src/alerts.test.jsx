import { cleanup, fireEvent, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { mockFetch, renderAt, reply, search } from './test-utils.jsx'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('결과 0건에서 동의해야 알림이 신청된다', async () => {
  const fetch = mockFetch({
    'POST /api/search/': () => reply(200, { count: 0, results: [] }),
    'POST /api/alerts/': () =>
      reply(201, { email: 'a@example.com', expires_at: '2027-01-23T12:00:00+09:00' }),
  })
  renderAt('/')
  await search()

  fireEvent.click(await screen.findByRole('button', { name: '알림 받기' }))
  fireEvent.change(screen.getByLabelText('이메일'), { target: { value: 'a@example.com' } })
  fireEvent.click(screen.getByRole('button', { name: '알림 신청' }))
  expect(screen.getByRole('alert').textContent).toBe('이메일 수집·이용에 동의해 주세요.')

  fireEvent.click(screen.getByRole('checkbox'))
  fireEvent.click(screen.getByRole('button', { name: '알림 신청' }))
  expect((await screen.findByRole('status')).textContent).toContain('a@example.com')

  const body = fetch.mock.calls.find(([url]) => url.endsWith('/api/alerts/'))[1].body
  expect([...body.keys()]).toEqual(['photos', 'lost_date', 'category', 'email', 'consent'])
  expect(body.get('consent')).toBe('true')
})

test('해지는 버튼을 눌러야 호출된다', async () => {
  const fetch = mockFetch({ 'DELETE /api/alerts/abc/': () => reply(204) })
  renderAt('/alerts/cancel/abc')
  expect(fetch).not.toHaveBeenCalled()

  fireEvent.click(screen.getByRole('button', { name: '알림 해지' }))
  expect((await screen.findByRole('status')).textContent).toContain('해지했습니다')
})

test('이미 해지된 알림을 구분한다', async () => {
  mockFetch({ 'DELETE /api/alerts/abc/': () => reply(404, { detail: 'not found' }) })
  renderAt('/alerts/cancel/abc')
  fireEvent.click(screen.getByRole('button', { name: '알림 해지' }))

  expect(await screen.findByText('이미 해지되었거나 없는 알림입니다.')).toBeTruthy()
})
