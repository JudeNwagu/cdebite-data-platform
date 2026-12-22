# Dedicated Snowflake service identities

locals {
  pipeline_service_users = {
    INGEST = {
      name       = "CDEBITE_INGEST_SVC"
      comment    = "Automated Python warehouse loading service"
      schema     = "RAW"
      public_key = "snowflake_ingest_public_key.pub"
    }

    TRANSFORM = {
      name       = "CDEBITE_TRANSFORM_SVC"
      comment    = "Automated dbt transformation service"
      schema     = "STAGING"
      public_key = "snowflake_transform_public_key.pub"
    }

    ANALYST = {
      name       = "CDEBITE_BI_SVC"
      comment    = "Read-only Power BI reporting service"
      schema     = "MARTS"
      public_key = "snowflake_bi_public_key.pub"
    }
  }
}


# Create non-interactive service users

resource "snowflake_service_user" "pipeline" {
  for_each = local.pipeline_service_users

  name              = each.value.name
  login_name        = each.value.name
  comment           = each.value.comment
  default_role      = snowflake_account_role.pipeline[each.key].name
  default_warehouse = snowflake_warehouse.cdebite.name

  default_namespace = "${snowflake_database.cdebite.name}.${each.value.schema}"

  # Normalize Windows CRLF line endings to LF.
  rsa_public_key = trimspace(
    replace(
      file("${path.module}/public_keys/${each.value.public_key}"),
      "\r\n",
      "\n"
    )
  )
}


# Assign the restricted role to each service user

resource "snowflake_grant_account_role" "service_users" {
  for_each = snowflake_service_user.pipeline

  role_name = snowflake_account_role.pipeline[each.key].name
  user_name = each.value.name
}