# 문제 3 코드 리뷰 (review-diff · 기준 fixed-2)

결론: **필수 수정 없음.** `git diff fixed-2`에서 바뀐 파일은 `reservations/views.py` 하나이고 6줄(+3/−3)만 바뀌었다. 리뷰는 파일을 고치지 않았고, 이 파일은 수정 스킬이 저장했다. 기준을 `baseline-3`이 아니라 `fixed-2`로 잡은 것은 문제 2 수정이 `baseline-3` 뒤에 들어갔기 때문이다.

## 확인한 것

| 확인 | 결과 | 근거 |
|---|---|---|
| 범위: 수정 파일 안에만 변경 | 통과 | `git status` · `git diff fixed-2 --name-status` 모두 `reservations/views.py` 하나. 「수정 파일」은 `reservations/views.py`(`harness/CONTRACT-3.md`). |
| 범위: 테스트 · 하네스 · seed · `bakery/diagnostics.py` · `docs/` · 템플릿 · `catalog/`가 그대로인가 | 통과 | diff에 이 경로의 변경이 없다. |
| 범위: 「문제 기록」 절 밖의 검증 기준이 그대로인가 | 통과 | `harness/`와 `docs/`에 변경이 없다. |
| 기능 보존: OK · RP2 · RP3 · RP4 · RP5 · RP6 · PRIO | 통과 | `[회귀 테스트] 7개 중 7개 통과`, 7개 기능 모두 ★로 통과. |
| 기능 보존: 「예약 현황」 표 | 테스트 없음 | 표 계산은 `status.py`에 있고 바뀌지 않았다. CONTRACT도 「테스트 없음(미정)」으로 적어 두었다. |
| 기능 보존: 영향 범위 줄 · 그 밖의 테스트 | 통과 | `[영향 범위] … 테스트가 없는 기능 0개`, `test_3_ids.py` 3개 중 3개 통과. |
| 완료 조건 1: 휴무(RP1)와 하루 한도(RP6)가 규칙과 같다 | 통과 | `[재현 테스트] 2개 중 2개 통과`. C1은 월요일 거절 · 일요일 접수, C2는 시각이 달라도 그날 합계로 센다. |
| 완료 조건 2: RP2~RP5 · 문구 · 우선순위 · 저장 · 알림이 그대로다 | 통과 | diff는 휴무 비교 한 줄과 한도 합계 필터 한 줄뿐. 판단 순서(`views.py:48-51`)와 문구는 그대로, 저장 · 알림 코드는 diff에 없다. |
| 고친 방식 | 통과 | 휴무: `pickup_date.weekday() == setting.closed_weekday`(월요일=0, 모델 정의와 같은 체계). 한도: `pickup_at__date=pickup_date`. 테스트 값에 맞춘 분기나 상수가 없다. |
| 제약 1~3 | 통과 | 순서 · 저장 · 문구 · 숫자를 바꾼 줄이 없다. |

**`pickup_at__date`가 서울 날짜로 묶이는지**
- `bakery/settings.py:59,61`의 `TIME_ZONE = "Asia/Seoul"` · `USE_TZ = True`, DB는 sqlite3(`:53`)다. 이 설정에서 `__date`는 현재 시간대(서울) 기준으로 날짜를 뽑는다.
- `reservations/status.py:25`가 `timezone.localtime(...).date()`로 같은 서울 날짜 기준을 쓰므로 표시와 판단의 기준이 일치한다.
- 서울 기준 변환 자체는 Django 동작에 대한 지식으로 **추측**이며 실행해서 확인하지 않았다. 12-02 11:00과 12:00이 같은 날이고 12-03 예약은 세지 않는 경우까지 C2가 확인해 통과했다.
- 서울 08:00은 UTC로는 전날이다. 이 경계(08:00 또는 그 직후 예약)만 따로 검사하는 테스트는 없다.

## 지적

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 | `reservations/views.py:51,68` | 새로 단 한글 주석 두 개가 코드 줄 끝에 붙어 있다. 동작에는 영향이 없다. | 필요하면 그대로 둔다. |
| 참고 | `harness/CONTRACT-3.md` 영향 범위 표 | 「예약 현황」 표는 지킬 기능 테스트가 없다(미정). 저장되는 예약이 달라지면 표의 합계와 「한도 초과」 표시도 달라질 수 있다. | 사람이 지킬 기능에 넣을지 정한다. |
| 참고 | 작업 트리 | `git diff baseline-3`에는 문제 2의 파일도 나온다. 문제 3의 변경이 아니다. | 조치 필요 없음 |

## 수정 스킬이 돌린 검사(리뷰 담당은 `check.py 3` 한 번만 돌렸다)
- `check.py 3 --label after --base fixed-2`: 회귀 7/7 · 재현 2/2 · 그 밖 3/3 · `[범위] 통과 — fixed-2 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`
- `check.py all`: 문제 1 회귀 8/8 · 재현 1/1, 문제 2 회귀 4/4 · 재현 3/3 · 그 밖 12/12, 문제 3 회귀 7/7 · 재현 2/2 · 그 밖 3/3
- `mutate.py 3`(고친 뒤): 6개 중 6개 잡았다.

---

# 두 번째 리뷰 (code-review 절차 · 범위 fixed-2 ~ HEAD `a97fce7`)

위 리뷰(review-diff)를 읽지 않은 별도 담당이 처음부터 본 결과다. 명세는 `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md`, 규칙은 CLAUDE.md이고 「문제 기록」 절 변경은 위반으로 보지 않았다. 담당은 파일을 쓰지 않아 메인 대화가 옮겨 적었다.

**결론: 필수 수정 없음.** 바뀐 파일은 `reservations/views.py`(+3/−3줄)와 `notes/review-3.md`(참여자 영역)뿐이고 커밋은 `a97fce7 문제 3 수정` 하나다.

## 확인한 것

| 확인 | 결과 | 근거 |
|---|---|---|
| ① 바뀐 앱 파일이 「수정 파일」 안에만 있다 | 통과 | CONTRACT-3.md:39 「수정 파일: reservations/views.py」. `git diff --stat fixed-2 HEAD`에는 `views.py`와 `notes/review-3.md`만 나온다. |
| ② 테스트 · harness · 제공 도구 · seed · diagnostics · docs · 템플릿 · `catalog/` · `status.py` · `models.py` · `settings.py` 그대로 | 통과 | 위 diff 통계에 없다. |
| ③ RP1 (휴무 요일, 0=월요일) | 통과 | `views.py:51`이 `pickup_date.weekday() == setting.closed_weekday`. 전에는 `%w`(일=0)라 월요일=0 체계와 어긋났다. `WEEKDAYS`도 월화수목금토일이라 문구의 요일이 맞다. E2 · E3과 일치. |
| ③ RP6 (그날 하루 합계) | 통과 | `views.py:66`이 `pickup_at__date=pickup_date`로 센다(`store` · `product`로만 거르고 시각은 보지 않음). 한도를 딱 채우는 10+2=12는 `>` 비교라 받는다(E9). 초과 시 남은 수량 안내는 E8과 같다. |
| ③ 제약 1 (우선순위) | 통과 | 수량 → 날짜 범위 → 휴무 → 영업시간 → 2시간 → 한도의 `elif` 순서 그대로. |
| ③ 제약 2 (저장 · 알림) | 통과 | 거절 시 `views.py:76-79`에서 저장 없이 반환. 성공 시 예약 1건 + 알림 1건 부분은 diff에 없다. |
| ③ 제약 3 (문구 · 숫자) | 통과 | 문구와 `settings.RESERVATION_*` 참조 그대로. |
| ④ 요청서 완료 조건 | 통과 | 월요일 거절 · 일요일 접수 · 한도 초과 거절, 나머지 그대로. |
| ⑤ 원인에 직접 관련된 일반 코드 | 통과 | 분기 · 상수 없이 조건 두 줄만 바꿨다. |
| ⑥ CLAUDE.md 규칙 | 통과 | 수정 범위를 지켰고 커밋은 참여자가 했다. |
| ⑦ `pickup_at__date`의 날짜 기준 | 통과 | `settings.py:59,61`의 `TIME_ZONE="Asia/Seoul"` · `USE_TZ=True`에서 `__date`는 현재 시간대(서울)로 날짜를 자른다. 서울 08:00(UTC 전날 23:00)과 자정 직전도 서울 날짜로 묶인다. `status.py:24`의 `timezone.localtime(...).date()`와 기준이 같고 한국에는 DST가 없다. |
| ⑦ `already`가 None일 때 | 통과 | `aggregate(...)["total"] or 0`으로 처리한다. |
| ⑦ 「예약 현황」 표에 주는 영향 | 통과 | `status.py`는 그대로이고 같은 서울 날짜로 묶는다. 한도 초과 예약이 저장되지 않아 합계와 「한도 초과」 표시가 규칙대로 줄어드는 것이 의도한 영향이며 CONTRACT-3.md:41과 일치한다. |
| 직접 실행 `check.py 3` | 통과 | `[회귀 테스트] 7개 중 7개 통과` · `[재현 테스트] 2개 중 2개 통과` · `test_3_ids.py — 3개 중 3개 통과` · `[영향 범위] … 테스트가 없는 기능 0개` |

## 지적

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 | `reservations/views.py:48-50` | 날짜 범위(RP4)는 `now.date()`(서울)로, 2시간 규칙(RP3)은 aware `pickup_at`과 `now`로 비교한다. 이번 diff 밖의 기존 코드이고 요청 범위가 아니다. | 조치 불필요. |
| 참고 | `reservations/views.py:51,67` | 새로 단 한글 인라인 주석 두 줄. CLAUDE.md 규칙 위반은 아니다. | 조치 불필요. |

## 추측(담당)
- 서울 자정 직전과 08:00 경계에서 DB가 실제로 어떻게 묶는지는 코드와 Django `__date` 동작으로만 판단했고 실행해 보지 않았다.
- 이 리뷰에서는 `check.py all`을 돌리지 않았다.
