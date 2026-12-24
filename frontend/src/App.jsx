import { useState } from 'react'
import { Link, Navigate, Route, Routes } from 'react-router-dom'
import CancelAlertPage from './pages/CancelAlertPage.jsx'
import ItemPage from './pages/ItemPage.jsx'
import ResultsPage from './pages/ResultsPage.jsx'
import SearchPage from './pages/SearchPage.jsx'

export default function App() {
  // 검색 조건과 결과는 메모리에만 둔다. 새로고침하면 사라지고 결과 화면은 / 로 이동한다.
  const [search, setSearch] = useState(null)

  return (
    <>
      <header className="header">
        <Link to="/">findit</Link>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<SearchPage search={search} onResult={setSearch} />} />
          <Route path="/results" element={<ResultsPage search={search} />} />
          <Route path="/items/:atcId/:fdSn" element={<ItemPage hasSearch={search !== null} />} />
          <Route path="/alerts/cancel/:token" element={<CancelAlertPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  )
}
