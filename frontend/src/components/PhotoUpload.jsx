import { useEffect, useState } from 'react'

export const MAX_PHOTOS = 3
const MAX_BYTES = 10 * 1024 * 1024
const TYPES = ['image/jpeg', 'image/png', 'image/webp']

function Preview({ file, onRemove }) {
  const [url, setUrl] = useState('')

  useEffect(() => {
    const next = URL.createObjectURL(file)
    setUrl(next)
    return () => URL.revokeObjectURL(next)
  }, [file])

  return (
    <li className="preview">
      {url && <img src={url} alt={file.name} />}
      <button type="button" onClick={onRemove} aria-label={`${file.name} 삭제`}>
        ×
      </button>
    </li>
  )
}

export default function PhotoUpload({ photos, onChange }) {
  const [error, setError] = useState('')

  function add(event) {
    const files = Array.from(event.target.files)
    event.target.value = '' // 지운 사진을 다시 고를 수 있게 한다.

    const valid = files.filter((f) => TYPES.includes(f.type) && f.size <= MAX_BYTES)
    const next = [...photos, ...valid]
    if (valid.length < files.length) {
      setError('JPEG, PNG, WEBP 사진만 장당 10MB까지 올릴 수 있습니다.')
    } else if (next.length > MAX_PHOTOS) {
      setError(`사진은 ${MAX_PHOTOS}장까지 올릴 수 있습니다.`)
    } else {
      setError('')
    }
    onChange(next.slice(0, MAX_PHOTOS))
  }

  return (
    <div className="field">
      <span>
        분실물 사진 ({photos.length}/{MAX_PHOTOS})
      </span>
      <ul className="previews">
        {photos.map((file, index) => (
          <Preview
            key={`${file.name}-${file.lastModified}-${index}`}
            file={file}
            onRemove={() => {
              setError('')
              onChange(photos.filter((_, i) => i !== index))
            }}
          />
        ))}
        {photos.length < MAX_PHOTOS && (
          <li>
            <label className="add-photo">
              + 사진 추가
              <input type="file" accept={TYPES.join(',')} multiple onChange={add} />
            </label>
          </li>
        )}
      </ul>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
