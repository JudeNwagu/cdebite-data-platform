# Internal stage for raw Parquet files

resource "snowflake_stage_internal" "raw" {
  name     = "CDEBITE_RAW_STAGE"
  database = snowflake_database.cdebite.name
  schema   = snowflake_schema.cdebite["RAW"].name

  comment = "Internal stage for CDEBite raw Parquet loading"

  lifecycle {
    prevent_destroy = true
  }
}


# Reusable Parquet file format

resource "snowflake_file_format_parquet" "raw" {
  name     = "CDEBITE_PARQUET_FORMAT"
  database = snowflake_database.cdebite.name
  schema   = snowflake_schema.cdebite["RAW"].name

  comment     = "Parquet format preserving source logical types"
  compression = "AUTO"

  use_logical_type = "true"
}


# Allow the ingestion service to read and upload staged files

resource "snowflake_grant_privileges_to_account_role" "ingest_stage" {
  account_role_name = snowflake_account_role.pipeline["INGEST"].name
  privileges        = ["READ", "WRITE"]

  on_schema_object {
    object_type = "STAGE"
    object_name = snowflake_stage_internal.raw.fully_qualified_name
  }
}


# Allow ingestion to use the named Parquet file format

resource "snowflake_grant_privileges_to_account_role" "ingest_file_format" {
  account_role_name = snowflake_account_role.pipeline["INGEST"].name
  privileges        = ["USAGE"]

  on_schema_object {
    object_type = "FILE FORMAT"
    object_name = snowflake_file_format_parquet.raw.fully_qualified_name
  }
}


# Allow dbt to read future RAW tables

resource "snowflake_grant_privileges_to_account_role" "transform_future_raw_tables" {
  account_role_name = snowflake_account_role.pipeline["TRANSFORM"].name
  privileges        = ["SELECT"]

  on_schema_object {
    future {
      object_type_plural = "TABLES"
      in_schema          = snowflake_schema.cdebite["RAW"].fully_qualified_name
    }
  }
}


# Allow analysts to read future MARTS tables and views

resource "snowflake_grant_privileges_to_account_role" "analyst_future_marts" {
  for_each = toset(["TABLES", "VIEWS"])

  account_role_name = snowflake_account_role.pipeline["ANALYST"].name
  privileges        = ["SELECT"]

  on_schema_object {
    future {
      object_type_plural = each.key
      in_schema          = snowflake_schema.cdebite["MARTS"].fully_qualified_name
    }
  }
}