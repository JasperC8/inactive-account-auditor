import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import audit_accounts as app


class Tests(unittest.TestCase):
    def review(self, last="2026-11-30", enabled="yes", status="current", role="user", mfa="yes"):
        row = ["sam", enabled, status, role, "2025-01-01", last, mfa]
        return app.review(row, app.DEMO_DATE, 90)

    def test_demo(self):
        report = app.audit(app.DEMO / "accounts.csv", app.DEMO_DATE)
        self.assertIn("6 accounts | 4 flagged", app.render(report))
        self.assertEqual(report["findings"][0]["user"], "alex")

    def test_exactly_ninety(self):
        self.assertIsNone(self.review("2026-09-02"))

    def test_over_ninety(self):
        self.assertEqual(self.review("2026-09-01")["days"], 91)

    def test_disabled(self):
        self.assertIsNone(self.review(enabled="no", status="former", mfa="no"))

    def test_former(self):
        self.assertEqual(self.review(status="former")["priority"], "HIGH")

    def test_admin(self):
        self.assertEqual(self.review("2026-01-01", role="admin")["priority"], "HIGH")

    def test_missing_history(self):
        self.assertEqual(self.review("")["measured_from"], "creation")

    def test_unknown_mfa(self):
        self.assertIn("MFA enrolment unknown", self.review(mfa="unknown")["reasons"])

    def test_admin_mfa(self):
        self.assertEqual(self.review(role="admin", mfa="no")["priority"], "HIGH")

    def test_bad_status(self):
        with self.assertRaises(ValueError):
            self.review(enabled="maybe")

    def test_future(self):
        with self.assertRaises(ValueError):
            self.review("2027-01-01")

    def test_invalid_days(self):
        with self.assertRaises(ValueError):
            app.audit(app.DEMO / "accounts.csv", app.DEMO_DATE, 0)

    def test_duplicate_user(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "data.csv"
            row = ",yes,current,user,2026-01-01,,yes\n"
            path.write_text(app.FIELDS + "\nSam" + row + "sam" + row, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                app.audit(path, app.DEMO_DATE)


if __name__ == "__main__":
    unittest.main()
