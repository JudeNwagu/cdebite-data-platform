
# Identify the authenticated AWS account
data "aws_caller_identity" "current" {}

# Generate the CDEBite raw data lake bucket name
locals {
  raw_bucket_name = "${var.project_name}-raw-data-${data.aws_caller_identity.current.account_id}-${var.aws_region}"
}

# Create the CDEBite raw data lake
resource "aws_s3_bucket" "raw_data" {
  bucket        = local.raw_bucket_name
  force_destroy = false

  tags = {
    Name      = "Jude-CDEBite-Raw-Data"
    Purpose   = "CDEBite raw data lake"
    Layer     = "Raw"
    Owner     = "Jude Nwagu"
    Project   = "CDEBite"
    Group     = "Group 25"
    ManagedBy = "Terraform"
  }

  lifecycle {
    prevent_destroy = true
  }
}

# Enable bucket versioning
resource "aws_s3_bucket_versioning" "raw_data" {
  bucket = aws_s3_bucket.raw_data.id

  versioning_configuration {
    status = "Enabled"
  }
}

# Configure server-side encryption
resource "aws_s3_bucket_server_side_encryption_configuration" "raw_data" {
  bucket = aws_s3_bucket.raw_data.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }

    blocked_encryption_types = ["SSE-C"]
  }
}

# Block all public access
resource "aws_s3_bucket_public_access_block" "raw_data" {
  bucket = aws_s3_bucket.raw_data.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Enforce bucket ownership
resource "aws_s3_bucket_ownership_controls" "raw_data" {
  bucket = aws_s3_bucket.raw_data.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}
