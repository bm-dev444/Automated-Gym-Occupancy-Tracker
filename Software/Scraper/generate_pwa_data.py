"""
generate_pwa_data.py — Bridge between analyze.py output and the PWA.

Scans for *_profile.png chart files produced by analyze.py,
copies them into the PWA's charts/ directory, and generates
data/facilities.json so the PWA can display them.

Run after analyze.py:
    python generate_pwa_data.py
"""

import glob
import json
import os
import re
import shutil
from datetime import datetime, timezone

# --- CONFIGURATION ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PWA_DIR = os.path.join(os.path.dirname(BASE_DIR), "umb-gym-pwa")
CHARTS_DIR = os.path.join(PWA_DIR, "charts")
DATA_DIR = os.path.join(PWA_DIR, "data")
OUTPUT_JSON = os.path.join(DATA_DIR, "facilities.json")

# Pattern: FacilityName_DayLabel_profile.png (analyze.py output)
PNG_PATTERN = os.path.join(BASE_DIR, "*_profile.png")


def slugify(name):
    """Convert facility name to URL-safe slug."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def parse_chart_filename(filename):
    """
    Extract facility name and day label from a chart filename.
    Example: 'Beacon_Fitness_Center_Monday_profile.png'
             -> ('Beacon Fitness Center', 'Monday')
    """
    base = os.path.basename(filename).replace("_profile.png", "")

    # Known day labels that analyze.py produces
    day_labels = [
        "All_Days_Avg",
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday",
    ]

    for label in day_labels:
        if base.endswith(f"_{label}"):
            facility_part = base[: -(len(label) + 1)]
            facility_name = facility_part.replace("_", " ")
            return facility_name, label

    return None, None


def main():
    os.makedirs(CHARTS_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    png_files = sorted(glob.glob(PNG_PATTERN))

    if not png_files:
        print(f"No *_profile.png files found in {BASE_DIR}")
        print("Run analyze.py first to generate charts.")
        return

    # Group charts by facility
    facilities = {}
    for png_path in png_files:
        facility_name, day_label = parse_chart_filename(png_path)
        if not facility_name:
            print(f"Skipping unrecognized file: {os.path.basename(png_path)}")
            continue

        slug = slugify(facility_name)

        if slug not in facilities:
            facilities[slug] = {
                "name": facility_name,
                "slug": slug,
                "charts": {},
            }

        # Copy PNG into PWA charts/ directory
        dest = os.path.join(CHARTS_DIR, os.path.basename(png_path))
        shutil.copy2(png_path, dest)

        # Store relative path (from PWA root)
        facilities[slug]["charts"][day_label] = f"charts/{os.path.basename(png_path)}"

    # Build output JSON
    output = {
        "last_updated_utc": datetime.now(timezone.utc)
                                    .replace(microsecond=0)
                                    .isoformat(),
        "facilities": list(facilities.values()),
    }

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"Generated {OUTPUT_JSON}")
    print(f"  {len(facilities)} facilities, {len(png_files)} charts copied to {CHARTS_DIR}")


if __name__ == "__main__":
    main()
