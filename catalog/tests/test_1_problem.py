"""문제 1 상품 목록 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

테스트 이름의 첫 토막(test_g1_…)이 harness/CONTRACT-1.md 「재현 테스트」 표의 번호다.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products, make_store

LIST_URL = "/products/"
SMALL, EXTRA = 5, 20  # 상품 5개일 때와 25개(5 + 20)일 때를 잰다
MAX_QUERIES = 8


class QueryCountTest(TestCase):
    def queries_to_open_list(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, 200)
        return len(captured.captured_queries)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow_with_product_count(self):
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(SMALL, stores=stores)
        small = self.queries_to_open_list()
        make_products(EXTRA, stores=stores)
        large = self.queries_to_open_list()

        growth = large - small
        summary = f"상품 {SMALL}개 → 쿼리 {small}개, 상품 {SMALL + EXTRA}개 → 쿼리 {large}개({growth}개 증가)"
        self.assertEqual(growth, 0, summary)
        self.assertLessEqual(large, MAX_QUERIES, f"{summary} — 쿼리 {large}개는 {MAX_QUERIES}개를 넘는다")
