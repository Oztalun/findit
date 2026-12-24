import { cleanup, fireEvent, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { ITEM, mockFetch, renderAt, reply, search } from './test-utils.jsx'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('검색하면 계약대로 보내고 결과를 보여준다', async () => {
  const fetch = mockFetch({ 'POST /api/search/': () => reply(200, { count: 1, results: [ITEM] }) })
  renderAt('/')
  await search()

  expect(await screen.findByText('검정색 반지갑')).toBeTruthy()
  expect(screen.getByText('유사도 91%')).toBeTruthy()
  const body = fetch.mock.calls.find(([, o]) => o?.method === 'POST')[1].body
  expect([...body.keys()]).toEqual(['photos', 'lost_date', 'category'])
})

test('입력이 빠지면 서버를 호출하지 않는다', async () => {
  const fetch = mockFetch({})
  renderAt('/')
  await screen.findByRole('option', { name: '지갑' })
  fireEvent.click(screen.getByRole('button', { name: '닮은 습득물 찾기' }))

  expect(screen.getByRole('alert').textContent).toBe('사진을 1장 이상 올려 주세요.')
  expect(fetch).toHaveBeenCalledTimes(1)
})

test('서버 오류 메시지를 그대로 보여준다', async () => {
  mockFetch({ 'POST /api/search/': () => reply(400, { detail: '사진을 읽을 수 없습니다.' }) })
  renderAt('/')
  await search()

  expect(await screen.findByText('사진을 읽을 수 없습니다.')).toBeTruthy()
})

test('검색 상태 없이 /results 에 들어오면 검색 화면으로 간다', async () => {
  mockFetch({})
  renderAt('/results')

  expect(await screen.findByRole('button', { name: '닮은 습득물 찾기' })).toBeTruthy()
})

test('상세 화면에 직접 접속할 수 있고 404를 구분한다', async () => {
  mockFetch({
    'GET /api/items/F1/1/': () => reply(200, { ...ITEM, atc_id: 'F1', tel: '' }),
    'GET /api/items/F2/1/': () => reply(404, { detail: 'not found' }),
  })
  renderAt('/items/F1/1')
  expect(await screen.findByRole('heading', { name: '검정색 반지갑' })).toBeTruthy()

  cleanup()
  renderAt('/items/F2/1')
  expect(await screen.findByText('해당 습득물을 찾을 수 없습니다.')).toBeTruthy()
})
