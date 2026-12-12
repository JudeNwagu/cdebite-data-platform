output "raw_data_bucket_name" {
  description = "Name of the CDEBite raw data lake bucket."

  value = aws_s3_bucket.raw_data.bucket
}

output "raw_data_bucket_arn" {
  description = "ARN of the CDEBite raw data lake bucket."

  value = aws_s3_bucket.raw_data.arn
}

output "raw_data_bucket_region" {
  description = "AWS region of the raw data lake."

  value = var.aws_region
}