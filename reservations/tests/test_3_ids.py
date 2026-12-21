"""문제 3 — 기능 · 테스트 ID 검사. 공통 로직은 catalog/tests/ids.py.

ID 형식 · 중복 · 매핑(notes/FEATURE_MAP.md)과 테스트 주석이 어긋나는 곳을 잡는다.
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids


class RepoIdsTest(SimpleTestCase):
    def test_ids_format_is_valid(self):
        errors = ids.check_format(ids.repo_rows())
        self.assertEqual(errors, [], ids.report(errors))

    def test_ids_are_unique(self):
        errors = ids.check_duplicates(ids.repo_rows(), ids.repo_tests())
        self.assertEqual(errors, [], ids.report(errors))

    def test_ids_map_matches_problem_3_test_comments(self):
        errors = ids.check_sync(ids.repo_rows(), ids.repo_tests(), problem=3)
        self.assertEqual(errors, [], ids.report(errors))
