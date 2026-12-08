import unittest
from finance import grouped_totals

class TestPeriods(unittest.TestCase):
    def test_iso_week_across_calendar_year(self):
        rows = [{"day":"2025-12-31","kind":"Income","amount":30000},
                {"day":"2026-01-01","kind":"Expense","amount":10000}]
        weekly = grouped_totals(rows,"Week")
        self.assertEqual(len(weekly),1)
        self.assertEqual(weekly[0]["Period"],"2026-W01")
        self.assertEqual(weekly[0]["Net (PKR)"],200)
        self.assertEqual(len(grouped_totals(rows,"Month")),2)
