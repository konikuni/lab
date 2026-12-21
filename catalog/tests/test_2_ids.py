"""문제 2 — 기능 · 테스트 ID 검사. 공통 로직은 catalog/tests/ids.py.

ID 형식 · 중복 · 매핑(notes/FEATURE_MAP.md)과 테스트 주석이 어긋나는 곳을 잡는다.
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids


class RepoIdsTest(SimpleTestCase):
    """저장소의 실제 매핑 · 테스트 파일을 검사한다."""

    def test_ids_format_is_valid(self):
        errors = ids.check_format(ids.repo_rows())
        self.assertEqual(errors, [], ids.report(errors))

    def test_ids_are_unique(self):
        errors = ids.check_duplicates(ids.repo_rows(), ids.repo_tests())
        self.assertEqual(errors, [], ids.report(errors))

    def test_ids_map_matches_problem_2_test_comments(self):
        errors = ids.check_sync(ids.repo_rows(), ids.repo_tests(), problem=2)
        self.assertEqual(errors, [], ids.report(errors))


class CheckerSelfTest(SimpleTestCase):
    """검사 로직이 어긋난 곳을 정말 잡는지 — 일부러 틀린 자료로 확인한다."""

    GOOD_ROW = "| F-PRICING-001 | 일반 등급은 정가 | catalog/x.py:f | T-PRICING-001-FUNC-001 → test_p1_plain | 문제 2 · P1 |"
    GOOD_TEST = (
        "class T:\n"
        "    # 기능: 일반 등급은 정가 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001\n"
        "    def test_p1_plain(self):\n"
        "        pass\n"
    )

    def rows(self, *lines):
        return ids.parse_map("\n".join(lines))

    def scanned(self, source=GOOD_TEST, name="catalog/tests/test_2_features.py"):  # test로 시작하지 않는 이름(테스트로 읽히지 않게)
        return ids.scan_source(source, name)

    def test_good_data_has_no_findings(self):
        self.assertEqual(ids.check_all(2, self.rows(self.GOOD_ROW), self.scanned()), [])

    def test_blank_test_cell_is_skipped(self):
        row = "| F-PRICING-002 | 아직 테스트 전 | catalog/x.py:g |  | 문제 2 · P2 |"
        self.assertEqual(ids.check_all(2, self.rows(self.GOOD_ROW, row), self.scanned()), [])

    def test_bad_feature_id_format_is_caught(self):
        for bad in ("F-PRICING-1", "F-SHOP-001", "F-PRICING-0001"):
            row = self.GOOD_ROW.replace("F-PRICING-001", bad)
            self.assertTrue(ids.check_format(self.rows(row)), f"{bad}를 잡지 못했다")

    def test_bad_test_id_format_is_caught(self):
        for bad in ("T-PRICING-001-UNIT-001", "T-PRICING-001-FUNC-1", "T-PRICING-FUNC-001"):
            row = self.GOOD_ROW.replace("T-PRICING-001-FUNC-001", bad)
            self.assertTrue(ids.check_format(self.rows(row)), f"{bad}를 잡지 못했다")

    def test_test_id_prefix_must_match_feature_id(self):
        row = self.GOOD_ROW.replace("T-PRICING-001-FUNC-001", "T-PRICING-002-FUNC-001")
        self.assertTrue(ids.check_format(self.rows(row)))

    def test_duplicate_ids_are_caught(self):
        second = self.GOOD_ROW.replace("test_p1_plain", "test_p1_other")
        self.assertTrue(ids.check_duplicates(self.rows(self.GOOD_ROW, second), []))  # 같은 F-ID · T-ID가 두 행에
        twin = self.GOOD_TEST + "    # 기능: 복사 · F-PRICING-001 · T-PRICING-001-FUNC-001\n    def test_p1_copy(self):\n        pass\n"
        self.assertTrue(ids.check_duplicates(self.rows(self.GOOD_ROW), self.scanned(twin)))  # 주석의 T-ID가 두 번

    def test_comment_mismatch_is_caught(self):
        wrong_id = self.GOOD_TEST.replace("T-PRICING-001-FUNC-001", "T-PRICING-001-FUNC-002")
        no_comment = "class T:\n    def test_p1_plain(self):\n        pass\n"
        unknown_test = self.GOOD_TEST.replace("test_p1_plain", "test_p1_renamed")
        for source in (wrong_id, no_comment, unknown_test):
            errors = ids.check_sync(self.rows(self.GOOD_ROW), self.scanned(source), problem=2)
            self.assertTrue(errors, f"어긋남을 잡지 못했다: {source!r}")

    def test_comment_id_missing_from_map_is_caught(self):
        errors = ids.check_sync(self.rows(), self.scanned(), problem=2)
        self.assertTrue(errors)

    def test_problem_1_rows_only_need_the_test_to_exist(self):
        row = self.GOOD_ROW.replace("문제 2", "문제 1")
        no_comment = "class T:\n    def test_p1_plain(self):\n        pass\n"
        self.assertEqual(ids.check_sync(self.rows(row), self.scanned(no_comment, "catalog/tests/test_1_features.py"), problem=1), [])
        self.assertTrue(ids.check_sync(self.rows(row), [], problem=1))  # 테스트가 없으면 잡는다
