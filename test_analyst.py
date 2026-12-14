import unittest
import sqlite3
from analyst import plan, demo, read_rows, FIELDS

ad = ("C", "West", "A", 100, 250, 1000, 100, 10, 150)


class PlannerTests(unittest.TestCase):
    def test_caps_and_rank(self):
        better = ("C", "East", "B", 100, 300, *ad[5:])
        result, left = plan([ad, better], 500)
        self.assertEqual([(r["market"], r["allocation"]) for r in result],
                         [("East", 100), ("West", 50)])
        self.assertEqual(left, 350)

    def test_weak_evidence(self):
        for index, value in [(3, 0), (4, 199), (7, 9)]:
            row = list(ad)
            row[index] = value
            self.assertEqual(plan([row], 100)[1], 100)

    def test_bad_cap(self):
        with self.assertRaises(ValueError):
            plan([ad, ("C", "East", *ad[2:-1], 200)], 300)

    def test_duplicate(self):
        with self.assertRaises(sqlite3.IntegrityError):
            plan([ad, ad], 200)

    def test_csv(self):
        rows = read_rows([",".join(FIELDS), ",".join(map(str, ad))])
        self.assertEqual(plan(rows, 40)[0][0]["allocation"], 40)

    def test_demo(self):
        for budget in [0, 500, 25000, 100000]:
            report, left = plan(demo(), budget)
            self.assertGreaterEqual(left, 0)
            self.assertEqual(sum(r["allocation"] for r in report) + left, budget)
            campaigns = {r["campaign"]: r["cap"] for r in report}
            self.assertEqual(len(campaigns), 30)
            for name, cap in campaigns.items():
                self.assertLessEqual(sum(r["allocation"] for r in report
                                         if r["campaign"] == name), cap)
