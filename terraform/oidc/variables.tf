# Author: Ayomide Olaniran Timothy (@Ayomide9ja)

variable "github_repository" {
  description = "GitHub repository allowed to assume the roles, as \"owner/repo\"."
  type        = string

  validation {
    condition     = can(regex("^[^/]+/[^/]+$", var.github_repository))
    error_message = "github_repository must be in \"owner/repo\" form."
  }
}

variable "create_oidc_provider" {
  description = "Create the GitHub OIDC provider. Set false if the account already has one (only one per issuer URL is allowed) and pass existing_oidc_provider_arn instead."
  type        = bool
  default     = true
}

variable "existing_oidc_provider_arn" {
  description = "ARN of an existing GitHub OIDC provider, used when create_oidc_provider is false."
  type        = string
  default     = ""
}

variable "state_bucket" {
  description = "S3 bucket holding Terraform state. The plan role may read it; the apply role may read and write it."
  type        = string
}

variable "state_key_prefix" {
  description = "Optional key prefix inside state_bucket the roles may access (e.g. \"network/\"). Empty allows the whole bucket."
  type        = string
  default     = ""
}

variable "lock_table" {
  description = "DynamoDB table used for state locking. Leave empty if the backend uses S3 native locking (use_lockfile) instead."
  type        = string
  default     = ""
}

variable "apply_environment" {
  description = "GitHub environment name the apply job runs in. The apply role only trusts OIDC tokens issued for this environment."
  type        = string
  default     = "production"
}

variable "apply_branch" {
  description = "Branch the plan role may also plan from (in addition to pull requests), so post-merge plans on the default branch work."
  type        = string
  default     = "main"
}

variable "apply_policy_arns" {
  description = "Managed policy ARNs to attach to the apply role. Scope these to what your stack manages; there is deliberately no AdministratorAccess default."
  type        = list(string)
  default     = []
}

variable "role_name_prefix" {
  description = "Prefix for the IAM role names."
  type        = string
  default     = "github-actions-terraform"
}

variable "tags" {
  description = "Tags applied to the roles."
  type        = map(string)
  default     = {}
}
