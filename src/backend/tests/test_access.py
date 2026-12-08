from datetime import datetime, time

from app.domain.access import (
    AccessDecision,
    AccessRule,
    AccessSubject,
    DenialReason,
    decide_access,
    denial_reason_for,
)


def test_allows_access_inside_rule() -> None:
    subject = AccessSubject(
        user_id="u-1",
        active=True,
        rule=AccessRule(frozenset({0}), time(8), time(18), frozenset({"main"})),
    )

    assert decide_access(subject, "main", datetime(2026, 11, 23, 10)) is AccessDecision.ALLOWED


def test_denies_access_outside_schedule() -> None:
    subject = AccessSubject(
        user_id="u-1",
        active=True,
        rule=AccessRule(frozenset({0}), time(8), time(18), frozenset({"main"})),
    )

    assert decide_access(subject, "main", datetime(2026, 11, 23, 19)) is AccessDecision.OUTSIDE_SCHEDULE


def test_maps_controller_event_reason_from_decision() -> None:
    assert denial_reason_for(AccessDecision.ALLOWED) is DenialReason.NONE
    assert denial_reason_for(AccessDecision.USER_INACTIVE) is DenialReason.USER_INACTIVE
    assert denial_reason_for(AccessDecision.ACCESS_POINT_NOT_ALLOWED) is DenialReason.ACCESS_POINT_NOT_ALLOWED
    assert denial_reason_for(AccessDecision.OUTSIDE_SCHEDULE) is DenialReason.OUTSIDE_SCHEDULE
