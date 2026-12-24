# findit 백엔드

Django + Django REST framework. 계약은 [`docs/02-design/features/findit.design.md`](../docs/02-design/features/findit.design.md).

## 설치

Python 3.14에서 확인했습니다. 아래 명령은 모두 `backend/`에서 실행합니다.

```bash
python -m venv .venv
.venv/Scripts/activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # 없어도 기본값으로 동작합니다
python manage.py migrate
```

## 실행

```bash
python manage.py load_sample  # 샘플 습득물 적재 (키 불필요, 반복 실행 가능)
python manage.py runserver    # http://localhost:8000
```

`load_sample`과 검색을 처음 실행할 때 CLIP(`openai/clip-vit-base-patch32`) 가중치를 Hugging Face에서 내려받습니다. 그 뒤로는 캐시를 씁니다.

Linux 서버에서 CPU만 쓸 때는 `pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu`를 먼저 실행하면 CUDA 패키지를 받지 않습니다.

## 실제 데이터 수집

`.env`에 `POLICE_API_KEY`를 넣고 실행합니다.

```bash
python manage.py sync_items                  # 최근 7일
python manage.py sync_items --days 30
python manage.py sync_items --interval 60    # 60분마다 반복
```

한 번 수집할 때 목록 API를 분류 14개 x 지역 17개 = 238회 이상 호출하고, 새 항목마다 상세 API와 사진을 한 번씩 요청합니다.

## 테스트

```bash
python manage.py test
```

테스트는 가짜 임베더를 써서 모델 다운로드 없이 돕니다.

## 아직 검증하지 않은 것

API 인증키가 없어 실제 API를 한 번도 호출하지 않았습니다.

| 항목 | 상태 |
|---|---|
| 요청 파라미터, 응답 필드 이름 | 공공데이터포털 설명 페이지 기준, 실제 응답 미확인 |
| 오퍼레이션 경로 (`getLosfundInfoAccToClAreaPd`, `getLosfundDetailInfo`) | 미확인 |
| 응답 봉투(`resultCode` 등), 날짜 형식(`YYYY-MM-DD`), 사진 없음 표시(`no_img`) | 추정 |
| 분류, 지역 코드 (`items/codes.py`) | 미확인. 키를 받으면 공통코드 조회 결과와 대조 |
| 호출 제한 | 미확인 |

`items/sample/`의 XML과 사진은 직접 만든 가짜 데이터입니다.

현재 설정은 개발용입니다(`DEBUG` 켜짐). 배포 전에 바꿔야 합니다.
