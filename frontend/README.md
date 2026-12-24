# findit 프론트엔드

React(Vite) + React Router. API 계약은 `docs/02-design/features/findit.design.md`를 따른다.

## 설치와 실행

```bash
npm install
npm run dev      # http://localhost:5173
```

백엔드 주소가 `http://localhost:8000`이 아니면 `.env.example`을 `.env`로 복사해 `VITE_API_BASE`를 바꾼다.

## 빌드와 테스트

```bash
npm run build
npm test         # fetch를 가짜로 바꾸므로 백엔드 없이 돈다
```

## 참고

- 검색 결과는 메모리에만 둔다. `/results`를 새로고침하면 `/`로 이동한다.
- `vercel.json`은 `/items/...` 같은 경로에 직접 접속할 수 있게 한다.
