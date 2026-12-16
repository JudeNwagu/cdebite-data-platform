# CDEBite Snowflake compute warehouse

resource "snowflake_warehouse" "cdebite" {
  name                = "CDEBITE_WH"
  comment             = "CDEBite data engineering compute warehouse"
  warehouse_size      = "X-Small"
  auto_suspend        = 60
  auto_resume         = "true"
  initially_suspended = true

  lifecycle {
    prevent_destroy = true
  }
}


# CDEBite analytical database

resource "snowflake_database" "cdebite" {
  name    = "CDEBITE_DB"
  comment = "CDEBite analytical data warehouse"

  lifecycle {
    prevent_destroy = true
  }
}


# CDEBite analytical schemas

resource "snowflake_schema" "cdebite" {
  for_each = {
    RAW          = "Raw source data loaded from S3"
    STAGING      = "Cleaned and standardised source data"
    INTERMEDIATE = "Integrated business transformation models"
    MARTS        = "Dimensional models and analytical marts"
    CONTROL      = "Pipeline checkpoints and loading metadata"
  }

  database = snowflake_database.cdebite.name
  name     = each.key
  comment  = each.value

  lifecycle {
    prevent_destroy = true
  }
}