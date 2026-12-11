from datetime import datetime

import pytest
from pydantic import ValidationError

from app.api.anti_passback import AntiPassbackStateRequest


def test_anti_passback_request_accepts_clear_state() -> None:
    request = AntiPassbackStateRequest(
        local_id="local-1",
        subject_type="user",
        subject_id="user-1",
        state=None,
        occurred_at=datetime(2026, 12, 11, 10),
    )

    assert request.state is None


def test_anti_passback_request_rejects_unknown_subject_type() -> None:
    with pytest.raises(ValidationError, match="subject_type"):
        AntiPassbackStateRequest(
            local_id="local-1",
            subject_type="unknown",
            subject_id="user-1",
            state="Inside",
            occurred_at=datetime(2026, 12, 11, 10),
        )
