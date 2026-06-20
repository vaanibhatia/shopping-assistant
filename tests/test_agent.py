import pytest
from app.agent import redeem_discount_code, DISCOUNT_CODES

@pytest.fixture(autouse=True)
def reset_discount_codes():
    # Reset in-memory state before each test to ensure test isolation
    DISCOUNT_CODES["WELCOME50"] = {"valid": True, "redeemed": False, "redeemed_by": None}
    DISCOUNT_CODES["SUMMER20"] = {"valid": True, "redeemed": False, "redeemed_by": None}

def test_successful_redemption():
    result = redeem_discount_code("WELCOME50", "user123")
    assert "Success:" in result
    assert DISCOUNT_CODES["WELCOME50"]["redeemed"] is True
    assert DISCOUNT_CODES["WELCOME50"]["redeemed_by"] == "user123"

def test_single_use_limit():
    # First redemption by user123
    result1 = redeem_discount_code("WELCOME50", "user123")
    assert "Success:" in result1

    # Second redemption attempt by the same user
    result2 = redeem_discount_code("WELCOME50", "user123")
    assert "Error:" in result2
    assert "already been redeemed" in result2

    # Second redemption attempt by a different user
    result3 = redeem_discount_code("WELCOME50", "user456")
    assert "Error:" in result3
    assert "already been redeemed" in result3

def test_unregistered_user_id():
    result = redeem_discount_code("WELCOME50", "stranger456")
    assert "Error:" in result
    assert "not registered" in result
    assert DISCOUNT_CODES["WELCOME50"]["redeemed"] is False

def test_empty_user_id():
    result = redeem_discount_code("WELCOME50", "   ")
    assert "Error:" in result
    assert "user ID is required" in result
    assert DISCOUNT_CODES["WELCOME50"]["redeemed"] is False

def test_invalid_discount_code():
    result = redeem_discount_code("INVALID50", "user123")
    assert "Error:" in result
    assert "invalid" in result

def test_case_insensitivity_and_whitespace():
    result = redeem_discount_code("  welcome50  ", "  user123  ")
    assert "Success:" in result
    assert DISCOUNT_CODES["WELCOME50"]["redeemed"] is True
    assert DISCOUNT_CODES["WELCOME50"]["redeemed_by"] == "user123"
