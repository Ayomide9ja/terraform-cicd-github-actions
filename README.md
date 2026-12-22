# terraform-cicd-github-actions

Terraform CI/CD on GitHub Actions without a single long-lived AWS key:
reusable workflows for validate, plan and apply, GitHub OIDC federation
into AWS, a plan comment on every pull request, and an apply that only
runs behind a protected environment after merge.

I'm Ayomide Olaniran Timothy ([@Ayomide9ja](https://github.com/Ayomide9ja)),
an AWS Cloud / DevOps engineer. This is the pipeline shape I set up for
teams whose Terraform lives in GitHub: fast checks on every PR, a plan a
reviewer can actually read, and no `AWS_SECRET_ACCESS_KEY` sitting in
repository secrets waiting to leak. It pairs with my
[terraform-aws-eks-platform](https://github.com/Ayomide9ja/terraform-aws-eks-platform)
and [aws-landing-zone-guardrails](https://github.com/Ayomide9ja/aws-landing-zone-guardrails)
projects — the platform and the guardrails, now with the delivery pipeline
that ships changes to them.

## How it works

```mermaid
flowchart LR
    PR["Pull request"] --> V["terraform-validate.yml<br/>fmt · validate · tflint · Checkov"]
    PR --> P["terraform-plan.yml<br/>OIDC → plan role (read-only)"]
    P --> C["Plan summary<br/>PR comment + artifact"]
    M["Merge to main"] --> A["terraform-apply.yml<br/>OIDC → apply role"]
    A --> E{"Environment<br/>production<br/>required reviewers"}
    E -->|approved| AP["terraform apply<br/>saved plan file"]
    E -->|rejected| X["Nothing changes"]
```

Three reusable workflows, one small caller:

| Workflow | Triggered by | AWS access | What it does |
|---|---|---|---|
| `terraform-validate.yml` | `workflow_call` | none | `fmt -check`, `init -backend=false`, `validate`, tflint, Checkov |
| `terraform-plan.yml` | `workflow_call` | OIDC → **plan role** (read-only + state read/lock) | `terraform plan`, renders a Markdown summary, comments on the PR, uploads the plan as an artifact |
| `terraform-apply.yml` | `workflow_call` | OIDC → **apply role** (scoped write) | Runs inside a GitHub **environment** so required reviewers gate it; plans and applies that exact saved plan file |
| `terraform.yml` | push / pull request | via the above | This repo's caller: validates the demo stack and runs the Python tests on every change; plan/apply jobs switch on once the role-ARN repository variables are set |

The split matters: validation needs no cloud credentials at all, planning
gets a role that cannot change infrastructure, and the only identity that
can apply is reachable solely from the protected environment on `main`.
A compromised PR workflow cannot reach the apply role — the trust policy
simply does not match its OIDC subject claim.

## Repository layout

```
.github/workflows/
  terraform-validate.yml   # reusable: fmt/validate/tflint/Checkov
  terraform-plan.yml       # reusable: OIDC plan + PR comment
  terraform-apply.yml      # reusable: environment-gated apply
  terraform.yml            # caller for this repo's demo stack
terraform/oidc/            # bootstrap: OIDC provider + plan/apply roles
examples/demo-stack/       # tiny stack the caller workflow runs against
scripts/plan_summary.py    # terraform show -json -> Markdown summary
tests/                     # pytest for the summary script
docs/oidc-setup.md         # step-by-step AWS + GitHub setup
```

## Use it in your repo

1. **Bootstrap the AWS side once** (with an admin identity, locally):

   ```bash
   cd terraform/oidc
   terraform init
   terraform apply \
     -var="github_repository=your-org/your-repo" \
     -var="state_bucket=your-tfstate-bucket" \
     -var="lock_table=your-tfstate-lock-table"
   ```

   This creates the GitHub OIDC provider (skippable if your account
   already has one), a read-only plan role and a scoped apply role.
   See [docs/oidc-setup.md](docs/oidc-setup.md) for what each role can
   and cannot do, and how to narrow the apply role to your stack.

2. **Copy the three reusable workflows** into `.github/workflows/`,
   plus `scripts/plan_summary.py` (the plan/apply workflows call it), (or
   reference them cross-repo with `uses: owner/repo/.github/workflows/terraform-plan.yml@<ref>`).

3. **Add a caller workflow** modelled on `terraform.yml`, and set two
   repository variables (Settings → Secrets and variables → Actions →
   Variables — these are ARNs, not secrets):

   | Variable | Value |
   |---|---|
   | `AWS_PLAN_ROLE_ARN` | `plan_role_arn` output from the bootstrap |
   | `AWS_APPLY_ROLE_ARN` | `apply_role_arn` output from the bootstrap |
   | `AWS_REGION` | e.g. `eu-west-1` |

4. **Protect the apply**: create a GitHub environment named `production`
   (Settings → Environments) with required reviewers, and restrict it to
   the `main` branch. The apply job declares `environment: production`,
   so GitHub pauses it for approval — and the apply role's trust policy
   only accepts OIDC tokens whose subject is that environment, so the
   approval gate and the AWS gate agree.

5. **Protect `main`**: require the validate and plan checks and at least
   one review before merge, so what gets applied is what was reviewed.

## Design decisions

- **OIDC, never static keys.** `aws-actions/configure-aws-credentials`
  exchanges the workflow's short-lived OIDC token for temporary AWS
  credentials. Nothing to rotate, nothing to leak from secrets, and the
  trust policy pins exactly which repo, ref and environment may assume
  each role.
- **Plan and apply are different identities.** The plan role gets
  `ReadOnlyAccess` plus read/lock access to the state backend — enough
  to plan honestly, useless for changing anything. The apply role gets
  only the policy ARNs you pass in (`apply_policy_arns`), never
  `AdministratorAccess` by default.
- **Apply runs a saved plan file.** The apply job runs
  `terraform plan -out=tfplan` and then `terraform apply tfplan`, so the
  thing applied is byte-for-byte the thing that job planned, with no
  re-plan drift between the two steps. It re-plans after merge rather
  than reusing the PR plan artifact, because state may have moved since
  the PR; the PR plan is for review, the apply plan is for execution.
- **One apply at a time.** A `concurrency` group keyed on the working
  directory serialises applies (`cancel-in-progress: false`), so two
  merges cannot race the state lock — the second waits its turn.
- **The plan summary is code, with tests.** `scripts/plan_summary.py`
  turns `terraform show -json` into a compact Markdown table (creates /
  updates / deletes / replacements, with destructive changes called
  out). It is unit-tested with pytest instead of being an untestable
  blob of shell in YAML.
- **Validation runs credential-free.** `init -backend=false` means forks
  and Dependabot PRs get fmt/validate/tflint/Checkov feedback without
  any AWS access — the checks most likely to fail are the cheapest to run.
- **Versions are inputs, not surprises.** Terraform and tflint versions
  are workflow inputs with pinned defaults, so upgrading is a reviewed
  one-line change in the caller, not a floating `latest`.

## Local checks

```bash
make check   # terraform fmt -check + validate (both modules), pytest
```

## What this deliberately does not do

- No auto-apply without the environment approval — if you want that,
  remove the required reviewers consciously, knowing the apply role is
  then reachable by anyone who can merge to `main`.
- No drift detection schedule — that is a separate concern (a nightly
  `plan -detailed-exitcode`); the plan workflow here is PR-driven.
- No multi-account matrix in the caller — the reusable workflows take
  `role-arn` and `working-directory` inputs precisely so a caller can
  fan out over accounts/stacks with a matrix when it needs to.

## License

MIT — see [LICENSE](LICENSE).
