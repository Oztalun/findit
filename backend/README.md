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

`runserver`(와 WSGI 서버)는 시작할 때 CLIP을 미리 로딩하므로 뜨기까지 몇 초 걸립니다. `test`, `migrate` 같은 다른 명령은 시작할 때 로딩하지 않습니다.

`load_sample`과 검색을 처음 실행할 때 CLIP(`openai/clip-vit-base-patch32`) 가중치를 Hugging Face에서 내려받습니다. 그 뒤로는 캐시를 씁니다.

Linux 서버에서 CPU만 쓸 때는 `pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu`를 먼저 실행하면 CUDA 패키지를 받지 않습니다.

## 이메일 알림

`load_sample`과 `sync_items`는 새로 저장한 습득물마다 알림을 비교하고, 유사도가 `ALERT_SIMILARITY_THRESHOLD`(기본 0.88) 이상이면 메일을 보냅니다.

`.env`에 `EMAIL_HOST`가 없으면 메일 내용을 명령을 실행한 콘솔에 출력합니다. 제목, 받는 사람, 본문을 평문으로 출력하므로 상세·해지 링크를 바로 열 수 있습니다. 실제 발송은 `EMAIL_*` 값을 채웁니다.

알림은 이미 저장된 습득물과는 비교하지 않습니다. 샘플로 시연하려면 아래 순서를 따릅니다.

1. `db.sqlite3`와 `media/`를 지우고 `python manage.py migrate`
2. `python manage.py runserver` 후 화면에서 사진(`items/sample/photos/02.jpg`, 분류 지갑, 분실일 2026-12-01)으로 알림 신청
3. 다른 터미널에서 `python manage.py load_sample`

만료(30일)된 알림은 `sync_items`나 `load_sample`을 실행할 때 삭제합니다. 키가 없어도 삭제하므로, 배포 서버에서는 이 명령이 주기적으로 돌아야 합니다. 발송에 실패한 메일은 다음 실행 때 다시 보냅니다.

### 임계값 0.88의 근거 (임시)

샘플 사진 9장마다 회전, 밝기, 자르기, 배경 변형 6종을 만들어 실제 CLIP 유사도를 측정했습니다.

| 비교 대상 | 최소 | 중앙값 | 최대 |
|---|---|---|---|
| 같은 물건의 변형 (54쌍) | 0.888 | 0.943 | 0.990 |
| 같은 종류의 다른 물건 (48쌍) | 0.849 | 0.926 | 0.961 |
| 다른 종류 (384쌍) | 0.624 | 0.746 | 0.862 |

| 임계값 | 같은 물건 통과 | 같은 종류 다른 물건 통과 |
|---|---|---|
| 0.85 | 100% | 98% |
| 0.88 | 100% | 81% |
| 0.90 | 94% | 75% |
| 0.92 | 69% | 58% |

같은 물건과 같은 종류의 다른 물건은 점수 범위가 크게 겹쳐서, 어떤 값으로도 나눌 수 없습니다. 알림은 후보를 알려 주는 것이고 놓치는 쪽이 더 나쁘다고 보아, 같은 물건 변형이 모두 통과하는 0.88을 골랐습니다. 같은 분류의 다른 물건으로도 메일이 갈 수 있습니다. 샘플은 직접 그린 그림이라 실제 사진의 값과 다를 수 있으므로, 기획서의 2주차 실험(실제 사진 쌍)으로 다시 정해야 합니다.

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
