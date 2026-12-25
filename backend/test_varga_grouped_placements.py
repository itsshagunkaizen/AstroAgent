import pytest
from unittest.mock import patch
from app import varga_validator as vv

CTX = {"chart_status": "calculated"}
D10 = {"placements": {
    "Mercury": {"sign": "Scorpio", "house": 10},
    "Saturn": {"sign": "Scorpio", "house": 10},
    "Mars": {"sign": "Gemini", "house": 5},
    "Sun": {"sign": "Leo", "house": 7},
    "Jupiter": {"sign": "Capricorn", "house": 12},
}}
CHARTS = {"charts": {"D10": D10}}

def errors(text, charts=CHARTS):
    with patch.object(vv, "build_selected_vargas", return_value=charts):
        return vv.validate_varga_claims("## D10\n" + text, CTX, "career")

@pytest.mark.parametrize("text", [
    "Mercury and Saturn are in Scorpio, 10th house.",
    "Mercury & Saturn occupy the 10th house in Scorpio.",
    "Mercury aur Saturn dono Scorpio mein 10th house mein hain.",
    "Mercury, Saturn are placed together in the 10th house (Scorpio).",
    "The 10th house (Scorpio) contains Mercury and Saturn.",
    "10th house mein Mercury aur Saturn hain.",
    "The 10th house is occupied by Mercury and Saturn.",
    "Mercury (Scorpio, 10th house).",
    "Mercury sits in the 10th house.",
    "D10 Mercury: Scorpio, House 10.",
    "D10 Mercury: Scorpio, House 10. D10 Saturn: Scorpio, House 10.",
    "Mercury and Saturn are in Scorpio and the 10th house.",
    "Mars occupies Gemini (5th house).",
])
def test_correct_explicit_wording(text):
    assert errors(text) == []

@pytest.mark.parametrize("text, expected", [
    ("Mercury and Saturn are in Taurus, 10th house.", "D10 Mercury sign contradiction"),
    ("Mercury and Saturn are in Taurus, 10th house.", "D10 Saturn sign contradiction"),
    ("Mercury and Saturn are in Scorpio, 7th house.", "D10 Mercury house contradiction"),
    ("Mercury and Saturn are in Scorpio, 7th house.", "D10 Saturn house contradiction"),
    ("Mercury aur Mars dono Scorpio mein 10th house mein hain.", "D10 Mars sign contradiction"),
    ("Mercury aur Mars dono Scorpio mein 10th house mein hain.", "D10 Mars house contradiction"),
    ("The 7th house (Leo) contains Mercury and Saturn.", "D10 Mercury sign contradiction"),
    ("The 7th house (Leo) contains Mercury and Saturn.", "D10 Saturn house contradiction"),
    ("Mercury (Taurus, 10th house).", "D10 Mercury sign contradiction"),
    ("Mercury occupies the 7th house.", "D10 Mercury house contradiction"),
    ("Mercury and Saturn are in Scorpio and Taurus.", "grouped placement is ambiguous"),
    ("Mercury and Saturn are in Scorpio and Taurus respectively.", "grouped placement is ambiguous"),
])
def test_wrong_values_or_ambiguity_blocked(text, expected):
    assert any(expected in e for e in errors(text)), errors(text)

def test_missing_chart_not_silently_accepted():
    assert any("without supplied" in e for e in errors(
        "Mercury and Saturn are in Scorpio, 10th house.", {"charts": {}}))

def test_unsupported_field_remains_blocked():
    result = errors("Mercury is in Scorpio, 10th house, Nakshatra Anuradha.")
    assert any("unsupported divisional placement field" in e for e in result)

def test_ordinary_interpretation_is_not_a_claim():
    assert errors("This placement is traditionally associated with disciplined work.") == []

def test_unknown_wording_still_fails_closed():
    result = errors("Mercury placement is described in the 99th house through unclear phrasing.")
    assert result, "Unverified explicit placement must not be silently accepted."

def test_wrong_first_member_not_masked_by_correct_second():
    result = errors("Mars and Saturn occupy the 10th house in Scorpio.")
    assert any("D10 Mars house contradiction" in e for e in result)
    assert not any("D10 Saturn house contradiction" in e for e in result)
