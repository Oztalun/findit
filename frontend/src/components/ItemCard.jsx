import { Link } from 'react-router-dom'

export default function ItemCard({ item }) {
  return (
    <li>
      <Link className="card" to={`/items/${item.atc_id}/${item.fd_sn}`}>
        <img src={item.image_url} alt="" loading="lazy" />
        <div>
          <strong>{item.name}</strong>
          <span>보관장소 {item.place || '정보 없음'}</span>
          <span>습득일 {item.found_date}</span>
          <span className="score">유사도 {Math.round(item.similarity * 100)}%</span>
        </div>
      </Link>
    </li>
  )
}
