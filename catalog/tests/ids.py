"""기능 · 테스트 ID 검사의 공통 로직.

ID 규칙은 CLAUDE.md 「이름 규칙」의 「ID 규칙」이다.
    기능 ID   F-{DOMAIN}-{NNN}
    테스트 ID T-{DOMAIN}-{NNN}-{TYPE}-{NNN}

매핑 파일 `notes/FEATURE_MAP.md`의 표와, 테스트 파일에서 `def test_…` 바로 위 주석의 ID를 읽어 맞춰 본다.
이 모듈은 검사 결과를 「문제 줄」 목록으로 돌려줄 뿐이다. 목록이 비어 있으면 어긋나는 곳이 없다.
catalog/tests/test_2_ids.py · reservations/tests/test_3_ids.py가 이 목록이 비어 있는지 본다.

문제 1(baseline-1 이전에 만든 테스트)은 테스트 주석에 ID가 없다(그 테스트는 고치지 않는다).
그래서 문제 1 행은 「매핑에 적은 테스트가 실제로 있는가」만 본다. 주석 비교는 문제 2 · 3부터다.
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_FILE = APP / "notes" / "FEATURE_MAP.md"
TEST_DIRS = (APP / "catalog" / "tests", APP / "reservations" / "tests")

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")
FIRST_PROBLEM_WITH_COMMENT_IDS = 2

FEATURE_ID = re.compile(r"F-(%s)-(\d{3})" % "|".join(DOMAINS))
TEST_ID = re.compile(r"T-(%s)-(\d{3})-(%s)-(\d{3})" % ("|".join(DOMAINS), "|".join(TYPES)))
ANY_ID = re.compile(r"\b[FT]-[A-Z0-9]+(?:-[A-Z0-9]+)+\b")  # 주석에서 ID처럼 생긴 글자(형식이 틀린 것도 잡는다)
MAPPED_TEST = re.compile(r"(T-[^\s→|<]+)\s*→\s*(test_\w+)")  # 테스트 칸의 「ID → 이름」
PROBLEM_NO = re.compile(r"문제\s*(\d)")
TEST_FILE = re.compile(r"test_(\d)_(features|problem)\.py")
BLANK_CELLS = {"", "-", "—", "–"}


# ---- 읽기 ----

def parse_map(text):
    """매핑 표의 행(첫 칸이 F-로 시작하는 줄)을 읽는다.

    한 행: {line, cells, fid, feature, code, tests_text, contract, tests[(T-ID, 테스트 이름)], problem, blank}
    """
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.lstrip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells or not cells[0].startswith("F-"):
            continue
        cell = lambda i: cells[i] if len(cells) > i else ""  # noqa: E731
        found = PROBLEM_NO.search(cell(4))
        rows.append({
            "line": number, "cells": len(cells), "fid": cells[0], "feature": cell(1), "code": cell(2),
            "tests_text": cell(3), "contract": cell(4), "tests": MAPPED_TEST.findall(cell(3)),
            "problem": int(found.group(1)) if found else None,
            "blank": cell(3) in BLANK_CELLS,  # 아직 테스트를 만들기 전인 기능
        })
    return rows


def scan_source(source, filename):
    """테스트 파일 내용에서 `def test_…`와 그 바로 위 주석의 ID를 읽는다."""
    lines = source.splitlines()
    found = []
    for i, line in enumerate(lines):
        match = re.match(r"\s*def (test_\w+)\(", line)
        if not match:
            continue
        j = i - 1
        while j >= 0 and not lines[j].strip():
            j -= 1
        comment = lines[j].strip() if j >= 0 and lines[j].strip().startswith("#") else ""
        ids = ANY_ID.findall(comment)
        found.append({
            "file": filename, "line": i + 1, "name": match.group(1), "comment": comment,
            "fids": [x for x in ids if x.startswith("F-")], "tids": [x for x in ids if x.startswith("T-")],
        })
    return found


def repo_rows():
    return parse_map(MAP_FILE.read_text(encoding="utf-8")) if MAP_FILE.exists() else []


def repo_tests():
    """test_N_features.py · test_N_problem.py의 테스트(이 검사 파일 자신의 예시 글은 읽지 않는다)."""
    found = []
    for folder in TEST_DIRS:
        for path in sorted(folder.glob("test_*.py")):
            if TEST_FILE.fullmatch(path.name):
                found += scan_source(path.read_text(encoding="utf-8"), f"{folder.parent.name}/tests/{path.name}")
    return found


def _file_problem(filename):
    match = TEST_FILE.search(filename)
    return int(match.group(1)) if match else None


# ---- 검사 ----

def check_format(rows):
    """ID 형식과 매핑 표의 모양."""
    errors = []
    for row in rows:
        at = f"매핑 {row['line']}행 {row['fid']}"
        if row["cells"] != 5:
            errors.append(f"{at}: 열이 {row['cells']}개다(기능 ID | 기능 | 코드 | 테스트 | 검증 기준 번호 다섯 열)")
        if not FEATURE_ID.fullmatch(row["fid"]):
            errors.append(f"{at}: 기능 ID 형식이 틀리다(F-{{DOMAIN}}-{{NNN}}, DOMAIN은 {'·'.join(DOMAINS)})")
        if row["problem"] is None:
            errors.append(f"{at}: 검증 기준 번호 칸에 「문제 N」이 없다")
        if row["blank"]:
            continue  # 테스트 칸이 빈 행은 건너뛴다
        if not row["tests"]:
            errors.append(f"{at}: 테스트 칸을 「T-ID → 테스트 이름」으로 읽지 못했다: {row['tests_text'][:60]}")
        for tid, name in row["tests"]:
            if not TEST_ID.fullmatch(tid):
                errors.append(f"{at}: 테스트 ID 형식이 틀리다 {tid}(T-{{DOMAIN}}-{{NNN}}-{{TYPE}}-{{NNN}}, TYPE은 {'·'.join(TYPES)})")
                continue
            feature = FEATURE_ID.fullmatch(row["fid"])
            if feature and tid.split("-")[1:3] != [feature.group(1), feature.group(2)]:
                errors.append(f"{at}: 테스트 ID {tid}의 앞부분이 기능 ID와 다르다")
    return errors


def check_duplicates(rows, tests):
    """기능 ID · 테스트 ID가 저장소 안에서 고유한가(매핑 안, 테스트 주석 안)."""
    errors = []

    def twice(values, what, where):
        seen = set()
        for value in values:
            if value in seen:
                errors.append(f"{where}에서 {what} {value}이(가) 두 번 이상 나온다")
            seen.add(value)

    twice([row["fid"] for row in rows], "기능 ID", "매핑")
    twice([tid for row in rows for tid, _ in row["tests"]], "테스트 ID", "매핑")
    twice([tid for test in tests for tid in test["tids"]], "테스트 ID", "테스트 주석")
    return list(dict.fromkeys(errors))


def check_sync(rows, tests, problem):
    """문제 N의 매핑 행과 테스트 파일이 어긋나는 곳."""
    errors = []
    by_name = {}
    for test in tests:
        by_name.setdefault(test["name"], []).append(test)

    # 매핑 → 테스트: 적어 둔 테스트가 있고(문제 2 · 3부터) 주석에 같은 ID가 있는가
    for row in rows:
        if row["problem"] != problem or row["blank"]:
            continue
        for tid, name in row["tests"]:
            at = f"매핑 {row['line']}행 {row['fid']} {tid}"
            if name not in by_name:
                errors.append(f"{at}: 테스트 {name}을(를) 테스트 파일에서 찾지 못했다")
                continue
            if problem < FIRST_PROBLEM_WITH_COMMENT_IDS:
                continue
            test = by_name[name][0]
            where = f"{test['file']}:{test['line']} {name}"
            if tid not in test["tids"]:
                errors.append(f"{at}: {where} 바로 위 주석에 {tid}가 없다(주석: {test['comment'] or '없음'})")
            if row["fid"] not in test["fids"]:
                errors.append(f"{at}: {where} 바로 위 주석에 {row['fid']}가 없다(주석: {test['comment'] or '없음'})")

    # 테스트 → 매핑: 문제 N의 테스트 파일에 있는 테스트가 매핑에 있고 이름이 같은가
    if problem >= FIRST_PROBLEM_WITH_COMMENT_IDS:
        mapped = {tid: (row, name) for row in rows for tid, name in row["tests"]}
        for test in tests:
            if _file_problem(test["file"]) != problem:
                continue
            where = f"{test['file']}:{test['line']} {test['name']}"
            if not test["tids"]:
                errors.append(f"{where}: 바로 위 주석에 테스트 ID가 없다(주석: {test['comment'] or '없음'})")
            for tid in test["tids"]:
                if tid not in mapped:
                    errors.append(f"{where}: 주석의 {tid}가 매핑에 없다")
                elif mapped[tid][1] != test["name"]:
                    errors.append(f"{where}: 주석의 {tid}는 매핑에서 테스트 {mapped[tid][1]}이다(이름이 다르다)")
    return errors


def check_all(problem, rows=None, tests=None):
    """형식 · 중복 · 매핑과 주석 어긋남을 한꺼번에. 저장소의 실제 파일을 읽는다."""
    rows = repo_rows() if rows is None else rows
    tests = repo_tests() if tests is None else tests
    return check_format(rows) + check_duplicates(rows, tests) + check_sync(rows, tests, problem)


def report(errors):
    return "ID 검사에서 어긋난 곳 {}개:\n  ".format(len(errors)) + "\n  ".join(errors)
