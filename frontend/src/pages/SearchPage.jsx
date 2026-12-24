import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { getCodes, searchItems } from '../api/client.js'
import PhotoUpload from '../components/PhotoUpload.jsx'

// 서버의 날짜 검증과 맞도록 UTC가 아닌 사용자 현지 날짜를 쓴다.
function today() {
  const now = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

export default function SearchPage({ search, onResult }) {
  const navigate = useNavigate()
  const previous = search?.query
  const [photos, setPhotos] = useState(previous?.photos ?? [])
  const [lostDate, setLostDate] = useState(previous?.lostDate ?? '')
  const [category, setCategory] = useState(previous?.category ?? '')
  const [region, setRegion] = useState(previous?.region ?? '')
  const [codes, setCodes] = useState(null)
  const [codesError, setCodesError] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const loadCodes = useCallback(() => {
    setCodesError('')
    getCodes().then(setCodes, (e) => setCodesError(e.message))
  }, [])

  useEffect(loadCodes, [loadCodes])

  async function submit(event) {
    event.preventDefault()
    if (photos.length === 0) return setError('사진을 1장 이상 올려 주세요.')
    if (!lostDate) return setError('분실일을 선택해 주세요.')
    if (lostDate > today()) return setError('분실일은 오늘 이후일 수 없습니다.')
    if (!category) return setError('분류를 선택해 주세요.')

    setError('')
    setBusy(true)
    const query = { photos, lostDate, category, region }
    try {
      const { results } = await searchItems(query)
      onResult({ query, results })
      navigate('/results')
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  return (
    <>
      <h1>사진 한 장으로 유실물 찾기</h1>
      <p className="hint">
        잃어버린 물건의 사진을 올리면 경찰청 습득물 중 닮은 것을 보여드립니다.
      </p>
      {codesError && (
        <div role="alert">
          <p className="error">{codesError}</p>
          <button type="button" className="secondary" onClick={loadCodes}>
            다시 시도
          </button>
        </div>
      )}
      <form onSubmit={submit} noValidate>
        <PhotoUpload photos={photos} onChange={setPhotos} />
        <label className="field">
          분실일
          <input type="date" value={lostDate} max={today()} onChange={(e) => setLostDate(e.target.value)} />
        </label>
        <label className="field">
          분류
          <select value={category} onChange={(e) => setCategory(e.target.value)} disabled={!codes}>
            <option value="">{codes ? '선택해 주세요' : '불러오는 중'}</option>
            {codes?.categories.map((c) => (
              <option key={c.code} value={c.code}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          지역
          <select value={region} onChange={(e) => setRegion(e.target.value)} disabled={!codes}>
            <option value="">전체</option>
            {codes?.regions.map((r) => (
              <option key={r.code} value={r.code}>
                {r.name}
              </option>
            ))}
          </select>
        </label>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button type="submit" disabled={busy || !codes}>
          {busy ? '검색 중...' : '닮은 습득물 찾기'}
        </button>
      </form>
    </>
  )
}
