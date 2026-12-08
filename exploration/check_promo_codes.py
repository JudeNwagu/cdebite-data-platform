from pathlib import Path

import pandas as pd

# Read every daily events file and count how each promo code is written
event_files = sorted(Path("data/app_events").rglob("*.parquet"))
events = pd.concat([pd.read_parquet(file) for file in event_files], ignore_index=True)

print(events["promo_code"].value_counts(dropna=False))