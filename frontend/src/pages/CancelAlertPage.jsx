import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { cancelAlert } from '../api/client.js'

export default function CancelAlertPage() {
  const { token } = useParams()
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState('')

  async function cancel() {
    setStatus('busy')
    setError('')
    try {
      await cancelAlert(token)
      setStatus('done')
    } catch (e) {
      if (e.status === 404) return setStatus('gone')
      setError(e.message)
      setStatus('idle')
    }
  }

  return (
    <>
      <h1>알림 해지</h1>
      {status === 'done' || status === 'gone' ? (
        <>
          <p role="status">
            {status === 'done'
              ? '알림을 해지했습니다. 저장된 이메일과 사진 정보는 삭제되었습니다.'
              : '이미 해지되었거나 없는 알림입니다.'}
          </p>
          <Link to="/">검색하러 가기</Link>
        </>
      ) : (
        <>
          <p>해지하면 더 이상 메일이 오지 않고, 저장된 이메일과 사진 정보가 삭제됩니다.</p>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          <button type="button" onClick={cancel} disabled={status === 'busy'}>
            {status === 'busy' ? '처리 중...' : '알림 해지'}
          </button>
        </>
      )}
    </>
  )
}
