# Author: Ayomide Olaniran Timothy (@Ayomide9ja)
"""Render `terraform show -json <plan>` output as a Markdown summary.

Used by the reusable plan workflow to comment on pull requests. Kept as
tested Python rather than shell-in-YAML so the formatting rules —
especially calling out destructive changes — are unit-tested.

Usage:
    terraform show -json tfplan > plan.json
    python3 scripts/plan_summary.py plan.json >> "$GITHUB_STEP_SUMMARY"

Exit code is 0 even when the plan contains destroys: whether a destroy
blocks a merge is a review decision, not a script decision. The summary
flags them loudly instead.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

# Terraform action lists -> human label. Order matters: ["delete",
# "create"] is a replacement, not a delete plus a create.
ACTION_LABELS = {
    ("create",): "create",
    ("update",): "update",
    ("delete",): "delete",
    ("delete", "create"): "replace",
    ("create", "delete"): "replace",
    ("read",): "read",
    ("no-op",): "no-op",
}

DESTRUCTIVE = {"delete", "replace"}


def classify(actions: list[str]) -> str:
    """Map a Terraform change action list to a single label."""
    return ACTION_LABELS.get(tuple(actions), "/".join(actions) or "no-op")


def summarise(plan: dict) -> str:
    """Build the Markdown summary for a parsed `terraform show -json` plan."""
    changes = []
    for resource in plan.get("resource_changes", []):
        actions = resource.get("change", {}).get("actions", [])
        label = classify(actions)
        if label in ("no-op", "read"):
            continue
        changes.append((resource.get("address", "<unknown>"), label))

    lines = ["## Terraform plan", ""]

    if not changes:
        lines.append("No changes. Infrastructure matches the configuration.")
        return "\n".join(lines) + "\n"

    counts = Counter(label for _, label in changes)
    summary = ", ".join(
        f"**{counts[label]}** to {label}"
        for label in ("create", "update", "replace", "delete")
        if counts.get(label)
    )
    lines.append(summary + ".")
    lines.append("")

    destructive = [addr for addr, label in changes if label in DESTRUCTIVE]
    if destructive:
        lines.append(
            "> [!WARNING]\n"
            f"> This plan destroys or replaces {len(destructive)} "
            "resource(s). Review the delete/replace rows below before merging."
        )
        lines.append("")

    lines.append("| Resource | Action |")
    lines.append("|---|---|")
    for address, label in sorted(changes):
        marker = " ⚠️" if label in DESTRUCTIVE else ""
        lines.append(f"| `{address}` | {label}{marker} |")

    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: plan_summary.py <plan.json>", file=sys.stderr)
        return 2
    plan = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    print(summarise(plan), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
