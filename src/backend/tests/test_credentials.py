from datetime import datetime

import pytest
from pydantic import ValidationError

from app.api.credentials import CredentialCreateRequest
from app.domain.access import CredentialType


def test_credential_request_accepts_expiration_and_credits() -> None:
    request = CredentialCreateRequest(
        user_id="u-1",
        credential_type=CredentialType.CARD,
        value="card-value",
        valid_from=datetime(2026, 12, 1, 8),
        valid_to=datetime(2026, 12, 31, 18),
        credits=3,
    )

    assert request.credential_type is CredentialType.CARD
    assert request.credits == 3


def test_credential_request_rejects_invalid_validity_window() -> None:
    with pytest.raises(ValidationError, match="valid_from"):
        CredentialCreateRequest(
            user_id="u-1",
            credential_type=CredentialType.QR_CODE,
            value="qr-value",
            valid_from=datetime(2026, 12, 31, 18),
            valid_to=datetime(2026, 12, 1, 8),
        )
