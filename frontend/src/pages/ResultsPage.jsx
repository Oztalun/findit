import { Link, Navigate } from 'react-router-dom'
import AlertForm from '../components/AlertForm.jsx'
import ItemCard from '../components/ItemCard.jsx'

export default function ResultsPage({ search }) {
  if (!search) return <Navigate to="/" replace />
  const { results } = search

  return (
    <>
      <h1>닮은 습득물 {results.length}건</h1>
      {results.length > 0 ? (
        <>
          <p className="hint">유사도 순의 후보입니다. 사진과 정보를 직접 확인해 주세요.</p>
          <ul className="cards">
            {results.map((item) => (
              <ItemCard key={`${item.atc_id}-${item.fd_sn}`} item={item} />
            ))}
          </ul>
        </>
      ) : (
        <p>조건에 맞는 습득물이 아직 없습니다. 습득물은 며칠 뒤에 등록되기도 합니다.</p>
      )}
      <AlertForm query={search.query} />
      <Link to="/">조건 바꿔 다시 검색</Link>
    </>
  )
}
