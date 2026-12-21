"""문제 2 회원가 — 문제 재현(고치기 전에는 실패가 정상, 고친 뒤 통과).

맞다고 보는 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면의 장바구니 단가를 정답으로 옮겨 적지 않는다.
테스트 이름의 첫 토막(test_c1_…)이 harness/CONTRACT-2.md 「재현 테스트」 표의 번호다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class CartMatchesDetailTest(TestCase):
    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail_price(self):
        product = make_product("호두 깜빠뉴", make_category(), price=4350, slug="walnut-campagne")  # Given: 정가 4,350원 상품
        seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When: 골드로 2개를 담아 주문한다
        self.assertEqual(seen["cart_unit"], seen["detail"], "장바구니 단가가 상세 회원가와 다르다")  # Then: 단가가 같다
        self.assertEqual(seen["cart_total"], seen["order_total"], "장바구니 합계가 주문 금액과 다르다")  # Then: 합계 = 주문 금액
        self.assertEqual(seen["cart_unit"], "3,910원")  # Then: 규칙값 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 3,910원


class FollowSettingTest(TestCase):
    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_five_screens_follow_the_setting(self):
        product = make_product("호두 깜빠뉴", make_category(), price=4350, slug="walnut-campagne")  # Given: 정가 4,350원 상품
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given: 이 테스트 안에서만 할인율 15%
            seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When: 골드로 담아 주문한다
        report = follow_report(seen)  # Then: 규칙값(4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 배너 15%)을 따르는 화면
        self.assertTrue(all(ok for ok, _ in report.values()), describe_follow(report))


class SettingInOnePlaceTest(TestCase):
    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_is_read_in_one_place_without_literals(self):
        found = source_report()  # Given · When: 앱 코드에서 설정 참조 · 할인 숫자 · 문구를 찾는다
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {found['setting_reads']}")  # Then: 설정 참조 1곳
        self.assertEqual(found["literals"], [], "화면 코드에 할인 숫자 · 문구가 있다")  # Then: 하드코딩 0곳
