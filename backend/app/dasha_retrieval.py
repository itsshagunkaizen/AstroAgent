from datetime import datetime
from zoneinfo import ZoneInfo


def resolve_datetime(value, timezone_name="Asia/Kolkata"):
    moment = datetime.fromisoformat(value)

    if moment.tzinfo is None:
        moment = moment.replace(
            tzinfo=ZoneInfo(timezone_name)
        )

    return moment


def active_period(periods, moment):
    for period in periods:
        start = datetime.fromisoformat(period["start"])
        end = datetime.fromisoformat(period["end"])

        if start <= moment < end:
            return period

    return None


def summarize_period(period):
    if period is None:
        return None

    return {
        key: value
        for key, value in period.items()
        if key not in (
            "antardashas",
            "pratyantardashas",
            "first_antardasha",
        )
    }


def get_dasha_at(context, at):
    timezone_name = context.get(
        "birth_details", {}
    ).get("timezone", "UTC")

    moment = resolve_datetime(at, timezone_name)

    timeline = context.get(
        "vimshottari_mahadasha", {}
    ).get("periods", [])

    md = active_period(timeline, moment)

    if md is None:
        return {
            "status": "outside_calculated_timeline",
            "at": moment.isoformat(),
        }

    ad = active_period(
        md.get("antardashas", []), moment
    )

    pd = active_period(
        ad.get("pratyantardashas", []) if ad else [],
        moment,
    )

    md_summary = summarize_period(md)

    if md.get("is_birth_balance"):
        md_summary["start"] = md["original_start"]
        md_summary["duration_years"] = md["full_duration_years"]

    return {
        "status": "calculated",
        "at": moment.isoformat(),
        "mahadasha": md_summary,
        "antardasha": summarize_period(ad),
        "pratyantardasha": summarize_period(pd),
    }


# Phase 6H: exact interval retrieval.

def get_dasha_range(
    context,
    start,
    end,
    level="pratyantardasha",
):
    """
    Retrieve calculated periods overlapping [start, end).
    Preserve original period boundaries and clipped coverage.
    """

    levels = (
        "mahadasha",
        "antardasha",
        "pratyantardasha",
    )

    if level not in levels:
        raise ValueError("Unsupported Dasha level.")

    timezone_name = context.get(
        "birth_details", {}
    ).get("timezone", "UTC")

    lower = resolve_datetime(start, timezone_name)
    upper = resolve_datetime(end, timezone_name)

    if upper <= lower:
        raise ValueError("Range end must be after start.")

    timeline = context.get(
        "vimshottari_mahadasha", {}
    ).get("periods", [])

    rows = []

    def visit(periods, depth, parents, left, right):
        for period in periods:

            period_start = resolve_datetime(
                period["start"], timezone_name
            )

            period_end = resolve_datetime(
                period["end"], timezone_name
            )

            overlap_start = max(left, period_start)
            overlap_end = min(right, period_end)

            if overlap_start >= overlap_end:
                continue

            current_level = levels[depth]

            lord_key = (
                "lord" if depth == 0
                else current_level + "_lord"
            )

            lords = {
                **parents,
                current_level: period.get(lord_key),
            }

            if current_level == level:
                rows.append({
                    **lords,
                    "period_start": period.get(
                        "original_start",
                        period["start"],
                    ),
                    "period_end": period["end"],
                    "coverage_start": overlap_start.isoformat(),
                    "coverage_end": overlap_end.isoformat(),
                })
                continue

            child_key = (
                "antardashas" if depth == 0
                else "pratyantardashas"
            )

            visit(
                period.get(child_key, []),
                depth + 1,
                lords,
                overlap_start,
                overlap_end,
            )

    visit(timeline, 0, {}, lower, upper)

    rows.sort(
        key=lambda row: resolve_datetime(
            row["coverage_start"], timezone_name
        )
    )

    cursor = lower
    gaps = []

    for row in rows:
        left = resolve_datetime(
            row["coverage_start"], timezone_name
        )
        right = resolve_datetime(
            row["coverage_end"], timezone_name
        )

        if left > cursor:
            gaps.append({
                "start": cursor.isoformat(),
                "end": left.isoformat(),
            })

        cursor = max(cursor, right)

    if cursor < upper:
        gaps.append({
            "start": cursor.isoformat(),
            "end": upper.isoformat(),
        })

    if not rows:
        status = "outside_or_missing_calculated_timeline"
    elif gaps:
        status = "partial_coverage"
    else:
        status = "calculated"

    return {
        "status": status,
        "level": level,
        "timezone": timezone_name,
        "requested_start": lower.isoformat(),
        "requested_end_exclusive": upper.isoformat(),
        "period_count": len(rows),
        "periods": rows,
        "coverage_gaps": gaps,
    }
