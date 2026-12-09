from itertools import combinations
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import unittest

from selection import optimize

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "fixtures/tradeoff.json"


class Tests(unittest.TestCase):
    def run_cli(self, fixture, *options):
        run = subprocess.run([sys.executable, ROOT / "minimize_cases.py", fixture, *options],
                             capture_output=True, text=True)
        return run, json.loads(run.stdout) if run.stdout else None

    def custom(self, data, *options):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scenario.json"
            path.write_text(json.dumps(data))
            return self.run_cli(path, *options)

    def test_compare_fixture(self):
        run, report = self.run_cli(FIXTURE)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(report["full_suite_runtime_ms"], 97)
        self.assertEqual(report["exact"]["runtime_ms"], 60)
        self.assertEqual(report["greedy"]["runtime_ms"], 90)
        self.assertEqual(report["greedy_excess_ms"], 30)
        self.assertEqual(report["exact"]["witnesses"]["retry"], ["payment-life"])
        self.assertTrue(report["exact"]["proven_optimal"])
        self.assertFalse(report["greedy"]["proven_optimal"])

    def test_impossible_explains_missing_goal(self):
        run, report = self.custom({"critical":["x"], "cases":[]})
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertEqual(report, {"status":"impossible", "selection":None, "missing":["x"]})

    def test_greedy_works_past_exact_limit_and_can_be_certified(self):
        goals = list(map(str, range(16)))
        data = {"critical":goals, "cases":[{"name":"wide", "runtime_ms":9, "covers":goals}]}
        rejected, _ = self.custom(data, "--mode", "exact")
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("exact mode", rejected.stderr)
        run, report = self.custom(data, "--mode", "greedy")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(report["greedy"]["proven_optimal"])
        self.assertEqual(len(report["greedy"]["witnesses"]), 16)

    def test_validation_rejects_boolean_runtime_and_duplicate_names(self):
        fixture = json.loads(FIXTURE.read_text())
        fixture["cases"][0]["runtime_ms"] = True
        run, _ = self.custom(fixture)
        self.assertEqual(run.returncode, 2)
        self.assertIn("positive integer", run.stderr)
        fixture["cases"][0]["runtime_ms"] = 1
        fixture["cases"][1]["name"] = fixture["cases"][0]["name"]
        run, _ = self.custom(fixture)
        self.assertEqual(run.returncode, 2)
        self.assertIn("unique", run.stderr)

    def test_exact_matches_small_exhaustive_subsets(self):
        random = Random(992)
        for _ in range(60):
            goals = {"a", "b", "c", "d", "e"}
            cases = [{"name":"all", "runtime_ms":18, "covers":sorted(goals)}]
            for index in range(random.randrange(1, 8)):
                covers = [g for g in sorted(goals) if random.random() < 0.6]
                cases.append({"name":f"t{index}", "runtime_ms":random.randrange(1, 10), "covers":covers})
            possible = [(sum(c["runtime_ms"] for c in group), len(group), tuple(sorted(c["name"] for c in group)))
                        for n in range(1, len(cases)+1) for group in combinations(cases, n)
                        if set().union(*(c["covers"] for c in group)) == goals]
            best = min(possible)
            report = optimize({"critical":sorted(goals), "cases":cases}, "compare")
            self.assertEqual((report["exact"]["runtime_ms"], len(report["exact"]["cases"]), report["exact"]["cases"]), best)
            self.assertLessEqual(report["lower_bound_ms"], best[0])


if __name__ == "__main__":
    unittest.main()
