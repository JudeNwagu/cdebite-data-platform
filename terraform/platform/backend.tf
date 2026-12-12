terraform {
  backend "s3" {
    bucket       = "cdebite-terraform-state-340752803932-eu-central-1"
    key          = "cdebite/platform/terraform.tfstate"
    region       = "eu-central-1"
    encrypt      = true
    use_lockfile = true
  }
}