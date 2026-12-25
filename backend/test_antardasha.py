
from datetime import datetime

from app.astrology.antardasha import calculate_antardashas


def main():
    periods = calculate_antardashas(
        mahadasha_lord="Jupiter",
        mahadasha_start="2020-02-16T08:38:41+05:30",
        mahadasha_duration_years=16,
    )

    expected_lords = [
        "Jupiter",
        "Saturn",
        "Mercury",
        "Ketu",
        "Venus",
        "Sun",
        "Moon",
        "Mars",
        "Rahu",
    ]

    actual_lords = [
        period["antardasha_lord"]
        for period in periods
    ]

    assert actual_lords == expected_lords, actual_lords
    assert len(periods) == 9

    for current, following in zip(periods, periods[1:]):
        current_end = datetime.fromisoformat(current["end"])
        following_start = datetime.fromisoformat(following["start"])

        assert current_end == following_start, (
            f"Boundary mismatch: {current['antardasha_lord']} -> "
            f"{following['antardasha_lord']}"
        )

    assert all(period["duration_years"] > 0 for period in periods)


    total_duration = sum(
        period["duration_years"]
        for period in periods
    )

    assert abs(total_duration - 16.0) < 1e-9, (
        f"Antardasha durations total {total_duration}, expected 16.0"
    )

    print("PASS: Antardasha durations sum to 16 years")


    print("PASS: Antardasha sequence")
    print("PASS: Nine periods generated")
    print("PASS: Period boundaries")
    print("PASS: All durations are positive")
    print("\nAntardasha timeline:")

    for period in periods:
        print(
            period["antardasha_lord"],
            "| Start:", period["start"],
            "| End:", period["end"],
            "| Duration (years):", round(period["duration_years"], 4),
        )



def test_saturn_antardasha_sequence():
    periods = calculate_antardashas(
        mahadasha_lord="Saturn",
        mahadasha_start="2020-02-16T08:38:41+05:30",
        mahadasha_duration_years=19,
    )

    expected_lords = [
        "Saturn",
        "Mercury",
        "Ketu",
        "Venus",
        "Sun",
        "Moon",
        "Mars",
        "Rahu",
        "Jupiter",
    ]

    actual_lords = [
        period["antardasha_lord"]
        for period in periods
    ]

    assert actual_lords == expected_lords, actual_lords
    assert abs(
        sum(period["duration_years"] for period in periods) - 19.0
    ) < 1e-9

    print("PASS: Saturn Mahadasha Antardasha sequence")
    print("PASS: Saturn Antardasha durations sum to 19 years")



if __name__ == "__main__":
    test_saturn_antardasha_sequence()
    main()


def test_pratyantardasha_sequence_covers_antardasha():
    from datetime import datetime
    from app.astrology.antardasha import calculate_pratyantardashas

    periods = calculate_pratyantardashas(
        mahadasha_lord="Jupiter", antardasha_lord="Saturn",
        antardasha_start="2020-01-01T00:00:00+05:30", antardasha_duration_years=2.5333333333,
    )
    assert len(periods) == 9
    assert periods[0]["pratyantardasha_lord"] == "Saturn"
    assert periods[0]["start"] == "2020-01-01T00:00:00+05:30"
    assert periods[-1]["end"] > periods[0]["start"]
    assert all(datetime.fromisoformat(a["end"]) == datetime.fromisoformat(b["start"]) for a, b in zip(periods, periods[1:]))
