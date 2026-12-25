
from app.interpretation_validator import validate_interpretation


CONTEXT = {
    "birth_chart": {
        "ascendant": {
            "sign": "Libra",
            "nakshatra": "Swati",
            "pada": 2,
        },
        "planets": {
            "Sun": {
                "sign": "Taurus",
                "nakshatra": "Rohini",
                "pada": 4,
            },
            "Moon": {
                "sign": "Aquarius",
                "nakshatra": "Purva Bhadrapada",
                "pada": 1,
            },
        },
    },
}


ANSWER = """
### **Ascendant (Lagna)**
* **Sign:** Libra
* **Nakshatra:** Swati
* **Pada:** 2nd Pada

### **Sun**
* **Sign:** Taurus
* **Nakshatra:** Rohini
* **Pada:** 4th Pada

### **Moon**
* **Sign:** Aquarius
* **Nakshatra:** Purva Bhadrapada
* **Pada:** 1st Pada
"""


def test_markdown_sections_are_independent():
    valid, errors = validate_interpretation(ANSWER, CONTEXT)
    assert valid, errors


def test_wrong_ascendant_sign_is_blocked():
    answer = ANSWER.replace("Sign:** Libra", "Sign:** Virgo")
    valid, errors = validate_interpretation(answer, CONTEXT)
    assert not valid, errors


def test_wrong_sun_sign_is_blocked():
    answer = ANSWER.replace("Sign:** Taurus", "Sign:** Gemini")
    valid, errors = validate_interpretation(answer, CONTEXT)
    assert not valid, errors


def test_wrong_moon_sign_is_blocked():
    answer = ANSWER.replace("Sign:** Aquarius", "Sign:** Pisces")
    valid, errors = validate_interpretation(answer, CONTEXT)
    assert not valid, errors
