# 기능 · 코드 · 테스트 매핑

파일을 고쳤을 때 그 영향 범위의 테스트만 먼저 골라 돌리려고 기능 · 코드 · 테스트를 잇는 표다.
ID 규칙은 CLAUDE.md 「이름 규칙」의 「ID 규칙」, 선별 · 유지 규칙은 「공통 규칙」이다.
두 담당이 함께 쓰는 파일이라 담당 서브에이전트는 직접 쓰지 않는다. 담당의 보고를 받아 메인 대화가 한 번에 적는다.

## 읽는 법

- 한 행 = 기능 하나. 열은 다섯이다: 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호.
- 코드 칸의 「공용」 = 모든 화면이 실행하거나 여러 화면이 함께 쓰는 코드다. 이 파일이 바뀌면 이 기능의 테스트만이 아니라 전부 돌린다.
- 테스트 칸이 빈 행 = 아직 테스트를 만들기 전인 기능. ID 검사(`catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`)가 건너뛴다.
- 검증 기준 번호 칸은 「문제 N · 번호」다(번호는 그 문제의 `harness/CONTRACT-N.md` 표에 있다).
- 바뀐 파일로 기능 찾기: 이 표의 코드 칸에서 그 파일 경로를 검색한다. 없거나 「공용」이면 전부 돌린다.

## 테스트 파일 라벨 (`manage.py test <라벨>`)

| 문제 | 종류 | 라벨 |
|---|---|---|
| 1 | 지킬 기능(FUNC) | `catalog.tests.test_1_features` |
| 1 | 재현(REG) | `catalog.tests.test_1_problem` |
| 2 | 지킬 기능(FUNC) | `catalog.tests.test_2_features` |
| 2 | 재현(REG) | `catalog.tests.test_2_problem` |
| 3 | 지킬 기능(FUNC) | `reservations.tests.test_3_features` |
| 3 | 재현(REG) | `reservations.tests.test_3_problem` |

테스트 하나만 돌릴 때는 라벨 뒤에 `.클래스.테스트이름`을 붙인다. 문제 2 · 3의 라벨은 그 테스트를 만들 때 이 표에 더한다.

## 문제 1 — 상품 목록 (CATALOG)

문제 1의 테스트는 `baseline-1` 이전에 만들어 주석에 ID가 없다(고치지 않는다). 그래서 이 행들은 테스트 이름만 매핑에 적는다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_are_listed | 문제 1 · R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name_order | 문제 1 · R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names` (공용)<br>`templates/catalog/product_list.html:23` | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_shown_in_full<br>T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_cut_to_three_plus_remainder<br>T-CATALOG-003-FUNC-003 → test_r3_ingredients_sorted_by_name_not_insertion_order | 문제 1 · R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total` (공용)<br>`catalog/models.py:ProductQuerySet.with_list_data` (공용)<br>`templates/catalog/product_list.html:24` | T-CATALOG-004-FUNC-001 → test_r4_only_open_store_stock_is_summed<br>T-CATALOG-004-FUNC-002 → test_r4_sold_out_when_only_closed_store_has_stock<br>T-CATALOG-004-FUNC-003 → test_r4_one_in_stock_is_not_sold_out | 문제 1 · R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary` (공용)<br>`catalog/models.py:ProductQuerySet.with_list_data` (공용)<br>`templates/catalog/product_list.html:27` | T-CATALOG-005-FUNC-001 → test_r5_hidden_review_excluded_and_average_rounded_half_up<br>T-CATALOG-005-FUNC-002 → test_r5_below_half_rounds_down<br>T-CATALOG-005-FUNC-003 → test_r5_no_review_shows_no_review_text<br>T-CATALOG-005-FUNC-004 → test_r5_single_review | 문제 1 · R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html:19`<br>`catalog/shop_views.py:product_detail` | T-CATALOG-006-FUNC-001 → test_r6_product_name_links_to_its_own_detail_page | 문제 1 · R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list`<br>`catalog/models.py:ProductQuerySet.with_list_data` (공용) | T-CATALOG-007-FUNC-001 → test_r7_stock_and_review_changes_show_on_next_request | 문제 1 · R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | `catalog/models.py:Product.rating_summary` (공용)<br>`catalog/shop_views.py:product_detail`<br>`templates/catalog/product_detail.html:21` | T-CATALOG-008-FUNC-001 → test_r8_detail_rating_matches_list | 문제 1 · R8 |
| F-CATALOG-009 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list`<br>`catalog/models.py:ProductQuerySet.with_list_data` (공용) | T-CATALOG-009-REG-001 → test_g1_query_count_does_not_grow_with_product_count | 문제 1 · G1 |

## 문제 2 — 회원가 (PRICING)

원인 분석(2단계)에서 기능 · 코드 칸을 채웠다. 테스트 칸은 3단계(기능 중심 테스트)에서 채운다(그때까지 빈 행이라 ID 검사가 건너뛴다). 문제 2 수정으로 `catalog/pricing.py`(회원가 계산 · 할인율 조회 한 곳)가 생겼고 상세 · 장바구니 · 주문 · 목록 필터 · 배너가 모두 이것을 쓴다. 줄 번호가 붙은 칸(`product_list.html:22` · `header_extra.html:11` 등)은 수정 뒤에도 그 줄이 맞는다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/templatetags/member.py:member_price`<br>`catalog/pricing.py:member_price`·`discount_rate` (공용) | T-PRICING-001-FUNC-001 → test_p1_plain_tier_sees_list_price_everywhere | 문제 2 · P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/pricing.py:member_price`·`discount_rate` (공용)<br>`catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/templatetags/member.py:member_price` (공용)<br>`templates/catalog/product_list.html:22`<br>`templates/catalog/product_detail.html:9` | T-PRICING-002-FUNC-001 → test_p2_gold_price_cuts_below_10_won | 문제 2 · P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`templates/catalog/cart.html:13`<br>`templates/catalog/order_complete.html:12` | T-PRICING-003-FUNC-001 → test_p3_line_is_unit_times_quantity_and_total_is_sum | 문제 2 · P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `catalog/context_processors.py:member` (공용)<br>`templates/partials/header_extra.html:11` (공용)<br>`catalog/pricing.py:member_price`·`discount_rate` (공용) | T-PRICING-004-FUNC-001 → test_p4_banner_shows_the_applied_rate | 문제 2 · P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:order_create`<br>`catalog/pricing.py:member_price`·`discount_rate` (공용) | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_price | 문제 2 · C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/pricing.py:member_price`·`discount_rate` (공용)<br>`catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/templatetags/member.py:member_price` (공용)<br>`catalog/context_processors.py:member` (공용)<br>`templates/partials/header_extra.html:11` (공용) | T-PRICING-006-REG-001 → test_g1_all_five_screens_follow_the_setting | 문제 2 · G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/pricing.py:member_price`·`discount_rate` (공용)<br>`catalog/shop_views.py`<br>`catalog/templatetags/member.py` (공용)<br>`catalog/context_processors.py` (공용)<br>`templates/partials/header_extra.html` (공용) | T-PRICING-007-REG-001 → test_g2_rate_is_read_in_one_place_without_literals | 문제 2 · G2 |

## 문제 3 — 픽업 예약 (PICKUP)

원인 분석(2단계)에서 기능 · 코드 칸을 채웠다. 테스트 칸은 3단계에서 채운다. 「예약 현황」 표(`reservations/status.py:daily_status`)는 CONTRACT-3 「지킬 기능」 표에 없는 새 기능이라, 3단계에서 넣기로 하면 F-PICKUP-010으로 더한다. `reservations/views.py`는 픽업 화면만 쓰는 코드라 「공용」을 붙이지 않았다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:Reservation`<br>`reservations/models.py:Notification` | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saves_one_reservation_and_one_notification | 문제 3 · OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new`<br>`bakery/settings.py:RESERVATION_LAST_PICKUP_MINUTES` (공용) | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30_minutes_before_closing | 문제 3 · RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new`<br>`bakery/settings.py:RESERVATION_LEAD_HOURS` (공용) | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_after_now | 문제 3 · RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new`<br>`bakery/settings.py:RESERVATION_MAX_DAYS` (공용) | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days_from_today | 문제 3 · RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new`<br>`bakery/settings.py:RESERVATION_MAX_QUANTITY` (공용) | T-PICKUP-005-FUNC-001 → test_rp5_quantity_from_one_to_ten | 문제 3 · RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:DailyCapacity`<br>`bakery/settings.py:RESERVATION_DEFAULT_DAILY_LIMIT` (공용) | T-PICKUP-006-FUNC-001 → test_rp6_same_time_bookings_over_daily_limit_are_refused_with_remaining | 문제 3 · RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → test_prio_only_the_highest_priority_message_is_shown | 문제 3 · PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:PickupSetting.closed_weekday` | T-PICKUP-008-REG-001 → test_c1_closed_weekday_is_refused_and_other_weekdays_are_accepted | 문제 3 · C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:Reservation.pickup_at` | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_all_bookings_of_the_day | 문제 3 · C2 |
