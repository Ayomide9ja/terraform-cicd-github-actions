# Author: Ayomide Olaniran Timothy (@Ayomide9ja)
terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.0, < 6.0"
    }
  }

  # Partial backend configuration: the bucket/key/table are supplied at
  # init time by the workflow (-backend-config), so no account-specific
  # values live in the repository. See docs/oidc-setup.md.
  backend "s3" {}
}
