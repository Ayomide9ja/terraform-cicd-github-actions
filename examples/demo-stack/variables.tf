# Author: Ayomide Olaniran Timothy (@Ayomide9ja)

variable "aws_region" {
  description = "AWS region for the demo stack."
  type        = string
  default     = "eu-west-1"
}

variable "bucket_name" {
  description = "Name of the demo bucket. Must be globally unique; override per account."
  type        = string
  default     = "terraform-cicd-demo-artifacts"
}

variable "tags" {
  description = "Tags applied to demo resources."
  type        = map(string)
  default = {
    Project   = "terraform-cicd-github-actions"
    ManagedBy = "terraform"
  }
}
