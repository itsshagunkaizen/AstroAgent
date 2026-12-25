
import json


def compact_period(period):
    if not isinstance(period, dict):
        return period

    excluded = {
        "antardashas",
        "pratyantardashas",
        "first_antardasha",
    }

    return {
        key: value
        for key, value in period.items()
        if key not in excluded
    }


def compact_chart_context(context):
    if context is None:
        return None

    result = dict(context)

    period_keys = (
        "birth_mahadasha",
        "current_mahadasha",
        "first_antardasha",
        "birth_antardasha",
        "current_antardasha",
    )

    for key in period_keys:
        if key in result:
            result[key] = compact_period(result[key])

    timeline = context.get("vimshottari_mahadasha")

    if isinstance(timeline, dict):
        compact_timeline = {
            key: value
            for key, value in timeline.items()
            if key not in {"periods", "birth_mahadasha"}
        }

        compact_timeline["periods"] = [
            compact_period(period)
            for period in timeline.get("periods", [])
        ]

        if "birth_mahadasha" in timeline:
            compact_timeline["birth_mahadasha"] = compact_period(
                timeline["birth_mahadasha"]
            )

        result["vimshottari_mahadasha"] = compact_timeline

    for key in ("birth_mahadasha", "current_mahadasha"):
        original = context.get(key)

        if isinstance(original, dict):
            result[key]["antardashas"] = [
                compact_period(period)
                for period in original.get("antardashas", [])
            ]

    for key in ("birth_antardasha", "current_antardasha"):
        original = context.get(key)

        if isinstance(original, dict):
            result[key]["pratyantardashas"] = [
                compact_period(period)
                for period in original.get("pratyantardashas", [])
            ]

    return result


def context_size(context):
    return len(json.dumps(context, ensure_ascii=False))


import re
from app.dasha_retrieval import get_dasha_at


def extract_requested_dates(question):
    dates = []

    for match in re.finditer(
        r"\b(?:19|20|21)\d{2}-\d{2}-\d{2}\b",
        question,
    ):
        dates.append(match.group())

    remaining = re.sub(
        r"\b(?:19|20|21)\d{2}-\d{2}-\d{2}\b",
        "",
        question,
    )

    for year in re.findall(
        r"\b(?:19|20|21)\d{2}\b",
        remaining,
    ):
        dates.extend([
            f"{year}-01-01",
            f"{year}-07-01",
            f"{year}-12-31",
        ])

    return list(dict.fromkeys(dates))[:12]


def build_question_context(context, question, history=None):
    if context is None:
        return None

    result = compact_chart_context(context)

    if context.get("chart_status") != "calculated":
        return result

    dates = extract_requested_dates(question)
    source = "current_question"

    # Recover dates for short conversational follow-ups.
    if not dates and len(question.split()) <= 8:
        for item in reversed((history or [])[-6:]):
            if item.get("role") == "user":
                dates = extract_requested_dates(
                    item.get("content", "")
                )
                if dates:
                    source = "previous_user_message"
                    break

    if dates:
        selected = []

        for at in dates:
            try:
                selected.append(
                    get_dasha_at(context, at)
                )
            except ValueError:
                selected.append({
                    "at": at,
                    "status": "invalid_date",
                })

        result["requested_dasha_periods"] = selected
        result["requested_date_source"] = source
        result["requested_date_note"] = (
            "Explicit dates use local midnight. "
            "Year-only requests contain January, July "
            "and December snapshots, not a complete "
            "yearly timeline. Do not infer missing transitions."
        )

    return result


def build_inference_context(context, question, history=None):
    """Create a smaller inference payload without modifying chart data."""
    selected = build_question_context(context, question, history)

    if not isinstance(selected, dict):
        return selected

    if selected.get("chart_status") != "calculated":
        return selected

    result = {}

    for key in (
        "chart_status",
        "calculation_datetime",
        "birth_details",
        "birth_chart",
        "current_mahadasha",
        "current_antardasha",
        "current_pratyantardasha",
        "requested_dasha_periods",
        "requested_date_source",
        "requested_date_note",
    ):
        if key in selected:
            result[key] = selected[key]

    for key in (
        "current_mahadasha",
        "current_antardasha",
        "current_pratyantardasha",
    ):
        if key in result:
            result[key] = compact_period(result[key])

    q = question.casefold()

    if re.search(
        r"birth|janam|janm|past|previous|first|childhood",
        q,
    ):
        for key in (
            "birth_mahadasha",
            "first_antardasha",
            "birth_antardasha",
            "birth_pratyantardasha",
        ):
            if key in selected:
                result[key] = compact_period(selected[key])

    if re.search(
        r"dasha|period|timeline|future|when|kab|kb|year",
        q,
    ):
        timeline = selected.get("vimshottari_mahadasha")

        if isinstance(timeline, dict):
            result["vimshottari_mahadasha"] = timeline

    if re.search(
        r"transit|gochar|gochar|current planet|planetary movement",
        q,
    ):
        if "current_transits" in selected:
            result["current_transits"] = selected["current_transits"]

    module_patterns = {
        "divisional": r"divisional|varga|navamsa|dashamsa|\bd\s*\d+",
        "kp": r"\bkp\b|krishnamurti",
        "numerology": r"numerology|ank jyotish",
        "tarot": r"tarot|cards",
        "yoga": r"yoga|yog",
        "ashtakavarga": r"ashtakavarga",
    }

    for key, value in selected.items():
        for module, pattern in module_patterns.items():
            if module in key.casefold() and re.search(pattern, q):
                result[key] = value

    return result


# Phase 6H: natural-language timeline integration.

from app.date_parser import parse_date_request, reference_date
from app.dasha_retrieval import get_dasha_range
from datetime import date

_legacy_inference_context = build_inference_context


def build_inference_context(context, question, history=None):

    result = _legacy_inference_context(
        context, question, history
    )

    if not isinstance(result, dict):
        return result

    if result.get("chart_status") != "calculated":
        return result

    reference = reference_date(context)

    parsed = parse_date_request(question, reference)
    source = "current_question"

    if parsed is None and re.fullmatch(
        r"(?:and\s+)?(?:career|education|marriage|"
        r"finance|health|business|job|spirituality)"
        r"(?:\s+(?:ka|ki|ke|batao|btao|analysis))*[?.! ]*",
        question.strip(),
        re.IGNORECASE,
    ):
        for item in reversed((history or [])[-6:]):
            if item.get("role") == "user":
                parsed = parse_date_request(
                    item.get("content", ""), reference
                )

                if parsed is not None:
                    source = "previous_user_message"

                break

    if parsed is None:
        return result

    for key in (
        "requested_dasha_periods",
        "requested_date_note",
        "vimshottari_mahadasha",
    ):
        result.pop(key, None)

    result["requested_date_source"] = source
    result["requested_date_request"] = parsed

    if parsed["status"] != "parsed":
        result["requested_date_note"] = (
            "Invalid date request. Ask for clarification. "
            "Do not invent dates or periods."
        )
        return result

    if parsed["kind"] == "date":
        result["requested_dasha_periods"] = [
            get_dasha_at(context, parsed["start"])
        ]

        result["requested_date_note"] = (
            "Exact active periods at local midnight."
        )

        return result

    days = (
        date.fromisoformat(parsed["end_exclusive"])
        - date.fromisoformat(parsed["start"])
    ).days

    if days <= 366:
        level = "pratyantardasha"
    elif days <= 3653:
        level = "antardasha"
    else:
        level = "mahadasha"

    requested = question.casefold()

    if "pratyantardasha" in requested:
        level = "pratyantardasha"
    elif "antardasha" in requested:
        level = "antardasha"
    elif "mahadasha" in requested:
        level = "mahadasha"

    timeline = get_dasha_range(
        context,
        parsed["start"],
        parsed["end_exclusive"],
        level=level,
    )

    if timeline["period_count"] > 40:
        result["requested_dasha_timeline"] = {
            "status": "range_too_large_for_inference",
            "level": level,
            "period_count": timeline["period_count"],
            "note": (
                "Ask for a shorter date range or a "
                "coarser Dasha level. Do not invent transitions."
            ),
        }
    else:
        result["requested_dasha_timeline"] = timeline

    result["requested_date_note"] = (
        "Use the supplied requested timeline, not current "
        "periods, for date-specific interpretations. "
        "Coverage boundaries are start-inclusive and "
        "end-exclusive. Do not invent missing periods."
    )

    return result



# Phase 7B: automatic Varga intelligence.

from app.varga_intelligence import build_selected_vargas

_phase7_previous_context_builder = build_inference_context


def build_inference_context(context, question, history=None):

    result = _phase7_previous_context_builder(
        context, question, history
    )

    if not isinstance(result, dict):
        return result

    selected = build_selected_vargas(context, question)

    if selected is not None:
        result["selected_divisional_charts"] = selected

    return result
