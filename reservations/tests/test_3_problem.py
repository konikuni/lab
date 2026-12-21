"""문제 3 픽업 예약 — 문제 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

맞다고 보는 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면의 결과(월요일 예약 완료 ·
한도를 넘긴 예약 완료)를 정답으로 옮겨 적지 않는다. 테스트 이름의 첫 토막(test_c1_…)이
harness/CONTRACT-3.md 「재현 테스트」 표의 번호다.
공통 조건: 본점 08:00~20:00 · 월요일 휴무 · 호두 깜빠뉴 · 지금 = 2026-12-01(화) 14:00 서울 시각.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
SLUG = "walnut-campagne"
OK = "예약 완료"
MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."


def msg_over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class ProblemCase(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)

    def given(self, prior=(), limit=None):
        """행마다 처음 상태로: 먼저 있던 예약 [(수량, 픽업 일시)]과 하루 한도(None이면 한도 행 없음 = 기본 20)."""
        Reservation.objects.all().delete()
        DailyCapacity.objects.all().delete()
        if limit is not None:
            DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=limit)
        for quantity, pickup in prior:
            Reservation.objects.create(
                store=self.store, product=self.product, quantity=quantity, pickup_at=at(pickup), created_at=at(NOW)
            )

    def assert_outcome(self, shown, expected, prior_count):
        """접수면 「예약 완료」 · 예약 +1 · 알림 1, 거절이면 안내 문구 그대로 · 저장 변화 없음."""
        if expected == OK:
            self.assertTrue(shown["ok"], shown["message"])
            self.assertEqual(saved_counts(), {"reservations": prior_count + 1, "notifications": 1})
        else:
            self.assertEqual(shown["message"], expected)
            self.assertEqual(saved_counts(), {"reservations": prior_count, "notifications": 0})


class ClosedWeekdayTest(ProblemCase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_is_refused_and_other_weekdays_are_accepted(self):
        rows = [("2026-12-07", MSG_CLOSED), ("2026-12-06", OK)]  # 월요일(휴무) · 일요일(휴무 아님)
        for date, expected in rows:
            with self.subTest(date=date):
                self.given()  # Given: 본점(월요일 휴무) · 아무 예약도 없음
                with frozen_now(NOW):  # When: 그 날 11:00에 2개 예약한다
                    shown = reserve(self.client, self.store, SLUG, 2, date, "11:00")
                self.assert_outcome(shown, expected, 0)  # Then: 월요일은 휴무 안내로 거절 · 일요일은 예약 완료


class DailyTotalTest(ProblemCase):
    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_all_bookings_of_the_day(self):
        rows = [  # (먼저 있던 예약 일시, 이번 날짜, 이번 시각, 이번 수량, 정답)
            ("2026-12-02 11:00", "2026-12-02", "12:00", 3, msg_over(2)),  # 10 + 3 > 12
            ("2026-12-02 11:00", "2026-12-02", "12:00", 2, OK),  # 10 + 2 = 12
            ("2026-12-03 11:00", "2026-12-02", "12:00", 10, OK),  # 다른 날의 예약은 세지 않는다
        ]
        for before_at, date, time, quantity, expected in rows:
            with self.subTest(before=before_at, date=date, time=time, quantity=quantity):
                self.given(prior=[(10, before_at)], limit=12)  # Given: 한도 12 · 먼저 있던 10개
                with frozen_now(NOW):  # When: 12-02 12:00에 예약한다
                    shown = reserve(self.client, self.store, SLUG, quantity, date, time)
                self.assert_outcome(shown, expected, 1)  # Then: 넘으면 남은 수량 안내로 거절 · 아니면 예약 완료
