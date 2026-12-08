from pathlib import Path

import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)


def load_all_days(folder):
    """Read every daily parquet file and note which day folder it came from."""
    frames = []
    for file_path in sorted(Path(folder).rglob("*.parquet")):
        day_data = pd.read_parquet(file_path)
        day_data["source_day"] = file_path.parent.name  # for example "day=01"
        frames.append(day_data)
    return pd.concat(frames, ignore_index=True)


def show_events_summary():
    events = load_all_days("data/app_events")
    print("===== APP EVENTS, ALL DAYS =====")
    print("Total rows:", len(events))
    print("Duplicate event_id values:", events["event_id"].duplicated().sum())

    print()
    print("event_name values:")
    print(events["event_name"].value_counts(dropna=False))
    print()
    print("city values:")
    print(events["city"].value_counts(dropna=False))

    # Does the timestamp's day match the folder it was stored in?
    day_from_timestamp = events["event_timestamp"].dt.strftime("day=%d")
    print()
    print("Rows stored in the wrong day folder:", (day_from_timestamp != events["source_day"]).sum())

    # How long after the event was it ingested?
    delay = events["ingested_at"] - events["event_timestamp"]
    print("Longest ingestion delay:", delay.max())
    print("Rows ingested more than 1 hour late:", (delay > pd.Timedelta(hours=1)).sum())

    print()
    print("order_id present by event_name:")
    print(events.groupby("event_name")["order_id"].count())


def show_gps_summary():
    pings = load_all_days("data/driver_gps_pings")
    print()
    print("===== GPS PINGS, ALL DAYS =====")
    print("Total rows:", len(pings))
    print("Duplicate ping_id values:", pings["ping_id"].duplicated().sum())

    # Compare: duplicates by ping_id only, versus exact copies of the whole row
    columns_without_day = [column for column in pings.columns if column != "source_day"]
    print("Exact duplicate rows (every column the same):", pings.duplicated(subset=columns_without_day).sum())

    print()
    print("A few duplicated pings, side by side:")
    duplicated_pings = pings[pings["ping_id"].duplicated(keep=False)]
    print(duplicated_pings.sort_values("ping_id").head(6))

    delay = pings["received_at"] - pings["ping_timestamp"]
    print()
    print("Longest delay before a ping was received:", delay.max())
    print("Pings received more than 1 hour late:", (delay > pd.Timedelta(hours=1)).sum())

    print()
    print("Numeric columns, min and max:")
    print(pings[["latitude", "longitude", "speed_kmh", "accuracy_m", "battery_pct"]].describe().loc[["min", "max"]])


show_events_summary()
show_gps_summary()