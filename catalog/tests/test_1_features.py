"""문제 1 상품 목록 — 지킬 기능(회귀 테스트: 고치기 전후 모두 통과).

맞다고 보는 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 화면 값을 베끼지 않는다.
테스트 이름의 첫 토막(test_r4_…)이 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ListTestCase(TestCase):
    def list_rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 화면이 열리지 않는다")
        return read_rows(response.content)

    def cell(self, product_name, column):
        return by_name(self.list_rows())[product_name][column]

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        found = DETAIL_RATING.search(html)
        return " ".join(found.group(1).split()) if found else None


class ActiveOnlyTest(ListTestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_are_listed(self):
        cake = make_category("케이크", "cake", display_order=1)
        for name in ["가 케이크", "나 케이크", "다 케이크", "라 케이크", "마 케이크"]:
            make_product(name, cake)
        make_product("바 케이크(판매 중지)", cake, is_active=False)

        shown = names(self.list_rows())
        self.assertEqual(len(shown), 5, f"판매 중 5개 + 판매 중지 1개 → 목록 {len(shown)}줄(정답 5줄)")
        self.assertNotIn("바 케이크(판매 중지)", shown, "판매 중지 상품이 목록에 보인다")


class OrderingTest(ListTestCase):
    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name_order(self):
        bread = make_category("식빵", "bread", display_order=2)  # 식빵을 먼저 등록, 표시 순서는 뒤
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)

        self.assertEqual(
            names(self.list_rows()),
            ["녹차 롤", "호두 롤", "우유 식빵"],
            "종류 순서(케이크 1, 식빵 2) 뒤 같은 종류 안은 가나다순이어야 한다",
        )


class IngredientsTest(ListTestCase):
    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_shown_in_full(self):
        cake = make_category("케이크", "cake")
        make_product("재료 3개 케이크", cake, ingredients=["호두", "버터", "밀가루"])  # 이름순과 다르게 넣음

        self.assertEqual(
            self.cell("재료 3개 케이크", "ingredients"),
            "밀가루, 버터, 호두",
            "재료 3개 → 3개 모두 가나다순으로, 「외 N개」는 붙지 않는다",
        )

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_cut_to_three_plus_remainder(self):
        cake = make_category("케이크", "cake")
        make_product("재료 4개 케이크", cake, ingredients=["호두", "버터", "밀가루", "설탕"])

        self.assertEqual(
            self.cell("재료 4개 케이크", "ingredients"),
            "밀가루, 버터, 설탕 외 1개",
            "재료 4개 → 가나다순 3개 + 「외 1개」",
        )

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_by_name_not_insertion_order(self):
        cake = make_category("케이크", "cake")
        make_product("재료 5개 케이크", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])

        self.assertEqual(
            self.cell("재료 5개 케이크", "ingredients"),
            "달걀, 밀가루, 버터 외 2개",
            "넣은 순서(호두, 버터, 밀가루 …)가 아니라 가나다순 3개 + 「외 2개」",
        )


class StockTest(ListTestCase):
    def stores(self):
        return make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_only_open_store_stock_is_summed(self):
        main, gangnam, suwon = self.stores()
        cake = make_category("케이크", "cake")
        # 리뷰를 여럿 둔다: 재고와 리뷰를 한꺼번에 묶어 더하면 합이 부풀려지는 실수를 잡는다
        make_product("재고 합 케이크", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, 3])

        self.assertEqual(
            self.cell("재고 합 케이크", "stock"),
            "7개",
            "영업 매장 3개 + 4개, 휴업 매장 10개 → 정답 「7개」(휴업 재고는 뺀다)",
        )

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sold_out_when_only_closed_store_has_stock(self):
        main, gangnam, suwon = self.stores()
        cake = make_category("케이크", "cake")
        make_product("휴업만 재고", cake, stocks=[(main, 0), (suwon, 5)], reviews=[4, 5, 3])

        self.assertEqual(
            self.cell("휴업만 재고", "stock"),
            "품절",
            "영업 매장 0개 + 휴업 매장 5개 → 정답 「품절」",
        )

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_one_in_stock_is_not_sold_out(self):
        main, gangnam, suwon = self.stores()
        cake = make_category("케이크", "cake")
        make_product("재고 0개", cake, stocks=[(main, 0)], reviews=[4, 5, 3])
        make_product("재고 1개", cake, stocks=[(main, 1)], reviews=[4, 5, 3])

        stocks = {n: self.cell(n, "stock") for n in ["재고 0개", "재고 1개"]}
        self.assertEqual(stocks, {"재고 0개": "품절", "재고 1개": "1개"}, "영업 매장 재고 0개 → 「품절」, 1개 → 「1개」")


class RatingTest(ListTestCase):
    def two_open_stores(self):
        return [(make_store("본점"), 3), (make_store("강남점"), 4)]

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_hidden_review_excluded_and_average_rounded_half_up(self):
        cake = make_category("케이크", "cake")
        # 보이는 4·4·5·4 + 숨김 1점. 평균 4.25 → 학교에서 배운 반올림 4.3. 재고 행이 여럿이어도 리뷰 수는 그대로여야 한다
        make_product("별점 케이크", cake, stocks=self.two_open_stores(), reviews=[4, 4, 5, 4, (1, True)])

        self.assertEqual(self.cell("별점 케이크", "rating"), "4.3 (4)", "보이는 리뷰 4·4·5·4 + 숨김 1점 → 정답 「4.3 (4)」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_below_half_rounds_down(self):
        cake = make_category("케이크", "cake")
        # 4점 19개 + 5점 6개 = 106점 / 25개 = 4.24 → 4.2 (4.25와 한 칸 차이)
        make_product("별점 4.24", cake, reviews=[4] * 19 + [5] * 6)

        self.assertEqual(self.cell("별점 4.24", "rating"), "4.2 (25)", "평균 4.24 → 정답 「4.2 (25)」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_review_shows_no_review_text(self):
        cake = make_category("케이크", "cake")
        make_product("리뷰 없는 케이크", cake, stocks=self.two_open_stores())
        make_product("숨김 리뷰만 있는 케이크", cake, reviews=[(2, True)])

        self.assertEqual(self.cell("리뷰 없는 케이크", "rating"), "리뷰 없음", "리뷰 0개 → 정답 「리뷰 없음」")
        self.assertEqual(self.cell("숨김 리뷰만 있는 케이크", "rating"), "리뷰 없음", "보이는 리뷰 0개(숨김 1개) → 정답 「리뷰 없음」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review(self):
        cake = make_category("케이크", "cake")
        make_product("리뷰 1개 케이크", cake, stocks=self.two_open_stores(), reviews=[5])

        self.assertEqual(self.cell("리뷰 1개 케이크", "rating"), "5.0 (1)", "리뷰 1개(5점) → 정답 「5.0 (1)」")


class DetailLinkTest(ListTestCase):
    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_product_name_links_to_its_own_detail_page(self):
        cake = make_category("케이크", "cake")
        first = make_product("첫째 케이크", cake, slug="cake-001")
        second = make_product("둘째 케이크", cake, slug="cake-002")

        rows = by_name(self.list_rows())
        for product in (first, second):
            self.assertEqual(rows[product.name]["href"], f"/products/{product.slug}/", f"「{product.name}」 링크가 틀리다")
            page = self.client.get(rows[product.name]["href"])
            self.assertEqual(page.status_code, 200)
            self.assertContains(page, f'id="product-name">{product.name}<', msg_prefix=f"「{product.name}」 링크가 다른 상품의 상세로 간다")


class FreshValuesTest(ListTestCase):
    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_and_review_changes_show_on_next_request(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        cake = make_category("케이크", "cake")
        product = make_product("변경 케이크", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4])
        self.assertEqual(self.cell("변경 케이크", "stock"), "7개")
        self.assertEqual(self.cell("변경 케이크", "rating"), "4.0 (1)")

        Stock.objects.filter(store=main, product=product).update(quantity=8)
        Review.objects.create(product=product, rating=5)

        self.assertEqual(self.cell("변경 케이크", "stock"), "12개", "본점 재고 3 → 8로 바꾼 뒤 새로 고침 → 정답 「12개」(8 + 4)")
        self.assertEqual(self.cell("변경 케이크", "rating"), "4.5 (2)", "리뷰 5점을 더한 뒤 새로 고침 → 정답 「4.5 (2)」")


class DetailRatingTest(ListTestCase):
    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_matches_list(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        cake = make_category("케이크", "cake")
        stocks = [(main, 3), (gangnam, 4)]
        cases = {
            "보이는 4개 + 숨김 1개": (make_product("별점 케이크", cake, stocks=stocks, reviews=[4, 4, 5, 4, (1, True)]), "4.3 (4)"),
            "리뷰 없음": (make_product("리뷰 없는 케이크", cake, stocks=stocks), "리뷰 없음"),
            "리뷰 1개": (make_product("리뷰 1개 케이크", cake, stocks=stocks, reviews=[5]), "5.0 (1)"),
        }

        rows = by_name(self.list_rows())
        for label, (product, expected) in cases.items():
            self.assertEqual(self.detail_rating(product), expected, f"상세 별점({label}) 정답 「{expected}」")
            self.assertEqual(self.detail_rating(product), rows[product.name]["rating"], f"상세 별점({label})이 목록 별점과 다르다")
