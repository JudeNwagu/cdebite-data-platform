"""Explicit PyArrow schemas for CDEBite source datasets."""

import pyarrow as pa


# Shared source data types
UUID_TYPE = pa.string()
TIMESTAMP_TYPE = pa.timestamp("us", tz="UTC")
MONEY_TYPE = pa.decimal128(10, 2)
COORDINATE_TYPE = pa.decimal128(9, 6)


# Restaurants
RESTAURANTS_SCHEMA = pa.schema([
    pa.field("restaurant_id", UUID_TYPE, nullable=False),
    pa.field("restaurant_name", pa.string(), nullable=False),
    pa.field("cuisine_type", pa.string(), nullable=False),
    pa.field("city", pa.string(), nullable=False),
    pa.field("street_address", pa.string(), nullable=False),
    pa.field("latitude", COORDINATE_TYPE),
    pa.field("longitude", COORDINATE_TYPE),
    pa.field("avg_prep_time_mins", pa.int32()),
    pa.field("is_active", pa.bool_(), nullable=False),
    pa.field("created_at", TIMESTAMP_TYPE, nullable=False),
    pa.field("updated_at", TIMESTAMP_TYPE, nullable=False),
])


# Users
USERS_SCHEMA = pa.schema([
    pa.field("user_id", UUID_TYPE, nullable=False),
    pa.field("full_name", pa.string(), nullable=False),
    pa.field("email", pa.string(), nullable=False),
    pa.field("phone_number", pa.string()),
    pa.field("city", pa.string(), nullable=False),
    pa.field("signup_at", TIMESTAMP_TYPE, nullable=False),
    pa.field("account_status", pa.string(), nullable=False),
    pa.field("updated_at", TIMESTAMP_TYPE, nullable=False),
])


# Couriers
COURIERS_SCHEMA = pa.schema([
    pa.field("courier_id", UUID_TYPE, nullable=False),
    pa.field("full_name", pa.string(), nullable=False),
    pa.field("phone_number", pa.string()),
    pa.field("city", pa.string(), nullable=False),
    pa.field("vehicle_type", pa.string(), nullable=False),
    pa.field("created_at", TIMESTAMP_TYPE, nullable=False),
])


# Orders
ORDERS_SCHEMA = pa.schema([
    pa.field("order_id", UUID_TYPE, nullable=False),
    pa.field("user_id", UUID_TYPE, nullable=False),
    pa.field("restaurant_id", UUID_TYPE, nullable=False),
    pa.field("delivery_latitude", COORDINATE_TYPE),
    pa.field("delivery_longitude", COORDINATE_TYPE),
    pa.field("courier_id", UUID_TYPE),
    pa.field("promo_code", pa.string()),
    pa.field("order_status", pa.string(), nullable=False),
    pa.field("subtotal_amount", MONEY_TYPE, nullable=False),
    pa.field("delivery_fee", MONEY_TYPE, nullable=False),
    pa.field("discount_amount", MONEY_TYPE, nullable=False),
    pa.field("total_amount", MONEY_TYPE, nullable=False),
    pa.field("placed_at", TIMESTAMP_TYPE, nullable=False),
    pa.field("preparing_at", TIMESTAMP_TYPE),
    pa.field("picked_up_at", TIMESTAMP_TYPE),
    pa.field("delivered_at", TIMESTAMP_TYPE),
    pa.field("cancelled_at", TIMESTAMP_TYPE),
    pa.field("updated_at", TIMESTAMP_TYPE, nullable=False),
])


# Order items
ORDER_ITEMS_SCHEMA = pa.schema([
    pa.field("order_item_id", UUID_TYPE, nullable=False),
    pa.field("order_id", UUID_TYPE, nullable=False),
    pa.field("item_name", pa.string(), nullable=False),
    pa.field("item_category", pa.string()),
    pa.field("quantity", pa.int32(), nullable=False),
    pa.field("unit_price", MONEY_TYPE, nullable=False),
    pa.field("line_total", MONEY_TYPE, nullable=False),
    pa.field("created_at", TIMESTAMP_TYPE, nullable=False),
])


# Payments
PAYMENTS_SCHEMA = pa.schema([
    pa.field("payment_id", UUID_TYPE, nullable=False),
    pa.field("order_id", UUID_TYPE, nullable=False),
    pa.field("payment_method", pa.string(), nullable=False),
    pa.field("payment_status", pa.string(), nullable=False),
    pa.field("amount", MONEY_TYPE, nullable=False),
    pa.field("currency", pa.string(), nullable=False),
    pa.field("provider_txn_ref", pa.string()),
    pa.field("attempt_number", pa.int32(), nullable=False),
    pa.field("created_at", TIMESTAMP_TYPE, nullable=False),
    pa.field("updated_at", TIMESTAMP_TYPE, nullable=False),
])


# Metadata appended during ingestion
INGESTION_METADATA_FIELDS = [
    pa.field("_ingested_at", TIMESTAMP_TYPE, nullable=False),
    pa.field("_source_system", pa.string(), nullable=False),
    pa.field("_source_entity", pa.string(), nullable=False),
    pa.field("_batch_id", pa.string(), nullable=False),
    pa.field("_source_file", pa.string()),
]


# Central registry of PostgreSQL source schemas
POSTGRES_SCHEMAS = {
    "restaurants": RESTAURANTS_SCHEMA,
    "users": USERS_SCHEMA,
    "couriers": COURIERS_SCHEMA,
    "orders": ORDERS_SCHEMA,
    "order_items": ORDER_ITEMS_SCHEMA,
    "payments": PAYMENTS_SCHEMA,
}


# Business identifiers for data quality validation
POSTGRES_BUSINESS_KEYS = {
    "restaurants": "restaurant_id",
    "users": "user_id",
    "couriers": "courier_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id",
}


# Google Sheets source schemas

REFUNDS_SCHEMA = pa.schema([
    pa.field("ticket_id", pa.string()),
    pa.field("order_id", pa.string()),
    pa.field("reason", pa.string()),
    pa.field("refund_amount", pa.float64()),
    pa.field("status", pa.string()),
    pa.field("created_at", pa.float64()),
])


COMMISSION_CONTRACTS_SCHEMA = pa.schema([
    pa.field("contract_id", pa.string()),
    pa.field("restaurant_id", pa.string()),
    pa.field("restaurant_name", pa.string()),
    pa.field("commission_pct", pa.float64()),
    pa.field("onboarding_fee", pa.int64()),
    pa.field("effective_from", pa.int64()),
    pa.field("effective_to", pa.int64()),
])


MARKETING_SCHEMA = pa.schema([
    pa.field("campaign_promo_id", pa.string()),
    pa.field("campaign_name", pa.string()),
    pa.field("promo_code", pa.string()),
    pa.field("discount_type", pa.string()),
    pa.field("discount_value", pa.int64()),
    pa.field("min_order_subtotal", pa.int64()),
    pa.field("start_date", pa.int64()),
    pa.field("end_date", pa.int64()),
    pa.field("target_city", pa.string()),
])


COURIER_SHIFTS_SCHEMA = pa.schema([
    pa.field("shift_id", pa.string()),
    pa.field("courier_id", pa.string()),
    pa.field("city", pa.string()),
    pa.field("vehicle_type", pa.string()),
    pa.field("shift_start_ts", pa.float64()),
    pa.field("shift_end_ts", pa.float64()),
    pa.field("base_hourly_rate", pa.int64()),
    pa.field("peak_bonus_per_order", pa.float64()),
])


GOOGLE_SHEETS_SCHEMAS = {
    "refunds": REFUNDS_SCHEMA,
    "commission_contracts": COMMISSION_CONTRACTS_SCHEMA,
    "marketing": MARKETING_SCHEMA,
    "courier_shifts": COURIER_SHIFTS_SCHEMA,
}


GOOGLE_SHEETS_BUSINESS_KEYS = {
    "refunds": "ticket_id",
    "commission_contracts": "contract_id",
    "marketing": "campaign_promo_id",
    "courier_shifts": "shift_id",
}
