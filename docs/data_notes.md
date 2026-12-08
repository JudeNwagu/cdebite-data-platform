## S3 Parquet (bucket: cde-capstone-project, prefix: cdebite/)
- app_events and driver_gps_pings: 31 files each (Oct 2026 only), one file per day
- Layout: <entity>/year=2026/month=10/day=NN/part-000.snappy.parquet
- year, month, day are NOT columns inside the files (folder names only)
- Total size: events 6.4 MiB, GPS 7.1 MiB

### app_events (77,490 rows)
- No duplicate event_id, no wrong-day files, max ingestion delay 30 seconds
- order_id is filled only on order_placed events
- restaurant_id is empty on app_opened (to confirm)
- event_properties is a JSON string, not a nested struct; cart_value has float noise (63.510000000000005)
- Funnel is nearly flat (about 15,500 of each event); order_placed is 5 higher than app_opened
- city and event_name values are clean

### driver_gps_pings (80,073 rows)
- 832 duplicate ping_id values, none are exact duplicates; they differ in received_at (sample of 3 pairs)
- Max receive delay 12 seconds; numeric columns in plausible ranges
- Dedup rule (proposed): keep earliest received_at per ping_id

### Open questions
- Reconcile 15,500 order_placed events against Postgres orders
- Check sessions with order_placed but no app_opened