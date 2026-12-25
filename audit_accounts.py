"""Find enabled accounts that need an access review using an identity CSV."""
import argparse
import csv
import json
from datetime import date
from pathlib import Path

DEMO = Path(__file__).parent / "examples"

FIELDS = "user,enabled,employment,role,created,last_success,mfa"
DEMO_DATE = date(2026, 12, 1)


def read_rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f, strict=True)
        if next(rows, None) != fields.split(","):
            raise ValueError(f"{path.name} requires {fields}")
        for row in rows:
            if not row:
                continue
            values = [field.strip() for field in row]
            if len(values) != len(fields.split(",")) or any(
                not value.isprintable() for value in values
            ):
                raise ValueError(f"Invalid row at {path.name} line {rows.line_num}")
            yield values


def review(row, as_of, days):
    user, enabled, employment, role, created, last, mfa = row
    if not user or enabled not in {"yes", "no"}:
        raise ValueError("Supply a username and an enabled value of yes or no")
    if employment not in {"current", "former"} or role not in {"admin", "user"}:
        raise ValueError("Invalid employment status or role")
    if mfa not in {"yes", "no", "unknown"}:
        raise ValueError("Invalid MFA value")
    start = date.fromisoformat(created)
    success = date.fromisoformat(last) if last else None
    if not start <= (success or start) <= as_of:
        raise ValueError("Check creation, last success and audit date order")
    if enabled == "no":
        return None

    age = (as_of - (success or start)).days
    reasons = []
    priority = "REVIEW"
    if employment == "former":
        reasons.append("Former employee still enabled")
        priority = "HIGH"
    if not success:
        reasons.append("No successful sign-in recorded")
    if age > days:
        reasons.append(f"Over {days} days since " + ("last success" if success else "creation"))
        if role == "admin":
            priority = "HIGH"
    if mfa != "yes":
        reasons.append("MFA enrolment " + ("missing" if mfa == "no" else "unknown"))
        if role == "admin" and mfa == "no":
            priority = "HIGH"
    if not reasons:
        return None
    return {"user": user, "role": role, "priority": priority, "days": age,
            "measured_from": "last success" if success else "creation", "reasons": reasons}


def audit(path, as_of, days=90):
    if days < 1:
        raise ValueError("Threshold must be at least one day")
    seen = set()
    findings = []
    for row in read_rows(path, FIELDS):
        key = row[0].casefold()
        if key in seen:
            raise ValueError("Duplicate username")
        seen.add(key)
        finding = review(row, as_of, days)
        if finding:
            findings.append(finding)
    findings.sort(key=lambda r: (r["priority"] != "HIGH", -r["days"], r["user"]))
    return {"as_of": as_of.isoformat(), "threshold_days": days, "accounts": len(seen),
            "flagged": len(findings), "findings": findings}


def render(result):
    lines = ["{accounts} accounts | {flagged} flagged | as of {as_of}".format(**result)]
    for item in result["findings"]:
        lines.append("{priority}  {user} ({role})  {days} days since {measured_from}".format(**item))
        lines.extend("  - " + reason for reason in item["reasons"])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accounts", nargs="?", type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat, help="Audit date YYYY-MM-DD")
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    as_of = args.as_of or (date.today() if args.accounts else DEMO_DATE)
    try:
        result = audit(args.accounts or DEMO / "accounts.csv", as_of, args.days)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2) if args.json else render(result))


if __name__ == "__main__":
    main()
