from datetime import datetime

import pytest
from pydantic import ValidationError

from app.api.visits import VisitCreateRequest


def test_visit_request_accepts_multiple_locations() -> None:
    request = VisitCreateRequest(
        visitor_id="visitor-1",
        valid_from=datetime(2026, 12, 10, 8),
        valid_to=datetime(2026, 12, 10, 18),
        location_ids=["loc-1", "loc-2"],
    )

    assert request.location_ids == ["loc-1", "loc-2"]


def test_visit_request_rejects_invalid_window() -> None:
    with pytest.raises(ValidationError, match="valid_from"):
        VisitCreateRequest(
            visitor_id="visitor-1",
            valid_from=datetime(2026, 12, 10, 18),
            valid_to=datetime(2026, 12, 10, 8),
            location_ids=["loc-1"],
        )


def test_visit_request_rejects_duplicate_locations() -> None:
    with pytest.raises(ValidationError, match="location_ids"):
        VisitCreateRequest(
            visitor_id="visitor-1",
            valid_from=datetime(2026, 12, 10, 8),
            valid_to=datetime(2026, 12, 10, 18),
            location_ids=["loc-1", "loc-1"],
        )
