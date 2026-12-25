
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

MONTHS = {}

for number, names in enumerate([
    "january jan janvari",
    "february feb farvari",
    "march mar",
    "april apr",
    "may",
    "june jun",
    "july jul",
    "august aug",
    "september sept sep",
    "october oct",
    "november nov",
    "december dec",
], 1):
    for name in names.split():
        MONTHS[name] = number

MONTH_PATTERN = "(?:" + "|".join(
    sorted(MONTHS, key=len, reverse=True)
) + ")"

YEAR = r"(?:19|20|21)\d{2}"

DATE_TOKEN = (
    rf"(?:{YEAR}-\d{{2}}-\d{{2}}"
    rf"|\d{{1,2}}\s+{MONTH_PATTERN}(?:\s+{YEAR})?"
    rf"|{MONTH_PATTERN}\s+{YEAR}"
    rf"|{YEAR}|today|aaj)"
)

RANGE_PATTERN = (
    rf"(?<!\w)({DATE_TOKEN})"
    rf"\s*(?:to|through|until|se|[-–—])\s*"
    rf"({DATE_TOKEN})(?!\w)"
    rf"(?:\s+tak)?"
)


def next_month(day):
    if day.month == 12:
        return date(day.year + 1, 1, 1)

    return date(day.year, day.month + 1, 1)


def parse_token(token, reference, forward=False):
    token = token.casefold().strip()

    if token in ("today", "aaj"):
        return reference, reference + timedelta(days=1)

    if re.fullmatch(YEAR, token):
        year = int(token)
        return date(year, 1, 1), date(year + 1, 1, 1)

    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", token):
        day = date.fromisoformat(token)
        return day, day + timedelta(days=1)

    parts = token.split()

    if len(parts) == 2 and parts[0] in MONTHS:
        day = date(int(parts[1]), MONTHS[parts[0]], 1)
        return day, next_month(day)

    if len(parts) in (2, 3):
        year = int(parts[2]) if len(parts) == 3 else reference.year
        day = date(year, MONTHS[parts[1]], int(parts[0]))

        if len(parts) == 2 and forward and day < reference:
            day = date(year + 1, day.month, day.day)

        return day, day + timedelta(days=1)

    raise ValueError("Unsupported date format.")


def parse_date_request(question, reference):
    text = question.casefold()

    try:
        match = re.search(RANGE_PATTERN, text)

        if match:
            start, _ = parse_token(
                match.group(1), reference
            )

            _, end = parse_token(
                match.group(2), start, forward=True
            )

            if end <= start:
                raise ValueError("Reversed date range.")

            return {
                "status": "parsed",
                "kind": "range",
                "start": start.isoformat(),
                "end_exclusive": end.isoformat(),
                "matched_text": match.group(),
            }

        matches = list(re.finditer(
            rf"(?<!\w){DATE_TOKEN}(?!\w)", text
        ))

        if len(matches) != 1:
            return None

        token = matches[0].group()

        start, end = parse_token(token, reference)

        return {
            "status": "parsed",
            "kind": (
                "date" if (end - start).days == 1
                else "range"
            ),
            "start": start.isoformat(),
            "end_exclusive": end.isoformat(),
            "matched_text": token,
        }

    except (ValueError, KeyError, OverflowError):
        return {
            "status": "invalid_date_request",
            "note": "Ask the user to clarify the requested dates.",
        }


def reference_date(context):
    timezone_name = context.get(
        "birth_details", {}
    ).get("timezone", "UTC")

    zone = ZoneInfo(timezone_name)

    value = context.get("calculation_datetime")

    if value:
        moment = datetime.fromisoformat(value)

        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=zone)

        return moment.astimezone(zone).date()

    return datetime.now(zone).date()
