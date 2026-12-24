# findit 설계 (백엔드/프론트엔드 계약)

## 1. 실행 환경

| 대상 | 주소 |
|---|---|
| 백엔드 | `http://localhost:8000` |
| 프론트 | `http://localhost:5173` |

- 프론트는 `VITE_API_BASE`(기본 `http://localhost:8000`)로 서버를 호출한다.
- 백엔드는 CORS로 `http://localhost:5173`, `http://127.0.0.1:5173`을 허용한다.
- 인증, 세션, 쿠키, CSRF 토큰은 쓰지 않는다.

## 2. API

모든 경로는 끝에 `/`가 있다. 오류 응답은 항상 `{"detail": "사용자에게 보여줄 한국어 메시지"}`이다.

### GET /api/codes/

분류와 지역 목록. 프론트는 코드를 하드코딩하지 않고 이 응답을 쓴다.

```json
{
  "categories": [{"code": "PRA000", "name": "가방"}],
  "regions": [{"code": "LCA000", "name": "서울특별시"}]
}
```

### POST /api/search/ (multipart/form-data)

| 필드 | 필수 | 내용 |
|---|---|---|
| `photos` | O | 파일 1~3개. 같은 필드명 반복. JPEG/PNG/WEBP, 장당 10MB 이하 |
| `lost_date` | O | `YYYY-MM-DD`, 미래 날짜 불가 |
| `category` | O | 분류 코드 |
| `region` | X | 지역 코드. 빈 값 또는 생략이면 전체 |

200:

```json
{
  "count": 1,
  "results": [
    {
      "atc_id": "F2026120100000001",
      "fd_sn": 1,
      "name": "검정색 반지갑",
      "color": "블랙(검정)",
      "category": "PRH000",
      "found_date": "2026-12-01",
      "place": "서울마포경찰서",
      "image_url": "http://localhost:8000/media/items/F2026120100000001_1.jpg",
      "similarity": 0.91
    }
  ]
}
```

- `results`는 `similarity` 내림차순, 최대 20개. 없으면 빈 배열.
- `similarity`는 코사인 유사도(최대 1.0). 화면에는 후보로만 제시하고 "일치"라고 단정하지 않는다.
- `image_url`은 절대 URL이다. 사진이 없는 항목은 검색에 나오지 않는다.
- 후보 조건: 분류 일치, 지역 일치(지정 시), `found_date >= lost_date`.

### GET /api/items/{atc_id}/{fd_sn}/

200:

```json
{
  "atc_id": "F2026120100000001",
  "fd_sn": 1,
  "name": "검정색 반지갑",
  "color": "블랙(검정)",
  "category": "PRH000",
  "category_name": "지갑",
  "found_date": "2026-12-01",
  "place": "서울마포경찰서",
  "found_place": "홍대입구역 인근",
  "org_name": "서울마포경찰서",
  "tel": "02-000-0000",
  "status": "보관중",
  "region": "LCA000",
  "region_name": "서울특별시",
  "image_url": "http://localhost:8000/media/items/F2026120100000001_1.jpg"
}
```

- 없으면 404. 모르는 값은 빈 문자열.
- 키가 있으면 열 때 상세 API를 다시 호출해 갱신한다. 호출이 실패하면 저장된 값을 돌려준다.

### POST /api/alerts/ (multipart/form-data)

검색 필드(`photos`, `lost_date`, `category`, `region`)에 `email`, `consent`(`true`여야 함)를 더한다.

201: `{"email": "a@example.com", "expires_at": "2027-01-23T12:00:00+09:00"}`

토큰은 응답에 담지 않고 메일로만 보낸다. 사진은 벡터로 바꾼 직후 삭제하고 벡터만 저장한다.

### DELETE /api/alerts/{token}/

204. 없거나 이미 해지했으면 404. 해지하면 벡터와 이메일을 삭제한다.

## 3. 코드 목록

백엔드 한 파일에서만 관리한다. **분류·지역 코드는 API 키로 검증하지 못한 값이다.** 키를 받으면 공통코드 조회 결과와 대조한다.

분류: PRA000 가방, PRO000 귀금속, PRB000 도서용품, PRD000 산업용품, PRQ000 쇼핑백, PRE000 스포츠용품, PRR000 악기, PRK000 의류, PRF000 자동차(열쇠), PRG000 전자기기, PRH000 지갑, PRI000 컴퓨터, PRJ000 휴대폰, PRZ000 기타

개인정보가 보이므로 수집과 검색에서 제외: PRC000 서류, PRL000 현금, PRM000 유가증권, PRN000 증명서, PRP000 카드

지역: LCA000 서울특별시, LCH000 강원도, LCI000 경기도, LCJ000 경상남도, LCK000 경상북도, LCL000 전라남도, LCM000 전라북도, LCN000 충청남도, LCO000 충청북도, LCP000 제주특별자치도, LCQ000 광주광역시, LCR000 대구광역시, LCS000 대전광역시, LCT000 부산광역시, LCU000 울산광역시, LCV000 인천광역시, LCW000 세종특별자치시

## 4. 화면 상태

| 경로 | 상태 |
|---|---|
| `/` | 입력 / 입력 오류 / 검색 중(버튼 비활성) / 서버 오류 |
| `/results` | 카드 목록 / 결과 0개(알림 신청 안내) / 알림 신청 폼 / 신청 중 / 신청 완료 / 신청 오류. 새로고침 등으로 검색 상태가 없으면 `/`로 이동 |
| `/items/:atcId/:fdSn` | 로딩 / 표시(관리ID와 수령 안내 포함) / 404 / 서버 오류. 직접 접속 가능해야 함 |
| `/alerts/cancel/:token` | 해지 확인 버튼 / 처리 중 / 해지 완료 / 이미 해지됨(404) / 서버 오류. 버튼을 눌러야 DELETE 호출 |

- 모바일 폭(360px)에서 쓰기 편해야 한다.
- 업로드 사진 미리보기와 삭제를 제공한다.
- 알림 폼에는 이메일 수집·이용 동의(목적: 유사 습득물 알림, 보관: 30일 또는 해지 시까지)를 표시한다.

## 5. 백엔드 동작

- 구조: `backend/config`, `items`(모델, 수집), `matching`(임베딩, 유사도), `api`(뷰, 알림)
- `FoundItem`은 `(atc_id, fd_sn)` 유일. `Alert`, `AlertNotification`은 기획서 5.5를 따른다.
- 임베딩: CLIP ViT-B/32. 테스트는 모델 다운로드 없이 가짜 임베더로 돈다.
- `python manage.py load_sample`: 샘플 XML과 샘플 사진을 적재한다. 키와 네트워크 없이(모델 다운로드 제외) 동작하고, 여러 번 실행해도 중복이 없다.
- `python manage.py sync_items`: 분류, 지역 코드별로 목록을 호출하고, 새 항목만 상세 호출, 사진 저장, 임베딩, 알림 매칭을 한다. 만료된 알림은 삭제한다. 키가 없으면 안내 메시지를 내고 끝낸다. `--interval 분` 옵션으로 반복한다.
- 샘플 모드에서 알림을 시연할 수 있도록 `load_sample`도 새 항목에 알림 매칭을 실행한다.
- 알림은 유사도가 `ALERT_SIMILARITY_THRESHOLD`(임시 기본값 0.88, 근거는 backend/README.md) 이상일 때, 항목당 한 번만 보낸다.
- 메일에는 `{FRONTEND_URL}/items/{atc_id}/{fd_sn}`과 `{FRONTEND_URL}/alerts/cancel/{token}` 링크를 넣는다. `FRONTEND_URL` 기본값은 `http://localhost:5173`.
- `.env` 항목(`backend/.env.example`): `POLICE_API_KEY`, `DJANGO_SECRET_KEY`, `FRONTEND_URL`, `ALERT_SIMILARITY_THRESHOLD`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`. `EMAIL_HOST`가 없으면 콘솔 출력.

## 6. 작업 분해와 순서

| 순서 | 백엔드 | 프론트엔드 (이 계약 기준으로 병행) |
|---|---|---|
| 1 | `feat/backend-items`: 골격, 모델, XML 파싱, `load_sample`, `sync_items`, codes, 상세 API | `feat/frontend-search`: 골격, 검색, 결과, 상세 |
| 2 | `feat/backend-search`: 임베딩, 검색 API | |
| 3 | `feat/backend-alerts`: 알림 API, 매칭, 메일 | `feat/frontend-alerts`: 알림 신청, 해지 화면 |

- 모든 PR의 대상은 `dev`. PM이 검토하고 테스트 통과 후 병합한다.
- 각 폴더에 `README.md`(설치, 실행, 테스트 명령)를 둔다.
- 백엔드는 `backend/`, 프론트는 `frontend/`만 수정한다.
