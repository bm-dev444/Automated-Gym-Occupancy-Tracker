import os
import logging
import pandas as pd
import matplotlib.pyplot as plt

# --- CONFIGURATION ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_DIR, "occupancy_log.csv")
TIMEZONE = "America/New_York"

# --- LOGGING ---
LOG_FILE = os.path.join(BASE_DIR, "analyze.log")
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

def load_data(csv_path=CSV_FILE):
    """
    Load CSV, convert timezones, and add 'day_name' for cleaner analysis.
    """
    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        logger.error(f"CSV not found: {csv_path}")
        return pd.DataFrame()
    except Exception as e:
        logger.error(f"Error reading CSV: {e}")
        return pd.DataFrame()

    # Timezone conversion: Treat the UTC timestamps as UTC, then convert to ET
    df["ts_utc"] = pd.to_datetime(df["ts_utc"], utc=True)
    df["local_time"] = df["ts_utc"].dt.tz_convert(TIMEZONE)
    
    # Feature Engineering: Add Day Name (Mon, Tue, etc.) and Hour
    df["day_name"] = df["local_time"].dt.day_name()
    df["hour"] = df["local_time"].dt.hour
    
    # Data Cleaning: Ensure 'current' column is numeric, drop rows where it isn't
    df["current"] = pd.to_numeric(df["current"], errors="coerce")
    df = df.dropna(subset=["current"])
    
    return df.sort_values("local_time").reset_index(drop=True)

def get_weekly_profile(df, facility_name, day_name=None):
    """
    Calculates average occupancy by hour.
    If day_name is provided (e.g., 'Monday'), it filters for that day only.
    Uses a trimmed mean (drops lowest/highest 10%) to reduce outlier influence.
    """
    sub = df[df["facility"] == facility_name]

    if day_name:
        sub = sub[sub["day_name"] == day_name]

    if sub.empty:
        return None

    def trimmed_mean(series, trim=0.10):
        s = series.sort_values()
        n = len(s)
        k = int(trim * n)

        # If too few samples to trim safely, fall back to normal mean
        if n < 10 or (n - 2 * k) <= 0:
            return s.mean()

        return s.iloc[k : n - k].mean()

    profile = (
        sub.groupby("hour")["current"]
           .apply(trimmed_mean)
           .reset_index()
           .sort_values("hour")
    )

    return profile

def plot_profile(profile, facility_name, day_label):
    """Generates the 'Google Maps' style histogram."""
    plt.figure(figsize=(10, 6))
    
    # Plot line and fill under it for that 'density' look
    plt.plot(profile["hour"], profile["current"], marker="o", color="#0072CE", linewidth=2)
    plt.fill_between(profile["hour"], profile["current"], color="#0072CE", alpha=0.1)
    
    plt.title(f"{facility_name}: Average Occupancy ({day_label})")
    plt.xlabel("Hour of Day (ET)")
    plt.ylabel("Avg People")
    plt.grid(True, which='both', linestyle='--', linewidth=0.5)
    plt.xticks(range(0, 24)) # Show all hours
    
    safe_fac = facility_name.replace(' ', '_').replace('/', '-')
    out_name = os.path.join(BASE_DIR, f"{safe_fac}_{day_label}_profile.png")

    plt.savefig(out_name)
    plt.close() # Close memory to save RAM
    logger.info(f"Saved plot: {out_name}")

def main():
    logger.info("Starting analysis...")
    df = load_data()
    
    if df.empty:
        return

    facilities = df["facility"].unique()
    logger.info(f"Found data for: {facilities}")

    for fac in facilities:
        logger.info(f"Processing: {fac}")
        
        # 1. Generate an "All Time" average (General Trend)
        all_prof = get_weekly_profile(df, fac)
        if all_prof is not None:
            plot_profile(all_prof, fac, "All_Days_Avg")

        # 2. Generate a specific profile for each day present in the data
        available_days = df[df["facility"] == fac]["day_name"].unique()
        
        for day in available_days:
            day_prof = get_weekly_profile(df, fac, day_name=day)
            if day_prof is not None:
                plot_profile(day_prof, fac, day)

    logger.info("Analysis complete.")

if __name__ == "__main__":
    main()