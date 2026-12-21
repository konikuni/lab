# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

코드는 고치지 않았다. 담당 서브에이전트의 분석 메모를 메인 대화가 옮겨 적었고, 핵심 줄(`shop_views.py:17-19,70,92` · `member.py:16-18` · `header_extra.html:11` · `settings.py:69`)은 직접 열어 확인했다.

## 한 줄 결론
골드 회원가 계산이 네 곳(상세 · 목록 필터 · 장바구니 · 주문)에 따로 있고 장바구니만 반올림이라 상세와 10원 어긋난다. 장바구니 · 주문 · 배너는 설정도 읽지 않아 15%로 바꾸면 4곳을 고쳐야 한다.

## 읽은 자료
`docs/request-2.md` · `docs/rules-2.md`(P1~P4, 제약 1~4) · `notes/problems.md` 「요청 2」 · `harness/CONTRACT-2.md` 「문제 기록」 · `harness/results/2/measure-repro.json` · `notes/keep-2.md`.

## 1. 요청 주소에서 코드 따라가기
| 화면 | 주소 | 뷰 / 필터 | 템플릿 | 근거 |
|---|---|---|---|---|
| 상품 상세 | `/products/<slug>/` | `shop_views.product_detail` | `product_detail.html:9` (`member_price`) | `catalog/urls.py:10`, `shop_views.py:14-28` |
| 상품 목록 | `/products/` | `views.product_list` + 필터 `member_price` | `product_list.html:22` | `catalog/templatetags/member.py:13-18` |
| 장바구니 | `/cart/` | `shop_views.cart_view` | `cart.html:13` (`line.unit_price`) | `catalog/urls.py:12`, `shop_views.py:59-75` |
| 주문 완료 | `/order/` → `/order/<번호>/` | `order_create` → `order_complete` | `order_complete.html:12` | `catalog/urls.py:15-16`, `shop_views.py:78-106` |
| 배너 | 모든 화면 | `context_processors.member`(등급만 넘김) | `base.html:57` → `header_extra.html:11` | `bakery/settings.py:43` |

## 2. 계산 ↔ 잰 값 (호두 깜빠뉴 정가 4,350원, 골드, 설정 10%)
| 화면 | 코드에서 읽은 계산 | 계산값 | 잰 값 | 같나 |
|---|---|---|---|---|
| 상세 | `4350*(100-10)//100 = 3915` → `3915 - 3915%10` | 3,910원 | 3,910원 | O |
| 목록 | 상세와 같은 식(`member.py:16-18`) | 3,910원 | 3,910원 | O |
| 장바구니 | `4350*0.9 = 3915` → `Decimal(3915).quantize(1E1, ROUND_HALF_UP)` (일의 자리 반올림) | 3,920원 (합계 ×2 = 7,840원) | 3,920원 / 7,840원 | O |
| 주문 | `int(4350*0.9)//10*10 = 3910` (×2 = 7,820) | 3,910원 / 7,820원 | 7,820원 | O |
| 배너 | 글자 「골드 회원 10% 할인」 | 10% | 「골드 회원 10% 할인」 | O |

15%로 덮어쓴 값: 목록 · 상세는 3,690원(규칙과 같음). 장바구니는 0.9 고정이라 3,920원, 주문은 3,910원, 배너는 10%로 그대로다 → 반영 2/5.

**원인 판정:** 위 계산으로 사람이 본 두 금액(상세 3,910원, 장바구니 3,920원)이 모두 나온다. 규칙 P2의 「버림」을 장바구니만 「반올림」으로 구현했고(3,915 → 3,920), 장바구니 · 주문 · 배너 세 곳이 설정을 따르지 않는다.

## 3. 고칠 방법 두 가지
| 항목 | 방법 A: 새 `catalog/pricing.py` 한 곳 | 방법 B: `member.py` 계산을 뷰가 가져다 씀 |
|---|---|---|
| 하는 일 | 회원가 계산(설정 읽기 · 버림 · rate 0이면 정가)과 할인율 조회를 한 모듈에 둔다. 상세 · 장바구니 · 주문 · 목록 필터가 부르고, 배너는 context processor가 준 할인율을 쓴다 | 목록 필터 `member.py`의 함수를 뷰에서 import해 쓰고, 배너는 context processor에 할인율을 더한다 |
| 바꾸는 파일 | `pricing.py`(새) · `shop_views.py` · `member.py` · `context_processors.py` · `header_extra.html` = 5개 | `shop_views.py` · `context_processors.py` · `header_extra.html` = 3개 |
| 화면 값 | 장바구니 3,920 → 3,910원으로 바로잡힘, 나머지 그대로 | 같음 |
| 업무 규칙 · 제약 | 설정 참조 1곳, 끝자리 규칙이 화면 코드 밖에 있어 제약 1 · 2 충족 | 끝자리 규칙이 템플릿 필터(화면 코드)에 남아 제약 2와 어긋남 |
| 위험 | 일반 등급(할인 0)에 버림을 걸면 P1 위반이므로 함수가 막아야 함 | 뷰가 템플릿 태그 모듈에 의존하는 어색한 구조 |

추천: A. B는 파일이 2개 적지만 제약 2(화면 코드에 끝자리 규칙 금지)를 지키지 못해 후보에서 뺀다. 검증 도구의 `APP_CODE`(`harness/problems/p2_member_price.py`)도 `catalog/pricing.py`를 앱 코드로 본다.

## 4. 15%로 바꿀 곳 — 지금 4곳
1. 설정 `bakery/settings.py:69` (`MEMBER_DISCOUNT_RATES`) — 운영팀이 바꾸는 곳이라 개발에서는 건드리지 않는다(제약 3).
2. 장바구니 `catalog/shop_views.py:68-70` — 설정을 안 읽고 `0.9`를 직접 쓴다.
3. 주문 `catalog/shop_views.py:91-92` — `0.9`를 직접 쓴다.
4. 헤더 배너 `templates/partials/header_extra.html:11` — 「10%」를 글자로 적었다.

덧붙임: 설정을 따라가는 상세(`shop_views.py:17-19`)와 목록 필터(`member.py:16-18`)에도 「10원 미만 버림」이 따로 한 벌씩 있다. 할인율 때문에 고칠 곳은 아니지만 끝자리 규칙이 4곳에 흩어져 있다. 고친 뒤 목표: 설정 참조 1곳 · 하드코딩 0곳 · 바꿀 곳 1(G2 · G1).

## 5. 쓰는 곳 검색 (왜 이 파일인가)
| 검색어 | 나온 곳 | 결론 |
|---|---|---|
| `MEMBER_DISCOUNT_RATES` | `bakery/settings.py:69`, `catalog/shop_views.py:17`, `catalog/templatetags/member.py:16` | 설정은 건드리지 않음(제약 3). 읽는 두 곳은 `pricing.py`로 모음 |
| `0.9` | `catalog/shop_views.py:70`, `:92` | 하드코딩 → 제거 |
| `10%` | `templates/partials/header_extra.html:11` | 하드코딩 → 변수로 |
| `member_price` | `shop_views.py:19,22`, `member.py:14`, `product_list.html:22`, `product_detail.html:9` | 필터 · 뷰 계산을 `pricing.py` 호출로. 템플릿 2개는 변수/필터 이름 그대로 두므로 안 고침 |
| `member_tier` / `show_member_price` | `context_processors.py:7-13`, `shop_views.py:16,23`, `cart.html:5`, `header_extra.html:6-11` | 등급 문맥. `context_processors.py`에 `member_discount_rate`를 더함 |
| `header_extra` | `templates/base.html:57` | **모든 화면**(`catalog/*` 5개 + `reservations/new,done`)이 `base.html`을 확장 → 배너 수정은 전 화면에서 실행 |
| `context_processors.member` | `bakery/settings.py:43` | 전 화면 공용 |

## 6. 영향 범위
- 수정 파일: `catalog/pricing.py`(새) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`.
- 건드리지 않을 파일: `bakery/settings.py`(제약 3) · `catalog/models.py` · `catalog/views.py` · `catalog/urls.py` · 목록 · 상세 · 장바구니 · 주문 템플릿 · `templates/base.html` · `reservations/` · 테스트 · harness · seed · `bakery/diagnostics.py`.
- 함께 영향받는 화면: 목록 회원가 칸 · 상세 · 장바구니 · 주문 완료 · 모든 화면 헤더의 배너와 등급 선택.
- 지킬 기능 후보: 일반 등급 정가(P1) · 골드 회원가(P2) · 줄 금액과 합계(P3) · 배너 = 실제 할인율(P4) · 장바구니 단가 = 상세(C1) · 설정만 바꾸면 따라감(G1) · 설정 한 곳(G2). 문제 1의 목록 화면 값(회원가 칸)은 그대로여야 한다.
- `notes/keep-2.md`에는 지금 예시 한 줄(F-PRICING-001)뿐이다. 나머지 기능 줄은 3단계에서 더해야 한다.

## 7. 문제 3과 닿는 곳
파일은 겹치지 않는다. 다만 `header_extra.html`(`base.html`에서 모든 화면에 포함)과 전역 `context_processors.member`는 픽업 예약 화면에서도 실행된다. 수정 순서는 순차로 한다. 자세한 비교는 충돌 점검 표(대화 보고)를 본다.

## 8. 추측 (직접 확인하지 못함)
- `product_list.html` 맨 위의 `{% load member %}`는 열어 보지 않았다(22줄에서 필터를 쓰는 것만 확인).
- `context_processors.member`에서 `pricing`을 import해 할인율을 조회할 때 예약 화면 요청에서도 오류 없이 도는지는 실행해 보지 않았다.
- 장바구니의 `product.price * 0.9`가 부동소수로 정확히 3915.0인지 3914.99…인지는 계산하지 않았다. 3,920원이 나온 잰 값으로 3915 이상임만 확인했다.
