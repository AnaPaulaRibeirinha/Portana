from datetime import time

import pytest
from pydantic import ValidationError

from app.api.access_rules import AccessRuleRequest


def test_access_rule_accepts_weekdays_and_time_window() -> None:
    rule = AccessRuleRequest(
        user_id="u-1",
        weekdays=[0, 1, 2, 3, 4],
        start_time=time(8),
        end_time=time(18),
        access_points=["main", "garage"],
    )

    assert rule.weekdays == [0, 1, 2, 3, 4]


@pytest.mark.parametrize(
    "payload",
    [
        {"weekdays": [7]},
        {"weekdays": [1, 1]},
        {"start_time": time(18), "end_time": time(8)},
        {"access_points": [" "]},
    ],
)
def test_access_rule_rejects_invalid_values(payload: dict[str, object]) -> None:
    valid = {
        "user_id": "u-1",
        "weekdays": [0],
        "start_time": time(8),
        "end_time": time(18),
        "access_points": ["main"],
    }
    valid.update(payload)

    with pytest.raises(ValidationError):
        AccessRuleRequest(**valid)
