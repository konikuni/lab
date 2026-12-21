"""문제 3 픽업 예약 — 지킬 기능(회귀 테스트: 고치기 전후 모두 통과).

맞다고 보는 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 화면 값을 베끼지 않는다.
테스트 이름의 첫 토막(test_rp2_…)이 harness/CONTRACT-3.md 「지킬 기능」 표의 번호이고,
notes/keep-3.md 「정답 데이터셋」 한 줄이 subTest 한 행이다(CLAUDE.md 「테스트 표준」).
공통 조건: 본점 08:00~20:00 · 월요일 휴무 · 호두 깜빠뉴 · 지금 = 2026-12-01(화) 14:00 서울 시각.
날짜는 화~토요일로 잡는다(월요일 · 일요일은 휴무 요일 판단이라 재현 테스트가 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
SLUG = "walnut-campagne"
OK = "예약 완료"
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QTY = "한 번에 1~10개까지 예약할 수 있습니다."


def msg_over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupCase(TestCase):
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


class AcceptTest(PickupCase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saves_one_reservation_and_one_notification(self):
        for quantity, date, time in [(2, "2026-12-02", "11:00")]:  # 수요일 11:00, 2개
            with self.subTest(date=date, time=time, quantity=quantity):
                self.given()  # Given: 영업 중인 본점 · 아무 예약도 없음
                with frozen_now(NOW):  # When: 수요일 11:00 픽업을 2개 예약한다
                    shown = reserve(self.client, self.store, SLUG, quantity, date, time)
                self.assert_outcome(shown, OK, 0)  # Then: 「예약 완료」 · 예약 1건 · 알림 1건


class HoursTest(PickupCase):
    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30_minutes_before_closing(self):
        rows = [("19:30", OK), ("19:31", MSG_HOURS), ("08:00", OK), ("07:59", MSG_HOURS)]
        for time, expected in rows:
            with self.subTest(time=time):
                self.given()  # Given: 본점 08:00~20:00 · 아무 예약도 없음
                with frozen_now(NOW):  # When: 수요일(12-02) 그 시각에 2개 예약한다
                    shown = reserve(self.client, self.store, SLUG, 2, "2026-12-02", time)
                self.assert_outcome(shown, expected, 0)  # Then: 받거나 영업시간 안내로 거절


class LeadTimeTest(PickupCase):
    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_after_now(self):
        rows = [("16:00", OK), ("15:59", MSG_LEAD)]
        for time, expected in rows:
            with self.subTest(time=time):
                self.given()  # Given: 지금 14:00 · 아무 예약도 없음
                with frozen_now(NOW):  # When: 오늘(12-01) 그 시각에 2개 예약한다
                    shown = reserve(self.client, self.store, SLUG, 2, "2026-12-01", time)
                self.assert_outcome(shown, expected, 0)  # Then: 받거나 2시간 안내로 거절


class DateRangeTest(PickupCase):
    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days_from_today(self):
        rows = [
            ("2026-12-01", "17:00", OK),  # 오늘
            ("2026-12-08", "11:00", OK),  # 7일째(화)
            ("2026-12-09", "11:00", MSG_DAYS),  # 8일째(수)
            ("2026-11-30", "11:00", MSG_DAYS),  # 어제
        ]
        for date, time, expected in rows:
            with self.subTest(date=date, time=time):
                self.given()  # Given: 지금 12-01(화) 14:00 · 아무 예약도 없음
                with frozen_now(NOW):  # When: 그 날짜에 2개 예약한다
                    shown = reserve(self.client, self.store, SLUG, 2, date, time)
                self.assert_outcome(shown, expected, 0)  # Then: 받거나 날짜 범위 안내로 거절


class QuantityTest(PickupCase):
    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_from_one_to_ten(self):
        rows = [(1, OK), (10, OK), (11, MSG_QTY), (0, MSG_QTY)]
        for quantity, expected in rows:
            with self.subTest(quantity=quantity):
                self.given()  # Given: 한도 행 없음(기본 20) · 아무 예약도 없음
                with frozen_now(NOW):  # When: 수요일(12-02) 11:00에 그 수량을 예약한다
                    shown = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")
                self.assert_outcome(shown, expected, 0)  # Then: 받거나 수량 안내로 거절


class DailyLimitTest(PickupCase):
    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_bookings_over_daily_limit_are_refused_with_remaining(self):
        same = "2026-12-02 11:00"  # 먼저 있던 예약도 이번과 같은 날 같은 시각
        rows = [  # (한도, 먼저 있던 수량, 이번 수량, 정답)
            (12, 10, 2, OK),
            (12, 10, 3, msg_over(2)),
            (None, 10, 10, OK),
            (None, 20, 1, msg_over(0)),
        ]
        for limit, before, quantity, expected in rows:
            with self.subTest(limit=limit, before=before, quantity=quantity):
                self.given(prior=[(before, same)], limit=limit)  # Given: 한도 · 같은 시각에 이미 있는 예약
                with frozen_now(NOW):  # When: 같은 날 같은 시각(11:00)에 예약한다
                    shown = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")
                self.assert_outcome(shown, expected, 1)  # Then: 받거나 남은 수량 안내로 거절


class PriorityTest(PickupCase):
    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_the_highest_priority_message_is_shown(self):
        rows = [  # (먼저 있던 예약, 한도, 수량, 날짜, 시각, 정답 안내)
            ([], None, 11, "2026-12-09", "19:45", MSG_QTY),  # 수량 + 날짜 + 영업시간 → 수량
            ([], None, 2, "2026-12-09", "19:45", MSG_DAYS),  # 날짜 + 영업시간 → 날짜
            ([], None, 2, "2026-12-01", "07:00", MSG_HOURS),  # 영업시간 + 2시간 → 영업시간
            ([(10, "2026-12-01 15:00")], 12, 3, "2026-12-01", "15:00", MSG_LEAD),  # 2시간 + 한도 → 2시간
        ]
        for prior, limit, quantity, date, time, expected in rows:
            with self.subTest(quantity=quantity, date=date, time=time):
                self.given(prior=prior, limit=limit)  # Given: 두 규칙 이상을 어기는 입력의 바탕
                with frozen_now(NOW):  # When: 그 입력으로 예약한다
                    shown = reserve(self.client, self.store, SLUG, quantity, date, time)
                self.assert_outcome(shown, expected, len(prior))  # Then: 안내 하나만 · 저장 변화 없음
