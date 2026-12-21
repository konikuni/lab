# 문제 1 원인 분석 — 상품 목록이 상품 수에 비례해 느려진다

코드는 고치지 않았다. 근거는 `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「재현」 표 · 직접 읽은 코드다.

## 1. 왜 느린가

### 코드 따라가기 (주소 → 뷰 → 템플릿 → 모델)

| 단계 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `catalog/urls.py:9` | `products/` → `views.product_list` |
| 뷰 | `catalog/views.py:29` | `Product.objects.filter(is_active=True).order_by("category__display_order", "name")` — `select_related` · `prefetch_related` 없음 |
| 뷰 | `catalog/views.py:33-34` | `?category=`가 있으면 `get_object_or_404(Category, …)` 1번 + 필터 |
| 뷰 | `catalog/views.py:37` · `9-13` | `category_nav()` — 종류별 상품 수를 한 번에 세는 쿼리 1번(상품 수와 무관) |
| 템플릿 | `templates/catalog/product_list.html:5` | `products\|length` — 목록 쿼리를 한 번 실행하고 결과를 담아 둔다(아래 반복문이 재사용) |
| 템플릿 | `product_list.html:17-28` | 상품마다 한 줄을 그리는 반복문 — 아래 표의 호출이 줄마다 일어난다 |

반복문 한 줄에서 DB를 건드리는 곳(상품 1개당):

| 템플릿 줄 | 호출 | 모델 코드 | 쿼리 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | 종류를 상품마다 따로 읽음(`models.py:43` FK, 미리 읽어 두지 않음) | 1 |
| `product_list.html:23` | `product.ingredient_names` | `models.py:54` `self.ingredients.order_by("name")` — 재료를 상품마다 읽음 | 1 |
| `product_list.html:24` | `product.stock_total` | `models.py:62` `self.stocks.filter(store__is_open=True).aggregate(…)` | 1 |
| `product_list.html:27` | `product.rating_summary == '리뷰 없음'` | `models.py:68` `self.reviews.filter(is_hidden=False).aggregate(…)` | 1 |
| `product_list.html:27` | `{{ product.rating_summary }}` (같은 줄에서 한 번 더 부름) | 같은 코드, 결과를 저장하지 않아 다시 계산 | 1 |
| 합계 | | | **상품 1개당 5개** |

회원가 칸(`product_list.html:22`)은 `member_price` 필터가 설정값만 읽어 쿼리가 없다(`catalog/templatetags/member.py:14-18`). 로그인 세션 조회는 `context_processors.py:7`이 하지만 상품 수와 무관하다.

### 읽은 대로 계산한 쿼리 수 ↔ 잰 숫자 (`harness/results/1/measure-repro.json`, `CONTRACT-1.md` 재현 표)

고정 쿼리: 목록 1 + `category_nav` 1 = 2, 종류를 고르면 `get_object_or_404` 1이 더해져 3.

| 화면 | 상품 수 | 계산 | 계산값 | 잰 값 |
|---|---|---|---|---|
| `/products/?category=cake` | 20 | 5×20 + 3 | 103 | 103 ✔ |
| `/products/?category=bread` | 120 | 5×120 + 3 | 603 | 603 ✔ |
| `/products/` | 600 | 5×600 + 2 | 3,002 | 3,002 ✔ |

세 화면 모두 계산값 = 잰 값이므로 이것을 원인으로 본다.

**원인:** 상품 목록 뷰가 상품만 읽어 오고, 템플릿이 상품마다 종류 · 재료 · 재고 · 별점을 따로 읽는다(N+1). 쿼리 수가 상품 수에 비례(5배)하고 시간도 같이 는다(45 → 249 → 1,225ms). 별점은 한 줄에서 두 번 불러 쿼리가 하나 더 든다.

## 2. 어떻게 고칠지 — 방법 두 가지

공통: 쪽 나누기(제약 1)와 화면 결과 저장(제약 2)은 쓰지 않는다. 상품 수와 무관한 고정 쿼리 수로 만드는 것이 목표다.

| | 방법 A: 한꺼번에 미리 읽고, 모델 속성은 읽어 온 값으로 계산 | 방법 B: 목록 전용으로 쿼리에서 값을 계산해 템플릿이 그 값을 쓴다 |
|---|---|---|
| 하는 일 | 뷰에서 `select_related("category")` + `prefetch_related`(재료 · 재고(+매장) · 리뷰). `ingredient_names` · `stock_total` · `rating_summary`가 `.all()`로 읽은 값을 파이썬에서 걸러 쓴다 | 뷰에서 재고 합 · 평균 별점을 `annotate`(서브쿼리)로 계산하고 재료는 미리 읽는다. 템플릿이 모델 속성 대신 계산된 값을 쓴다 |
| 바꾸는 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` (2개) |
| 쿼리 수 | 상품 수와 무관한 약 6~7개(목록, 종류 목록, 재료, 재고+매장, 리뷰, 종류 404 확인) | 상품 수와 무관 |
| 화면 값 | 규칙 계산(R3 · R4 · R5)이 모델 속성 한 곳에 남아 그대로다 | R3 · R4 · R5 계산(특히 별점 반올림)을 뷰에 다시 써야 해서 상세 화면과 어긋날 위험이 있다 |
| 위험 | 속성이 상품 상세에서도 쓰여서(`product_detail.html:21`) 상세 화면 값이 그대로인지 확인이 필요 | 규칙이 두 곳에 있다. 재고 · 리뷰를 함께 `annotate`하면 행이 곱해져 합이 틀리므로 서브쿼리를 써야 한다 |

**추천: 방법 A.** 바꾸는 파일 수는 둘 다 2개로 같지만, A는 규칙 계산이 모델 속성 한 곳에 그대로 있어 화면 값이 같게 유지되기 쉽고 템플릿은 그대로다. 대신 같은 속성을 쓰는 상품 상세가 함께 영향을 받으므로 그 화면도 테스트로 지킨다. 속성이 미리 읽은 값이 없을 때(상품 상세)도 같은 값을 내도록 `.all()`을 쓴다.

A에서 지킬 점:
- 재료 이름순은 DB 정렬 대신 파이썬 정렬이 된다. 한글은 둘 다 글자 코드 순이라 같지만, 재료를 `Prefetch(queryset=…order_by("name"))`로 읽으면 순서도 DB에 맡길 수 있다.
- 휴업 매장 재고(R4)와 숨김 리뷰(R5)는 읽어 온 뒤 걸러서 계산해야 한다(필터 쿼리를 다시 쓰면 미리 읽은 값을 못 쓰고 쿼리가 또 난다).
- 미리 읽은 값은 요청 한 번 안에서만 쓰이므로 R7(다음 요청에 바로 보임)과 제약 2(저장 금지)에 어긋나지 않는다.

## 2-1. 바꿀 파일의 근거 — 그 코드를 쓰는 곳 검색

| 검색한 것 | 나온 곳 (파일:줄) | 읽은 결과 |
|---|---|---|
| `ingredient_names` | `models.py:52`(정의) · `product_list.html:23` | 쓰는 곳은 목록 템플릿 한 곳이다. 파이썬에서 부르는 곳은 없다 |
| `stock_total` | `models.py:60`(정의) · `product_list.html:24` | 쓰는 곳은 목록 템플릿 한 곳이다 |
| `rating_summary` | `models.py:66`(정의) · `product_list.html:27`(2회) · `product_detail.html:21` | 목록과 상품 상세, 두 화면이 쓴다 |
| `views.product_list` · `product_list.html` | `catalog/urls.py:9` · `views.py:40` | 이 뷰의 주소는 하나, 이 템플릿을 그리는 뷰도 하나다. 다른 템플릿은 주소 이름(`catalog:product_list`)으로 링크만 건다(`base.html:54` · `home.html:11,13` · `order_complete.html:20` · `product_detail.html:5`) |
| `Product.objects` | `views.py:18,29` · `shop_views.py:62,82`(+ 상세 · 장바구니 담기의 `get_object_or_404(Product…)` `shop_views.py:15,42`) · `reservations/views.py:21,32` | 목록 쿼리를 만드는 곳은 `views.py:29` 하나다. 나머지는 홈 개수 · 상세 · 장바구니 · 예약으로 목록과 별개다 |
| `.ingredients` · `.stocks` · `.reviews` | `models.py:54,62,68` · `shop_views.py:24-26` | 목록용 읽기는 `models.py` 세 줄, `shop_views.py`는 상품 1개만 읽는 상세다 |

이 검색으로 정한 수정 파일:
- `catalog/views.py` — 목록 쿼리를 만드는 유일한 곳이라 미리 읽기를 여기에 둔다.
- `catalog/models.py` — 세 속성이 `.order_by()` · `.filter()`로 읽어 미리 읽은 값을 무시한다. 뷰만 고치면 쿼리가 줄지 않으므로 속성도 읽어 둔 값으로 계산하게 바꿔야 한다.
- `product_list.html`은 방법 A에서 바꾸지 않는다. 방법 B를 고르면 속성을 쓰지 않으므로 `models.py` 대신 `product_list.html`이 수정 파일이 된다.
- `shop_views.py` · `reservations/` · `templatetags/` · `context_processors.py`는 위 검색에서 목록의 N+1과 관련된 줄이 나오지 않아 건드리지 않는다.

## 3. 영향 범위

| 바꿀 코드 | 함께 영향받는 화면 · 기능 | 근거 |
|---|---|---|
| `catalog/views.py:product_list` | 상품 목록의 모든 열, 종류 필터를 눌렀을 때의 목록 (R1 · R2 · R3 · R4 · R5 · R6) | `views.py:29-40` |
| `catalog/models.py:Product.ingredient_names` | 상품 목록의 주요 재료 칸 (R3) | 쓰는 곳은 `product_list.html:23` 하나 |
| `catalog/models.py:Product.stock_total` | 상품 목록의 재고 칸, 품절 표시 (R4) | 쓰는 곳은 `product_list.html:24` 하나 |
| `catalog/models.py:Product.rating_summary` | 상품 목록의 별점 칸 (R5) **그리고 상품 상세의 리뷰 머리에 보이는 별점** | `product_list.html:27`(2회) · `product_detail.html:21` |
| 위 전체 | 재고 · 리뷰를 바꾼 뒤 다음 요청에 바로 보임 (R7) | 미리 읽는 값이 요청 안에서만 산다 |

건드리지 않을 곳: `catalog/shop_views.py`(상세 뷰는 따로 재료 · 재고 · 리뷰를 읽는다, `shop_views.py:24-26`), `reservations/`(`reservations/views.py:21`은 종류만 `select_related`하고 위 속성을 쓰지 않는다), `catalog/templatetags/`, `catalog/context_processors.py`, `templates/`(방법 A 기준), seed · 진단 파일.

`notes/keep-1.md`에는 지금 예시 한 줄뿐이다. 아래 기능이 빠져 있으니 테스트로 지키려면 더해야 한다:
- ★ 상품 상세의 리뷰 머리에 보이는 별점(숨김 리뷰를 뺀 평균 · 리뷰 수) — 방법 A가 같은 속성을 바꾸므로 영향을 받는다. 지킬 기능 후보.
- ★ 재료 3개까지와 「외 N개」(경계 3개 · 4개), 영업 매장만 더한 재고와 품절, 숨김 리뷰를 뺀 별점과 「리뷰 없음」, 4.25 → 4.3 반올림.
- 판매 중지 상품 제외 · 종류 순서와 상품명 순서 · 상품명 링크 · 재고 · 리뷰 변경이 다음 요청에 보임.
- 종류 필터 선택, 없는 종류를 주소에 넣으면 404가 나오는 동작(`views.py:33`).

## 측정 근거로 확인하지 못한 것 (추측)

- 상품 상세 화면의 별점이 지금 바뀌는 방식의 값이 같은지는 코드를 읽어 판단했다. 실행으로 확인한 것은 아니다.
- 방법 A의 약 6~7개 쿼리는 코드로 센 값이다. 고친 뒤 `check.py 1 --label after`로 확인한다.
