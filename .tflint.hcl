# Author: Ayomide Olaniran Timothy (@Ayomide9ja)
# Built-in terraform ruleset only: no plugin downloads in CI, so the
# validate workflow stays fast and credential-free. Add the AWS ruleset
# plugin here if you want provider-specific linting.
config {
  call_module_type = "all"
}

rule "terraform_required_version" {
  enabled = true
}

rule "terraform_required_providers" {
  enabled = true
}

rule "terraform_typed_variables" {
  enabled = true
}

rule "terraform_documented_variables" {
  enabled = true
}

rule "terraform_documented_outputs" {
  enabled = true
}

rule "terraform_unused_declarations" {
  enabled = true
}

rule "terraform_naming_convention" {
  enabled = true
}
