# Author: Ayomide Olaniran Timothy (@Ayomide9ja)
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from plan_summary import classify, summarise  # noqa: E402


def plan_with(*changes):
    return {
        "resource_changes": [
            {"address": addr, "change": {"actions": actions}}
            for addr, actions in changes
        ]
    }


def test_classify_actions():
    assert classify(["create"]) == "create"
    assert classify(["update"]) == "update"
    assert classify(["delete"]) == "delete"
    assert classify(["delete", "create"]) == "replace"
    assert classify(["create", "delete"]) == "replace"
    assert classify(["no-op"]) == "no-op"
    assert classify([]) == "no-op"


def test_no_changes():
    out = summarise(plan_with(("aws_s3_bucket.a", ["no-op"])))
    assert "No changes" in out
    assert "|" not in out.splitlines()[-1]


def test_empty_plan():
    assert "No changes" in summarise({})


def test_counts_and_table():
    out = summarise(
        plan_with(
            ("aws_s3_bucket.a", ["create"]),
            ("aws_s3_bucket.b", ["create"]),
            ("aws_iam_role.c", ["update"]),
        )
    )
    assert "**2** to create" in out
    assert "**1** to update" in out
    assert "| `aws_s3_bucket.a` | create |" in out
    assert "WARNING" not in out


def test_destructive_changes_are_flagged():
    out = summarise(
        plan_with(
            ("aws_db_instance.main", ["delete", "create"]),
            ("aws_s3_bucket.old", ["delete"]),
        )
    )
    assert "WARNING" in out
    assert "destroys or replaces 2" in out
    assert "| `aws_db_instance.main` | replace ⚠️ |" in out
    assert "| `aws_s3_bucket.old` | delete ⚠️ |" in out


def test_read_and_noop_are_hidden():
    out = summarise(
        plan_with(
            ("data.aws_caller_identity.current", ["read"]),
            ("aws_s3_bucket.a", ["create"]),
        )
    )
    assert "aws_caller_identity" not in out
    assert "aws_s3_bucket.a" in out


def test_cli_round_trip(tmp_path):
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps(plan_with(("aws_s3_bucket.a", ["create"]))))
    script = Path(__file__).resolve().parents[1] / "scripts" / "plan_summary.py"
    result = subprocess.run(
        [sys.executable, str(script), str(plan_file)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "## Terraform plan" in result.stdout
    assert "**1** to create" in result.stdout
