terraform {
  required_version = ">= 1.17.0, < 2.0.0"

  required_providers {
    snowflake = {
      source  = "snowflakedb/snowflake"
      version = "= 2.25.0"
    }
  }
}