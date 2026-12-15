output "warehouse_name" {
  description = "CDEBite Snowflake compute warehouse"
  value       = snowflake_warehouse.cdebite.name
}

output "database_name" {
  description = "CDEBite analytical database"
  value       = snowflake_database.cdebite.name
}

output "schema_names" {
  description = "CDEBite analytical schemas"
  value = sort([
    for schema in snowflake_schema.cdebite :
    schema.name
  ])
}