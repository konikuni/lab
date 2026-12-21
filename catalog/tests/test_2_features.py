"""문제 2 회원가 — 지킬 기능(회귀 테스트: 고치기 전후 모두 통과).

맞다고 보는 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 화면 값을 베끼지 않는다.
테스트 이름의 첫 토막(test_p2_…)이 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다.
작성 꼴은 CLAUDE.md 「테스트 표준」(Given → When → Then · 정답 데이터셋 한 줄 = subTest 한 행)이다.

장바구니 단가 3,920원(반올림)은 알려진 버그라 이 파일은 장바구니 단가를 정답으로 두지 않는다(재현 테스트 C1이 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


def _won(text):
    return int(text.replace(",", "").replace("원", ""))


def _buy(client, tier, items):
    """등급을 고르고 (slug, 수량)들을 장바구니에 담아 주문한다 → (장바구니 화면, 주문 완료 화면). 제공 도구는 상품 하나만 따라 해서 여러 줄은 여기서 한다."""
    set_tier(client, tier)
    client.post("/cart/clear/")
    for slug, quantity in items:
        client.post(f"/cart/add/{slug}/", {"quantity": quantity})
    cart = client.get("/cart/").content.decode("utf-8")
    order_page = client.post("/order/", follow=True).content.decode("utf-8")
    return cart, order_page


class PlainTierTest(TestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_plain_tier_sees_list_price_everywhere(self):
        rows = [  # 정답 데이터셋 한 줄 = subTest 한 행: (정가, 등급, 수량, {화면: 정답})
            (4350, "basic", 1, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원"}),
            (4350, "gold", 1, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            (2995, "basic", 3, {"list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "cart_line": "8,985원",
                                "order_unit": "2,995원", "order_total": "8,985원", "banner": ""}),
        ]
        for price, tier, quantity, expected in rows:
            with self.subTest(price=price, tier=tier, quantity=quantity):
                product = make_product("호두 깜빠뉴", make_category(), price=price)  # Given: 정가가 price인 상품
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)  # When: 등급을 골라 목록 · 상세 · 장바구니 · 주문을 연다
                for screen, text in expected.items():  # Then: 화면마다 보이는 글자
                    self.assertEqual(seen[screen], text, f"정가 {price:,}원 · {tier} · {screen} 화면")


class GoldPriceTest(TestCase):
    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_cuts_below_10_won(self):
        for price, expected in [(4350, "3,910원"), (5000, "4,500원")]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(price=price):
                product = make_product("호두 깜빠뉴", make_category(), price=price)  # Given: 정가가 price인 상품
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드로 목록 · 상세 · 장바구니 · 주문을 연다
                for screen in ("list", "detail", "order_unit"):  # Then: 목록 · 상세 · 주문의 회원가 글자(장바구니 단가는 재현 C1)
                    self.assertEqual(seen[screen], expected, f"정가 {price:,}원 · {screen} 화면")


class LineAndTotalTest(TestCase):
    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_is_unit_times_quantity_and_total_is_sum(self):
        rows = [  # 정답 데이터셋 한 줄 = subTest 한 행: ([(정가, 수량), ...], 줄 금액들, 주문 금액)
            ([(4350, 2)], ["7,820원"], "7,820원"),
            ([(4350, 2), (5000, 1)], ["7,820원", "4,500원"], "12,320원"),
        ]
        for items, lines, total in rows:
            with self.subTest(items=items):
                products = [(make_product(f"상품{price}", make_category(), price=price), quantity) for price, quantity in items]  # Given
                cart, order_page = _buy(self.client, "gold", [(p.slug, q) for p, q in products])  # When: 골드로 담아 주문한다
                order_lines = {r["slug"]: r for r in _rows(order_page, "data-line")}
                for (product, _), line in zip(products, lines):  # Then: 주문 완료의 줄 금액과 주문 금액
                    self.assertEqual(order_lines[product.slug]["line_total"], line)
                self.assertEqual(_text(order_page, "order-total"), total)
                cart_lines = _rows(cart, "data-line")  # Then: 장바구니도 보이는 단가 × 수량 = 줄 금액, 합계 = 줄 금액의 합
                for row, (_, quantity) in zip(cart_lines, items):
                    self.assertEqual(_won(row["line_total"]), _won(row["unit_price"]) * quantity)
                self.assertEqual(_won(_text(cart, "cart-total")), sum(_won(r["line_total"]) for r in cart_lines))


class BannerTest(TestCase):
    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_the_applied_rate(self):
        for rate, banner in [(10, "골드 회원 10% 할인")]:  # 정답 데이터셋 한 줄 = subTest 한 행(설정의 할인율은 10%)
            with self.subTest(rate=rate):
                product = make_product("호두 깜빠뉴", make_category(), price=4350)  # Given: 상품 하나, 골드 등급
                set_tier(self.client, "gold")  # When: 골드로 여러 화면을 연다
                for url in ("/products/", f"/products/{product.slug}/", "/cart/", "/reservations/new/"):
                    html = self.client.get(url).content.decode("utf-8")
                    self.assertEqual(_text(html, "member-banner"), banner, f"{url} 화면의 배너")  # Then: 모든 화면 머리글의 배너 글자
                set_tier(self.client, "basic")
                self.assertEqual(_text(self.client.get("/products/").content.decode("utf-8"), "member-banner"), "")  # Then: 일반 등급은 배너가 없다
