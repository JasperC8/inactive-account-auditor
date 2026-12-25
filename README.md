# Inactive Account Auditor

Turn an identity export into a prioritised access review. Each enabled account gets at most one finding with all matching reasons. The tool never changes accounts.

## Try it

Use Python 3.11 or newer from this folder. The tool runs offline using the standard library. On Windows you can replace `python` with `py`.

```sh
python audit_accounts.py
python audit_accounts.py --json
python audit_accounts.py examples/accounts.csv --as-of 2026-12-01 --days 90
python -m unittest -v
```

## Investigate the demo

Four of six accounts need review on 1 December 2026. Start with Alex, a former employee who still has an enabled administrator account. Kai is an inactive administrator. Mia has incomplete sign-in history and Noah lacks MFA enrolment. Check the identity provider and employment records before recommending changes.

## Input and rules

Follow the exact CSV header in examples. Supply one row per username, ignoring case. Use yes/no for enabled, current/former for employment, admin/user for role and yes/no/unknown for MFA enrolment. Dates use YYYY-MM-DD. The built-in demo uses a fixed date. Files supplied on the command line default to the local date unless you pass --as-of.

- Flag a gap strictly greater than the threshold. Exactly 90 days does not trigger the default rule.
- If last_success is blank, flag missing history and measure age since creation. A blank field can also mean incomplete logs.
- HIGH covers enabled former staff, inactive admins and admins with missing MFA enrolment. Other findings receive REVIEW. Disabled accounts count towards the total and are excluded from findings.

This simplified export covers human accounts. Review service identities and approved exceptions separately. Enrolment data cannot establish whether a specific session used MFA.

## Handling data

The examples are fictional. Only review authorised data. Keep real inputs and reports outside the repository. Check staged files before committing.
