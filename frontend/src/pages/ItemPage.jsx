import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getItem } from '../api/client.js'

export default function ItemPage({ hasSearch }) {
  const { atcId, fdSn } = useParams()
  const [state, setState] = useState({ loading: true })

  useEffect(() => {
    let stale = false
    setState({ loading: true })
    getItem(atcId, fdSn).then(
      (item) => !stale && setState({ item }),
      (error) => !stale && setState({ error }),
    )
    return () => {
      stale = true
    }
  }, [atcId, fdSn])

  const back = hasSearch ? (
    <Link to="/results">검색 결과로</Link>
  ) : (
    <Link to="/">검색하러 가기</Link>
  )

  if (state.loading) return <p>불러오는 중...</p>
  if (state.error) {
    return (
      <>
        <p className="error" role="alert">
          {state.error.status === 404 ? '해당 습득물을 찾을 수 없습니다.' : state.error.message}
        </p>
        {back}
      </>
    )
  }

  const { item } = state
  const rows = [
    ['관리ID', item.atc_id],
    ['습득순번', item.fd_sn],
    ['습득일', item.found_date],
    ['습득장소', item.found_place],
    ['보관장소', item.place],
    ['보관기관', item.org_name],
    ['연락처', item.tel && <a href={`tel:${item.tel}`}>{item.tel}</a>],
    ['보관상태', item.status],
    ['분류', item.category_name],
    ['색상', item.color],
    ['지역', item.region_name],
  ]

  return (
    <>
      <h1>{item.name}</h1>
      {item.image_url && <img className="photo" src={item.image_url} alt={item.name} />}
      <dl>
        {rows.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value || '정보 없음'}</dd>
          </div>
        ))}
      </dl>
      <p className="notice">
        보관기관에 연락해 관리ID <strong>{item.atc_id}</strong>를 알려 주세요. 본인 확인 절차를 거쳐
        수령할 수 있습니다.
      </p>
      {back}
    </>
  )
}
