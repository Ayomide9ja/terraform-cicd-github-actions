# OIDC setup, step by step

Author: Ayomide Olaniran Timothy (@Ayomide9ja)

Goal: GitHub Actions plans and applies Terraform in your AWS account
with no long-lived access keys anywhere.

## 1. State backend

You need an S3 bucket for state (versioning on, encryption on, public
access blocked) and either a DynamoDB lock table or Terraform >= 1.10
S3 native locking (`use_lockfile = true`). The demo stack uses partial
backend configuration, so the workflow passes these at init time:

```bash
terraform init \
  -backend-config="bucket=<state-bucket>" \
  -backend-config="key=<stack>/terraform.tfstate" \
  -backend-config="region=<region>" \
  -backend-config="dynamodb_table=<lock-table>" \
  -backend-config="encrypt=true"
```

## 2. Bootstrap the roles

From `terraform/oidc/`, with an identity that can create IAM roles:

```bash
terraform init
terraform apply \
  -var="github_repository=your-org/your-repo" \
  -var="state_bucket=<state-bucket>" \
  -var="lock_table=<lock-table>" \
  -var='apply_policy_arns=["arn:aws:iam::aws:policy/AmazonS3FullAccess"]'
```

Notes:

- **One OIDC provider per account.** If `token.actions.githubusercontent.com`
  is already registered (another repo got there first), pass
  `-var="create_oidc_provider=false"` and
  `-var="existing_oidc_provider_arn=<arn>"`.
- **Scope `apply_policy_arns`.** Start from the services your stack
  manages. `AdministratorAccess` works but throws away the point of
  having a separate apply identity; if you must start broad, put a
  permissions boundary on the role and narrow it as you learn what the
  stack actually calls (CloudTrail / Access Analyzer help here).
- **The plan role is read-only on purpose.** `ReadOnlyAccess` plus
  state read and lock-item access. If a plan fails with an access
  error, that is usually a data source reading something unusual —
  add a narrow inline policy rather than widening the role generally.

## 3. GitHub repository variables

Settings → Secrets and variables → Actions → **Variables** (not
secrets — ARNs are identifiers, and keeping them visible makes
debugging easier):

| Variable | Value |
|---|---|
| `AWS_PLAN_ROLE_ARN` | `plan_role_arn` output |
| `AWS_APPLY_ROLE_ARN` | `apply_role_arn` output |
| `AWS_REGION` | region of the stack, e.g. `eu-west-1` |
| `TF_STATE_BUCKET` | state bucket name |
| `TF_STATE_KEY` | state key for the stack |
| `TF_LOCK_TABLE` | lock table name (omit for S3 native locking) |

## 4. Environment protection (the human gate)

Settings → Environments → New environment → `production`:

- **Required reviewers**: at least one person who is not the author of
  the change, where team size allows.
- **Deployment branches**: selected branches → `main` only.

The apply workflow declares `environment: production`, so every apply
pauses for approval. This is also what makes the AWS side work: the
apply role's trust policy only accepts OIDC tokens with subject
`repo:<owner>/<repo>:environment:production`, which GitHub only issues
to jobs running in that environment. A workflow on a feature branch
cannot mint that token, approval or not.

## 5. Branch protection

Settings → Branches → protect `main`:

- Require a pull request before merging, with at least one approval.
- Require status checks: the validate job and the plan job.
- Require branches to be up to date before merging, so the plan that
  was reviewed is the plan that applies.

## Troubleshooting

- **`Not authorized to perform sts:AssumeRoleWithWebIdentity`** — the
  subject claim does not match the trust policy. Check, in order: the
  repository name in `github_repository` (renames and transfers break
  it), that the plan job runs on a PR or `main`, and that the apply
  job's environment name matches `apply_environment` exactly.
- **Plan works, apply cannot assume the role** — almost always the
  environment: the job must declare `environment:` with the same name
  the trust policy expects, and environment protection rules must not
  have rejected the deployment.
- **State lock errors in plan** — the plan role needs DynamoDB
  `GetItem/PutItem/DeleteItem` on the lock table; check `lock_table`
  was set during bootstrap. A stale lock from a cancelled run can be
  cleared with `terraform force-unlock` once you are sure no apply is
  running.
