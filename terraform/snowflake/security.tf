# CDEBite custom account roles

resource "snowflake_account_role" "pipeline" {
  for_each = {
    INGEST    = "Raw data ingestion and loading control"
    TRANSFORM = "dbt transformations and dimensional modelling"
    ANALYST   = "Read-only analytical reporting"
  }

  name    = "CDEBITE_${each.key}_ROLE"
  comment = each.value
}


# Grant custom roles to SYSADMIN

resource "snowflake_grant_account_role" "hierarchy" {
  for_each = snowflake_account_role.pipeline

  role_name        = each.value.name
  parent_role_name = "SYSADMIN"
}


# Allow custom roles to use the compute warehouse

resource "snowflake_grant_privileges_to_account_role" "warehouse_usage" {
  for_each = snowflake_account_role.pipeline

  account_role_name = each.value.name
  privileges        = ["USAGE"]

  on_account_object {
    object_type = "WAREHOUSE"
    object_name = snowflake_warehouse.cdebite.fully_qualified_name
  }
}


# Allow custom roles to access the database

resource "snowflake_grant_privileges_to_account_role" "database_usage" {
  for_each = snowflake_account_role.pipeline

  account_role_name = each.value.name
  privileges        = ["USAGE"]

  on_account_object {
    object_type = "DATABASE"
    object_name = snowflake_database.cdebite.fully_qualified_name
  }
}


# Ingestion schema permissions

resource "snowflake_grant_privileges_to_account_role" "ingestion_schemas" {
  for_each = toset(["RAW", "CONTROL"])

  account_role_name = snowflake_account_role.pipeline["INGEST"].name
  privileges        = ["USAGE", "CREATE TABLE"]

  on_schema {
    schema_name = snowflake_schema.cdebite[each.key].fully_qualified_name
  }
}


# Transformation schema permissions

resource "snowflake_grant_privileges_to_account_role" "transformation_schemas" {
  for_each = toset(["STAGING", "INTERMEDIATE", "MARTS"])

  account_role_name = snowflake_account_role.pipeline["TRANSFORM"].name
  privileges        = ["USAGE", "CREATE TABLE", "CREATE VIEW"]

  on_schema {
    schema_name = snowflake_schema.cdebite[each.key].fully_qualified_name
  }
}


# Allow transformation role to access the RAW schema

resource "snowflake_grant_privileges_to_account_role" "transformation_raw_usage" {
  account_role_name = snowflake_account_role.pipeline["TRANSFORM"].name
  privileges        = ["USAGE"]

  on_schema {
    schema_name = snowflake_schema.cdebite["RAW"].fully_qualified_name
  }
}


# Allow analyst role to access the MARTS schema

resource "snowflake_grant_privileges_to_account_role" "analyst_marts_usage" {
  account_role_name = snowflake_account_role.pipeline["ANALYST"].name
  privileges        = ["USAGE"]

  on_schema {
    schema_name = snowflake_schema.cdebite["MARTS"].fully_qualified_name
  }
}