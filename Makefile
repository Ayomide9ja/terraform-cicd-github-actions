# Author: Ayomide Olaniran Timothy (@Ayomide9ja)
.PHONY: check fmt validate test

check: fmt validate test

fmt:
	terraform fmt -check -recursive

validate:
	terraform -chdir=terraform/oidc init -backend=false -input=false
	terraform -chdir=terraform/oidc validate
	terraform -chdir=examples/demo-stack init -backend=false -input=false
	terraform -chdir=examples/demo-stack validate

test:
	python3 -m pytest tests -q
