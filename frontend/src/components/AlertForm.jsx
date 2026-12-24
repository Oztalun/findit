import { useState } from 'react'
import { createAlert } from '../api/client.js'

export default function AlertForm({ query }) {
  const [open, setOpen] = useState(false)
  const [email, setEmail] = useState('')
  const [consent, setConsent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [done, setDone] = useState(null)

  async function submit(event) {
    event.preventDefault()
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return setError('이메일 주소를 확인해 주세요.')
    if (!consent) return setError('이메일 수집·이용에 동의해 주세요.')

    setError('')
    setBusy(true)
    try {
      setDone(await createAlert(query, email))
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  if (done) {
    return (
      <p className="notice" role="status">
        알림을 신청했습니다. 닮은 습득물이 등록되면 {done.email}로 메일을 보냅니다. (
        {new Date(done.expires_at).toLocaleDateString('ko-KR')}까지) 해지 링크는 메일에 담겨
        있습니다.
      </p>
    )
  }

  return (
    <section className="alert-box">
      <p>찾는 물건이 없나요? 닮은 습득물이 새로 등록되면 메일로 알려드립니다.</p>
      {!open ? (
        <button type="button" onClick={() => setOpen(true)}>
          알림 받기
        </button>
      ) : (
        <form onSubmit={submit} noValidate>
          <label className="field">
            이메일
            <input type="email" value={email} autoComplete="email" onChange={(e) => setEmail(e.target.value)} />
          </label>
          <ul className="hint">
            <li>수집 항목: 이메일 주소, 사진에서 추출한 벡터 (사진은 저장하지 않음)</li>
            <li>수집·이용 목적: 유사 습득물 알림</li>
            <li>보관 기간: 30일 또는 해지 시까지</li>
          </ul>
          <label className="consent">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
            이메일 수집·이용에 동의합니다 (필수)
          </label>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          <button type="submit" disabled={busy}>
            {busy ? '신청 중...' : '알림 신청'}
          </button>
        </form>
      )}
    </section>
  )
}
