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

## Supabase Postgres (schema: cde_capstone_project)
| Table | Rows |
|---|---|
| users | 2,000 |
| restaurants | 120 |
| couriers | 150 |
| orders | 15,500 |
| order_items | 38,754 |
| payments | 17,327 |

- Tables live in schema cde_capstone_project (not public)
- Reconciliation: orders (15,500) matches order_placed events in S3 (15,500)
- Payments has 1,827 more rows than orders (suspected retries via attempt_number, to verify)

### Postgres findings (round 1)
- All primary keys unique; types are proper (uuid, timestamptz, numeric)
- Emails, cities, statuses: no casing, spacing, or invalid-value problems found (snapshot)
- orders has extra columns not in the brief: delivery_latitude, delivery_longitude
- Payments: 13,673 orders with 1 attempt, 1,827 with 2; 0 orders without payment
- Counts fit: succeeded 14,402 = orders 15,500 - cancelled 1,098 (to verify in Query F)
- 2,000 orders in placed / preparing / picked_up status (check dates in Query C)
- updated_at exists on orders, payments, users, restaurants; not on order_items, couriers


### Postgres findings (round 2)
- Status vs timestamps consistent; no out-of-order timestamps
- total = subtotal + delivery_fee - discount for all orders; subtotal = sum(order_items.line_total) for all orders
- 4,283 orders use a promo code; discount exists if promo exists
- Every non-cancelled order has exactly 1 succeeded payment; cancelled orders have 0
- Succeeded payment amount = order total_amount for all rows
- 2,000 orders (placed 437, preparing 744, picked_up 819) never reached delivered/cancelled spread across the whole month
- In-progress orders still have a succeeded payment
- Time zones: DBeaver displays +01:00 (local); data is UTC; model everything in UTC
- Decision needed: revenue recognized at payment or at delivery (proposal: delivered only)

### Postgres findings (round 3)
- Orders without a successful payment = exactly the 1,098 cancelled orders
- All foreign keys valid (users, restaurants, couriers)
- 437 orders have no courier; same count as orders in placed status (courier probably assigned at preparing; verify)
- PROMO CODES: 5 codes each in 2 spellings (upper and lower case), 4,283 orders total.
  Cleaning rule: upper(trim(promo_code)) in staging
- Everything else in Postgres is clean (emails, cities, statuses, amounts)

### Promo rules: sheet vs actual orders
- All 5 codes behave alike: discount about 0.9 to 7.00, average about 10.4% of subtotal
- Sheet says 15% (WELCOME15, LUNCH10, WEEKEND5) or fixed 5 (SAVE20, VIP25): neither matches
- 125 promo orders have subtotal below the sheet's minimum of 12
- City-targeted codes (SAVE20, WEEKEND5: Lisbon; LUNCH10: Coimbra) are used in all 4 cities (by customer city)
- Decision: promo cost = orders.discount_amount; the sheet is used for code list, dates, intended rules
- Presentation insight: promo rules in the tracker are not enforced