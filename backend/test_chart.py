from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.astrology.chart import calculate_birth_chart

chart = calculate_birth_chart(
    local_birth_datetime="2007-06-08T16:08:00+05:30",
    latitude=30.3782,
    longitude=76.7767,
)

print("Settings:", chart["calculation_settings"])
print("Ascendant:", chart["ascendant"])
print("\nPlanet positions:")

for name, position in chart["planets"].items():
    print(
        name,
        "| Sign:", position["sign"],
        "| Nakshatra:", position["nakshatra"],
        "| Pada:", position["pada"],
        "| House:", position["whole_sign_house"],
    )