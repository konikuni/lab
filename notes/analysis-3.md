# 문제 3 원인 분석 — 받으면 안 되는 픽업 예약이 들어온다

코드는 고치지 않았다. 담당 서브에이전트의 분석 메모를 메인 대화가 옮겨 적었고, 핵심 줄(`reservations/views.py:51` · `:66`)은 직접 열어 확인했다. 근거는 `docs/request-3.md` · `docs/rules-3.md` · `notes/problems.md` 「요청 3」 · `harness/CONTRACT-3.md` 「재현」 표 · `harness/results/3/measure-repro.json` · 직접 읽은 코드다.

## 1. 왜 틀린가

### 코드 따라가기 (주소 → 뷰 → 템플릿 → 모델)

| 단계 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `bakery/urls.py` → `reservations/urls.py:8` | `reservations/new/` → `views.reservation_new` |
| 뷰: 입력 해석 | `reservations/views.py:30-39` | POST 값에서 매장 · 상품 · 수량 · 날짜 · 시각을 읽는다. 잘못되면 400 |
| 뷰: 규칙 판단 | `views.py:47-70` | `if/elif` 사슬: 수량(RP5) → 날짜 범위(RP4) → 휴무(RP1) → 영업시간(RP2) → 2시간(RP3) → 한도(RP6). 먼저 걸린 안내 하나만 `message`에 담는다 |
| 뷰: 휴무 | `views.py:51-52` | `int(pickup_date.strftime("%w")) == setting.closed_weekday` |
| 뷰: 한도 | `views.py:63-70` | `DailyCapacity`(없으면 기본 20)로 한도를 정하고, `Reservation.objects.filter(store, product, pickup_at=pickup_at)`의 수량 합 `already`를 구해 `already + quantity > daily_limit`이면 안내 |
| 뷰: 저장 | `views.py:72-84` | `message`가 있으면 저장 없이 되돌린다. 없으면 `Reservation` 1건 + `Notification` 1건 저장, 완료 화면 |
| 템플릿 | `templates/reservations/new.html:5`, `_status.html` | `error`를 `#result-message`로 보이고 아래에 「예약 현황」 표 |
| 모델 | `reservations/models.py:8-18`, `21-27`, `32-41` | `PickupSetting.closed_weekday`(0=월 … 6=일), `DailyCapacity.daily_limit`, `Reservation.pickup_at` |
| 표 | `reservations/status.py:15-42` | 저장된 예약을 서울 시각 날짜 · 매장 · 상품으로 묶어 합계와 한도를 비교(표시용) |

### 읽은 대로 계산한 결과 ↔ 잰 값
요일 번호: `strftime("%w")`는 일=0 · 월=1 … 토=6이다. `closed_weekday`는 월=0 … 일=6이다(`models.py:9,14`). `.venv` Python으로 확인했다: 2026-12-07(월) `%w`=1 · `weekday()`=0, 2026-12-06(일) `%w`=0 · `weekday()`=6.

| 경우 | 입력 | 읽은 대로 계산 | 계산값 | 잰 값 |
|---|---|---|---|---|
| 월요일 | 12-07(월) 11:00, 2개 | 수량 · 날짜 통과 → `%w`=1 ≠ 휴무 0 → 영업시간 · 2시간 통과 → 합계 0, 0+2≤20 → 저장 | 예약 완료 P00001 | 예약 완료 P00001 ✔ |
| 일요일 | 12-06(일) 11:00, 2개 | `%w`=0 == 휴무 0 → 「선택한 날(`WEEKDAYS[0]`=월요일)은 본점 휴무일입니다.」 | 위 문구 | 같은 문구 ✔ |
| 한도 초과 | 12-02 11:00에 10개 있음 → 12:00에 3개 | 필터 `pickup_at`=12:00 → 합계 0, 0+3≤12 → 저장 | 예약 완료 P00002 | 예약 완료 P00002 ✔ |
| 딱 채움 | 같은 조건, 12:00에 2개 | 합계 0, 0+2≤12 → 저장 | 예약 완료 | 예약 완료 ✔(규칙으로도 완료라 우연히 같다) |
| 다른 날 | 12-03 11:00에 10개 있음 → 12-02 12:00에 10개 | 합계 0, 0+10≤12 → 저장 | 예약 완료 | 예약 완료 ✔(규칙으로도 완료라 우연히 같다) |

다섯 경우 모두 계산값 = 잰 값이므로 아래 두 코드를 원인으로 본다. 규칙과 다른 세 건이 모두 설명되고, 규칙으로도 완료인 두 경우는 버그와 무관하게 맞는다.

**원인**
- ① 휴무 비교(`views.py:51`)가 일요일=0인 `%w`를 월요일=0인 `closed_weekday`와 비교한다. 월요일은 통과하고 일요일이 거절된다. 문구의 「월요일」은 `WEEKDAYS[closed_weekday]`라서 설정대로 맞게 보이니, 거절된 날(일요일)과 문구(월요일)가 어긋나 사람 눈에 이상하게 보인다.
- ② 한도 합계(`views.py:66`)가 `pickup_at=pickup_at`으로 시각까지 같은 예약만 더한다. 규칙 RP6은 「그날 하루」의 합계다.

### 두 증상은 한 원인인가 — 서로 다른 두 원인이다
| 비교 | 휴무 요일 판정(원인 ①) | 하루 한도(원인 ②) |
|---|---|---|
| 틀린 곳 | `views.py:51` — 요일 번호 체계 | `views.py:66` — 조회 조건의 범위(시각까지 같음) |
| 다루는 값 | 날짜의 요일 vs 설정 `closed_weekday` | 저장된 예약의 수량 합 |
| 서로 영향 | 두 줄은 값을 주고받지 않는다 | 한쪽을 고쳐도 다른 쪽 증상은 남는다 |
| 같은 점 | 둘 다 `reservation_new`의 규칙 판단 사슬(`views.py:47-70`)에 있고, 사슬 앞쪽에서 걸리면 뒤쪽은 실행되지 않는다 | |

모델(`models.py:14`)과 seed는 정의대로 맞고, 틀린 쪽은 뷰다. 고칠 곳은 둘이지만 같은 함수라 수정 파일은 하나다.

## 2. 어떻게 고칠지 — 방법 두 가지
공통: 안내 문구 · 숫자 · 판단 순서(제약 1 · 3)와 예약 1건 + 알림 1건 저장 · 거절 시 저장 0건(제약 2)은 그대로 둔다.

| | 방법 A: `reservation_new`의 두 줄만 바로 고친다 | 방법 B: 규칙 판단을 새 `rules.py`로 옮기며 고친다 |
|---|---|---|
| 하는 일 | 휴무는 `pickup_date.weekday() == setting.closed_weekday`, 합계는 `Reservation.objects.filter(store, product, pickup_at__date=pickup_date)` | 판단 사슬을 `reservations/rules.py` 함수들로 뽑고, 그 안에서 같은 두 가지를 고친다. 뷰는 호출만 한다 |
| 바꾸는 파일 | `reservations/views.py` (1개) | `reservations/views.py` · `reservations/rules.py`(새 파일) (2개) |
| 화면 값 | 문구 · 숫자 · 순서 · 저장 그대로 | 이동하면서 순서나 문구가 틀어질 위험 |
| 위험 | `__date`가 서울 시각 기준인지 확인 필요(아래 추측) | 파일이 늘고, 우선순위 사슬과 저장 코드까지 옮겨 제약 1 · 2를 건드릴 가능성이 커진다. 이번 요청에 필요 없는 구조 변경이다 |

**추천: 방법 A.** 화면 값이 그대로이고 바꾸는 파일이 1개로 더 적다. 요일은 `weekday()`가 모델 정의(0=월)와 같은 체계라 변환 없이 맞는다(`(%w+6)%7`로 맞추는 길도 있지만 더 단순한 쪽을 쓴다).

A에서 지킬 점
- 합계 조건은 서울 시각 날짜가 같은 예약이어야 한다. `settings.py:59,61`의 `TIME_ZONE = "Asia/Seoul"` · `USE_TZ = True`가 그대로여야 한다. 08:00 서울 예약은 UTC로는 전날이라 UTC 날짜로 묶으면 틀린다(표 `status.py:10-14`도 같은 이유로 서울 날짜를 쓴다).
- 판단 순서(수량 → 날짜 범위 → 휴무 → 영업시간 → 2시간 → 한도)를 바꾸지 않는다(제약 1).
- 한도 안내의 「남은 수량」은 `max(daily_limit - already, 0)` 그대로다(`views.py:70`).

## 2-1. 바꿀 파일의 근거 — 그 코드를 쓰는 곳 검색
| 검색한 것 | 나온 곳 (파일:줄) | 읽은 결과 |
|---|---|---|
| `reservation_new` | `reservations/urls.py:8` · `reservations/status.py:3`(주석) | 부르는 주소는 한 곳이다. 다른 뷰 · 함수는 이 함수를 부르지 않는다 |
| `closed_weekday` · `strftime("%w")` · `weekday` | `views.py:51-52` · `models.py:14,18` · `seeding.py:34,43` · `status.py:30`(`weekday()` — 표 날짜 이름, 판단 아님) | 휴무를 판정하는 줄은 `views.py:51` 하나다. 모델 · seed는 정의와 라벨이라 고치지 않는다 |
| `pickup_at` · `Reservation.objects` | `views.py:42,66,78,82` · `status.py:23` · `models.py:36` · `catalog/management/commands/seed.py:25`(삭제) | 한도 합계를 만드는 곳은 `views.py:66` 한 줄이다. `status.py:23`은 표시용 전체 조회다 |
| `daily_status` | `views.py:13,26,38,74,84` | 표 계산은 이 함수가 한다. 판단이 아니라 표시이므로 바꾸지 않는다 |
| `DailyCapacity` · `daily_limit` | `views.py:63-64` · `status.py:21` · `models.py:21-27` · `seeding.py:36,46` | 한도 값은 뷰와 표가 따로 읽는다. 이번에 바꾸는 것은 「이미 예약」 합계뿐이다 |
| `RESERVATION_` | `bakery/settings.py:72-76` · `views.py:47-61,64` | 규칙 숫자는 설정에서 읽는다. 바꾸지 않는다(제약 3) |

수정 파일: `reservations/views.py`(휴무 비교 51 · 한도 합계 66이 모두 여기 있고 이 함수를 쓰는 곳은 주소 한 곳). 나머지(`models.py` · `seeding.py` · `status.py` · `settings.py` · 템플릿 · `catalog/`)는 건드리지 않는다.

## 3. 영향 범위
| 바꿀 코드 | 영향을 받는 기능 | 근거 |
|---|---|---|
| `views.py:reservation_new` 휴무 비교 | 휴무 요일에는 거절하고 휴무가 아닌 요일에는 받는다(C1) | `views.py:51-52` |
| `views.py:reservation_new` 한도 합계 | 하루 한도는 시각이 달라도 그날 합계로 센다(C2) · 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다(RP6) | `views.py:63-70` |
| 같은 판단 사슬 | 우선순위 하나만 보이는 안내(PRIO) · 영업시간(RP2) · 2시간(RP3) · 날짜 범위(RP4) · 수량(RP5) | `views.py:47-61` |
| 저장과 알림 / 표 | 예약 1건 + 알림 1건 저장(OK) · 새 기능: 「예약 현황」 표의 합계 · 「한도 초과」 | `views.py:72-84` · `status.py:15-42` |

지킬 기능 체크리스트(`notes/keep-3.md`)에는 예시 한 줄(F-PICKUP-002)뿐이다. 나머지(OK · RP3 · RP4 · RP5 · RP6 · PRIO)와 「예약 현황」 표는 테스트로 지켜야 한다. 표는 `CONTRACT-3.md`의 「지킬 기능」 표에도 없는 새 기능이라 3단계에서 ★ 줄로 더할지 정한다.

## 4. 문제 2와 닿는 곳
수정 파일은 겹치지 않는다(문제 3은 `reservations/views.py`뿐). `reservation_new`가 `catalog.models`의 `Product` · `Store`를 읽는다(`views.py:10,20,21,31,32`). 모든 화면이 쓰는 `base.html` · 헤더 배너와 `bakery/settings.py`를 문제 2가 바꾸면 예약 화면도 영향을 받는다. 자세한 비교는 충돌 점검 표(대화 보고)를 본다.

## 5. 추측 (직접 확인하지 못한 것)
- `pickup_at__date=`가 현재 시간대(Asia/Seoul)의 날짜로 변환되어 08:00 서울 예약도 같은 날로 묶인다는 점은 Django 동작에 대한 지식이며 코드를 돌려 확인하지 않았다. 수정 단계에서 재현 테스트(C2)와 시각 경계(예: 08:00)로 확인한다.
- 문제 2가 `catalog/models.py`의 `Product` · `Store`나 `bakery/settings.py`를 바꾸면 `reservation_new`가 영향을 받을 수 있다(지금 두 문제의 수정 파일은 겹치지 않는다).
