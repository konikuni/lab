# 문제 2 코드 리뷰 (review-diff · 기준 baseline-2)

결론: **필수 수정 없음.** 변경은 승인한 수정 파일 안에만 있고, 요청서의 완료 조건 두 가지를 모두 채웠다. 리뷰는 파일을 고치지 않았고, 이 파일은 수정 스킬이 저장했다.

## 확인한 것

| 확인 | 결과 | 근거 |
|---|---|---|
| 범위: 바뀐 앱 파일이 「수정 파일」 안에만 있는가 | 충족 | 수정은 `catalog/context_processors.py` · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`, 새 파일은 `catalog/pricing.py` 하나. CONTRACT-2 「원인 분석 추천안」의 수정 파일 5개와 같다. |
| 범위: 테스트 · `harness/` · 제공 도구 · seed · `bakery/diagnostics.py` · `docs/` · `bakery/settings.py`가 그대로인가 | 그대로 | `git status` · `git diff baseline-2 --name-status`에 나오지 않는다. 설정값은 `bakery/settings.py:69`의 `{"basic": 0, "gold": 10}` 그대로(제약 3). |
| 범위: 앞 문제의 커밋 중 baseline-2에 없는 것이 섞였는가 | 섞이지 않음 | diff는 위 5개 파일뿐. |
| 기능 보존: 일반 등급 정가 (P1) | 통과 | `pricing.member_price`는 `rate`가 0이면 `price`를 그대로 돌려준다(`pricing.py:20-22`). |
| 기능 보존: 골드 회원가 (P2) | 통과 | `price * (100 - rate) // 100` 뒤 10원 미만 버림(`pricing.py:23-24`). 4,350원 → 3,910원. |
| 기능 보존: 줄 금액 · 합계 (P3) | 통과 | `line_total = unit_price * quantity`는 그대로, 단가만 `pricing.member_price`로 바뀜. |
| 기능 보존: 헤더 배너 (P4) | 통과 | `header_extra.html`이 `{{ member_discount_rate }}%`를 쓰고 `context_processors.py`가 `pricing.discount_rate(tier)`를 넘긴다. |
| 기능 보존: 목록의 회원가 칸 | 통과(간접) | `member.py`가 `pricing.member_price`를 부른다. P1 · P2 · G1이 이 칸의 글자를 읽는다. |
| 완료 조건 1: 골드 금액이 모든 화면에서 P1~P4대로 같다 | 충족 | 상세 · 장바구니 · 주문 · 목록이 모두 `pricing.member_price`를 쓴다. 장바구니의 `ROUND_HALF_UP`이 없어졌다. C1 통과. |
| 완료 조건 2: 설정 한 곳만 바꾸면 다섯 화면이 따라간다 | 충족 | 설정은 `pricing.discount_rate`만 읽는다(`pricing.py:12`). G1 · G2 통과. |
| 고친 방식 | 충족 | 테스트 값에 맞춘 분기나 상수가 없다. |
| 영향 범위 표의 기능마다 테스트가 있고 통과하는가 | 통과 | `[영향 범위] 바꿀 코드 6곳 → 영향을 받는 기능 7개 · 그중 테스트가 없는 기능 0개` |

## 지적

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 | `catalog/pricing.py:11-12` | 등급이 설정 사전에 없으면 이전에는 KeyError였는데 지금은 `.get(tier, 0)`이라 정가로 처리된다. 알 수 없는 등급이 세션에 들어와도 오류 없이 정가가 보인다. 업무 규칙(P1)에는 어긋나지 않고 화면에서 고르는 등급은 basic · gold뿐이다. | 조치 불필요. |
| 참고 | `catalog/shop_views.py` (`TIERS` 상수) | 이 diff와 무관하게 남아 있는 코드(추측: 등급 검증용). | 조치 불필요. |

## 직접 확인하지 못한 것(추측, 리뷰 담당)
- 리뷰는 `manage.py test` 전체 · `check.py all` · `--label after`를 돌리지 않았다. 아래는 수정 스킬이 돌린 결과다.
  - `check.py 2 --label after`: 회귀 4/4 · 재현 3/3 · 그 밖 12/12 · `[범위] 통과 — baseline-2 뒤 수정 파일 5개 중 5개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`
  - `check.py all`: 문제 1 회귀 8/8 · 재현 1/1, 문제 2 회귀 4/4 · 재현 3/3 · 그 밖 12/12, 문제 3 회귀 7/7 · 재현 0/2(아직 고치기 전) · 그 밖 3/3
  - `mutate.py 2`(고친 뒤): `extra-literal` · `second-setting-read` 2개 중 2개 잡았다.
