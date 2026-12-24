# findit

내가 찍어둔 사진 한 장으로 유실물을 찾는 서비스. 경찰청 습득물 사진과 CLIP 유사도를 비교한다.

- [기획서](docs/기획서.md), [설계와 API 계약](docs/02-design/features/findit.design.md)
- 상세 설명: [backend/README.md](backend/README.md), [frontend/README.md](frontend/README.md)

## 실행

Python(3.14에서 확인)과 Node.js(26에서 확인)가 필요하다. 터미널 두 개를 쓴다.

### 1. 백엔드 (http://localhost:8000)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Git Bash: source .venv/Scripts/activate, macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux, Git Bash: cp .env.example .env
python manage.py migrate
python manage.py load_sample    # 샘플 습득물 9건
python manage.py runserver
```

CLIP 가중치는 처음 한 번 Hugging Face에서 내려받는다.

### 2. 프론트엔드 (http://localhost:5173)

```bash
cd frontend
npm install
npm run dev
```

## 시연 순서

샘플 데이터의 습득일은 2026-12-01 이후다. 검색할 때 분실일을 2026-12-01로, 분류를 "지갑"으로 고른다. 시험용 사진은 `backend/items/sample/photos/02.jpg`를 쓰면 된다.

알림 메일까지 보려면 `load_sample`보다 알림 신청을 먼저 한다. 알림은 새로 저장되는 습득물과만 비교한다.

1. `backend/db.sqlite3`와 `backend/media/`가 있으면 지우고 `python manage.py migrate`
2. `python manage.py runserver`, `npm run dev`
3. 화면에서 검색(결과 0건), "알림 받기"로 신청
4. 다른 터미널에서 `python manage.py load_sample` 실행. 메일이 그 콘솔에 출력된다(한글 본문은 base64로 보일 수 있다).
5. 다시 검색해 결과와 상세 화면 확인
6. 메일의 해지 링크를 열어 해지 (콘솔에서 base64로 보이면 실제 SMTP를 설정해 메일로 확인하는 편이 쉽다)

## 설정 (`backend/.env`)

`.env`는 커밋하지 않는다. 값을 바꾸면 백엔드를 다시 시작한다.

| 항목 | 내용 | 비워 두면 |
|---|---|---|
| `POLICE_API_KEY` | 공공데이터포털 [경찰청 습득물 정보 조회 서비스](https://www.data.go.kr/data/15058696/openapi.do) 인증키 | 샘플 데이터만 사용 |
| `DJANGO_SECRET_KEY` | Django 비밀 키 | 개발용 고정값 |
| `FRONTEND_URL` | 메일 링크의 앞부분 | `http://localhost:5173` |
| `ALERT_SIMILARITY_THRESHOLD` | 알림을 보낼 최소 유사도 | `0.88` |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | SMTP 발송 설정 | 메일을 콘솔에 출력 |

키를 넣은 뒤에는 `python manage.py sync_items --interval 60`으로 주기적으로 수집한다.

프론트가 다른 주소의 백엔드를 쓰려면 `frontend/.env`에 `VITE_API_BASE`를 둔다.

## 테스트

```bash
cd backend && python manage.py test
cd frontend && npm test && npm run build
```

## 배포 전에 남은 일

- 실제 API 키로 응답 형식, 오퍼레이션 경로, 분류·지역 코드 확인 (지금은 모두 미검증)
- 실제 사진 쌍으로 정확도 측정과 알림 임계값 결정. 현재 임계값으로는 같은 분류의 다른 물건에도 메일이 간다.
- 실제 SMTP 발송 확인
- 운영 설정: `DEBUG` 끄기, `ALLOWED_HOSTS`와 CORS 주소, 비밀 키, 사진 파일 제공, WSGI 서버, DB
- 알림 신청의 요청 횟수 제한과 이메일 소유 확인 (지금은 남의 주소로도 신청할 수 있다)
