import csv
import os
import re
import time
import logging
from datetime import datetime, timezone
import requests
from bs4 import BeautifulSoup

# --- CONFIGURATION ---
# IMPORTANT: Set this to absolute path on device before deploying.
# Example: "/home/brian/gym-tracker/occupancy_log.csv"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_DIR, "occupancy_log.csv")
LOG_FILE = os.path.join(BASE_DIR, "collector.log")

URL = "https://umbrec.connect.umb.edu/FacilityOccupancy"

HEADERS = {
    "User-Agent": "UMB-Gym-Occupancy-Student-Project (+contact: brian.marinruiz001@umb.edu)"
}

# --- LOGGING ---
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

def fetch_page(retries=3):
    """Download the occupancy page HTML with retry and backoff."""
    for attempt in range(retries):
        try:
            resp = requests.get(URL, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            return resp.text
        except requests.RequestException as e:
            if attempt < retries - 1:
                wait = 2 ** attempt
                logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {wait}s...")
                time.sleep(wait)
            else:
                logger.error(f"All {retries} attempts failed: {e}")
                return None

def parse_facilities(html):
    """Parses HTML for facility names, current, and max occupancy."""
    if not html:
        return []
        
    soup = BeautifulSoup(html, "html.parser")
    data = []

    # Iterate through headers (h2/h3) to find facility cards
    for header in soup.find_all(["h2", "h3"]):
        facility_name = header.get_text(strip=True)
        # Filter out headers that aren't facilities
        if not facility_name or "Facility Occupancy" in facility_name:
            continue

        nearby_text = " ".join(t for t in header.find_all_next(string=True, limit=60))

        # Regex to find "Max Occupancy: X" and "Current Occupancy Y"
        max_match = re.search(r"Max\s+Occupancy:\s*(\d+)", nearby_text, re.I)
        cur_match = re.search(r"Current\s+Occupancy\s*([0-9]+)", nearby_text, re.I)

        if cur_match:
            data.append({
                "facility": facility_name,
                "current": int(cur_match.group(1)),
                "max_capacity": int(max_match.group(1)) if max_match else None,
            })

    # Deduplicate entries (handling potential duplicate cards on mobile views)
    deduped = {row["facility"]: row for row in data}
    return list(deduped.values())

def timestamp_now_utc():
    """Returns current UTC timestamp in ISO format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

def append_csv(rows, csv_path=CSV_FILE):
    """Appends data to CSV, creating headers if the file is new."""
    file_exists = os.path.isfile(csv_path)

    directory = os.path.dirname(csv_path)
    if directory and not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)

    with open(csv_path, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        if not file_exists:
            writer.writerow(["ts_utc", "facility", "current", "max_capacity"])

        ts = timestamp_now_utc()
        for r in rows:
            writer.writerow([
                ts,
                r["facility"],
                r["current"],
                r["max_capacity"] if r["max_capacity"] is not None else ""
            ])

def main():
    logger.info("Starting collection job...")

    html = fetch_page()

    if html:
        facilities = parse_facilities(html)
        if facilities:
            append_csv(facilities)
            logger.info(f"Logged {len(facilities)} facilities to {CSV_FILE}.")
        else:
            logger.warning("HTML fetched but no facilities parsed. Check website layout.")
    else:
        logger.error("Could not fetch HTML.")

if __name__ == "__main__":
    main()