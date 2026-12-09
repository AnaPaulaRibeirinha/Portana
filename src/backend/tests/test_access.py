from datetime import datetime, time

from app.domain.access import (
    AccessAuthorization,
    AccessCredential,
    AccessDecision,
    AccessDirection,
    AccessLocation,
    AccessRule,
    AccessSubject,
    DenialReason,
    decide_access,
    denial_reason_for,
    authorize_access,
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


def _authorization(**changes: object) -> AccessAuthorization:
    values: dict[str, object] = {
        "subject": AccessSubject(
            user_id="u-1",
            active=True,
            rule=AccessRule(frozenset({0}), time(8), time(18), frozenset({"main"})),
        ),
        "credential": AccessCredential("card-1"),
        "location": AccessLocation("garage"),
        "access_point": "main",
        "at": datetime(2026, 11, 23, 10),
        "subject_location_ids": frozenset({"garage"}),
    }
    values.update(changes)
    return AccessAuthorization(**values)


def test_authorization_rejects_expired_credential_before_schedule() -> None:
    request = _authorization(
        credential=AccessCredential("card-1", valid_to=datetime(2026, 11, 22, 23, 59)),
    )

    assert authorize_access(request) is AccessDecision.CREDENTIAL_EXPIRED


def test_authorization_rejects_full_location_on_entrance() -> None:
    request = _authorization(
        location=AccessLocation("garage", max_capacity=10, current_capacity=10),
        direction=AccessDirection.ENTRANCE,
    )

    assert authorize_access(request) is AccessDecision.MAX_CAPACITY


def test_authorization_applies_anti_passback_after_other_rules() -> None:
    request = _authorization(
        location=AccessLocation("garage", anti_passback_enabled=True),
        direction=AccessDirection.ENTRANCE,
        last_direction=AccessDirection.ENTRANCE,
    )

    assert authorize_access(request) is AccessDecision.ANTI_PASSBACK


def test_visitor_requires_an_active_visit_for_the_location() -> None:
    request = _authorization(
        subject=AccessSubject(user_id="v-1", active=True, rule=None, is_visitor=True),
    )

    assert authorize_access(request) is AccessDecision.NO_ACTIVE_VISIT
