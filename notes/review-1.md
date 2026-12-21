# 문제 1 코드 리뷰 — review-diff 결과 (베이스라인 `baseline-1` 기준)

리뷰는 이 대화를 모르는 서브에이전트(`review-diff`, Explore)가 `git diff baseline-1` · `git status`와 `check.py 1`로 직접 확인한 결과다.

**결론:** 필수 수정은 없다. 바뀐 앱 파일은 「수정 파일」 안에만 있고, 회귀 8개와 재현 1개가 모두 통과했다.

## 확인한 것

| 확인 | 결과 | 근거 |
|---|---|---|
| 범위: 앱 파일이 「수정 파일」 안에만 있나 | 지켰음 | `git diff baseline-1 --name-status`에 `catalog/models.py`와 `catalog/views.py`만 나온다. 둘 다 CONTRACT-1의 「수정 파일」이다. |
| 범위: 테스트 · harness · seed · diagnostics · docs | 그대로 | 위 목록에 없다. 추적되지 않는 `.claude/skills/fix-issue/` · `review-diff/`는 앱 코드가 아니다(CLAUDE.md는 `.claude/` 변경을 참여자가 한 것으로 본다). |
| 범위: CONTRACT-1의 「문제 기록」 밖 | 그대로 | 위 diff에 `harness/`가 없다. |
| R1 · R2 · R6 · R7 (`product_list`) | 유지 | `views.py:29`는 필터와 정렬은 그대로 두고 `.with_list_data()`만 더했다. 검사 출력에서 R1, R2, R6, R7 통과. |
| R3 재료 (`ingredient_names`) | 유지 | `order_by("name")`을 `sorted(... .all())`로 바꿨다. 정렬 기준과 3개 + 「외 N개」 형식은 같고 테스트 3개 통과. |
| R4 재고 (`stock_total`) | 유지 | 영업 중인 매장 재고만 미리 읽고(`store__is_open=True`) 합하며, 합이 0이면 「품절」. 테스트 3개 통과. |
| R5 별점 (`rating_summary`) | 유지 | 숨김 리뷰를 뺀 값(`is_hidden=False`)과 `Decimal` + `ROUND_HALF_UP` 반올림이 그대로. 테스트 4개 통과. |
| R8 상품 상세 별점 | 유지 | 상세는 미리 읽은 값이 없으면 `self.reviews.filter(is_hidden=False)`로 읽는 경로를 탄다. 테스트 통과. |
| 완료 조건 1: 상품이 늘어도 시간이 늘지 않는다 | 충족 | G1 통과(`[재현 테스트] 1개 중 1개 통과`). 미리 읽는 항목은 종류, 재료, 재고, 리뷰 4개로 상품 수와 무관하다. |
| 완료 조건 2: 값과 형식이 R1~R7 그대로 | 충족 | `[회귀 테스트] 8개 중 8개 통과` |
| 제약 1 (페이지 나누기 없음) · 제약 2 (결과 저장 없음) | 지켰음 | 페이지 나누기도 캐시도 없고 요청마다 새로 읽는다. R7 테스트 통과. |
| 고친 방식 | 적절함 | 원인(N+1)에 직접 관련된 코드만 바꿨다. 테스트 데이터 값에 맞춘 분기나 상수는 없다. |

리뷰어가 실행한 명령: `harness\check.py 1`(`--label` 없이).

## 지적

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `catalog/models.py`의 `stock_total`, `rating_summary` | 미리 읽지 않은 객체는 폴백으로 `self.stocks.filter(...)` · `self.reviews.filter(...)`를 써서 상품 상세 등 다른 호출은 쿼리가 전과 같다. 의도한 동작이고 상세는 상품 1개라 N+1이 아니다. | 조치 필요 없음 |
| 참고 | `catalog/models.py`의 `ProductQuerySet`과 `objects` | `Product.objects`가 커스텀 매니저로 바뀌었다. 다른 `Product.objects` 사용처(홈 개수 세기, 장바구니, 예약 화면)는 기본 메서드만 써서 동작이 같다. 이 확인은 CONTRACT-1에 적힌 위치를 근거로 한 것이고 각 파일을 직접 열어 보지는 않았다(추측). | 조치 필요 없음 |
| 참고 | (측정) | 리뷰어는 `--label after`를 돌리지 않아 쿼리 수 · 시간 개선을 직접 확인하지 못했다(G1 통과만 근거). | 수정 스킬이 `check.py 1 --label after`로 측정했다: 쿼리 103 · 603 · 3,002개 → 6 · 6 · 5개, `[범위] 통과`(`harness/results/1/measure-after.json`). |
