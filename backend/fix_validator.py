from pathlib import Path

path = Path("app/interpretation_validator.py")
source = path.read_text(encoding="utf-8")

start = source.find("def _validate_planet_nakshatra_pada(")

if start == -1:
    raise SystemExit("ERROR: Validator function not found. No changes made.")

replacement = r'''
def _validate_planet_nakshatra_pada(
    answer: str,
    planets: dict[str, Any],
) -> list[str]:
    errors = []

    sentences = re.split(r"[.!?\n;]+", answer)

    for planet, names in PLANET_NAMES.items():
        position = planets.get(planet)

        if not isinstance(position, dict):
            continue

        expected_nakshatra = position.get("nakshatra")
        expected_pada = position.get("pada")

        if not isinstance(expected_nakshatra, str):
            continue

        for sentence in sentences:
            if not any(
                re.search(
                    r"(?<!\w)" + re.escape(name) + r"(?!\w)",
                    sentence,
                    re.IGNORECASE,
                )
                for name in names
            ):
                continue

            nak_match = re.search(
                r"(?:is\s+in|in)\s+(.+?)\s+(?:nakshatra|नक्षत्र)",
                sentence,
                re.IGNORECASE,
            )

            if nak_match:
                claimed = nak_match.group(1).strip().rstrip(",:")

                if claimed.casefold() != expected_nakshatra.casefold():
                    errors.append(
                        f"{planet}: incorrect Nakshatra "
                        f"'{claimed}', expected '{expected_nakshatra}'."
                    )

            pada_match = re.search(
                r"(?:pada|paada|पाद)\s*[:\-]?\s*(\d+)",
                sentence,
                re.IGNORECASE,
            )

            if pada_match and expected_pada is not None:
                claimed_pada = int(pada_match.group(1))

                if claimed_pada != int(expected_pada):
                    errors.append(
                        f"{planet}: incorrect Pada "
                        f"{claimed_pada}, expected {expected_pada}."
                    )

    return errors
'''

path.write_text(source[:start] + replacement.strip() + "\n", encoding="utf-8")

print("Validator function replaced successfully.")