from app.api.lpr import extract_plate, lpr_response, normalize_plate


def test_normalize_plate_uses_letters_and_digits_only() -> None:
    assert normalize_plate("qpn-6d87") == "QPN6D87"
    assert normalize_plate(" qpn 6d87 ") == "QPN6D87"


def test_extract_plate_reads_manufacturer_payload() -> None:
    plate, real_plate = extract_plate(
        {"AlarmInfoPlate": {"result": {"PlateResult": {"license": "QPN-6D87", "realplate": True}}}}
    )

    assert plate == "QPN6D87"
    assert real_plate is True


def test_lpr_response_matches_camera_contract() -> None:
    assert lpr_response(True)["Response_AlarmInfoPlate"]["info"] == "ok"
    assert lpr_response(False)["Response_AlarmInfoPlate"]["info"] == "no"
