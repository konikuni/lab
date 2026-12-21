"""회원 등급별 가격 계산 — 화면(뷰 · 템플릿)이 쓰는 한 곳.

할인율은 설정 MEMBER_DISCOUNT_RATES에서만 읽는다. 화면 코드에는 할인 숫자도 끝자리 처리 규칙도 적지 않는다.
상세 · 목록 · 장바구니 · 주문 · 머리글 배너가 모두 이 모듈의 값을 쓴다.
"""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(정수 퍼센트). 할인이 없는 등급이면 0."""
    return settings.MEMBER_DISCOUNT_RATES.get(tier, 0)


def member_price(price, tier):
    """정가와 회원 등급으로 화면에 보일 가격(원)을 계산한다.

    할인이 없는 등급은 정가 그대로다. 할인이 있으면 정가에서 할인율만큼 깎고 10원 미만을 버린다.
    """
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10
