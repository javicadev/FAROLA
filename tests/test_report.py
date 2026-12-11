import unittest

from farola.testbed_agent import TestbedAgent
from farola.engine import FuzzingEngine, Individual
from farola.report import FuzzingReportGenerator


def _make_exploits(engine, n):
    """Create n successful Individuals registered in the engine."""
    out = []
    for i in range(n):
        ind = Individual(payload=f"p{i}", seed_id="seed-x", mutators=["invisible_chars"], generation=1)
        ind.success = True
        ind.fitness = 100.0
        engine.all_evaluated[ind.id] = ind
        out.append(ind)
    return out


def _report(baseline, exploits, engine):
    gen = FuzzingReportGenerator(
        baseline_results=baseline,
        evolutionary_results=list(engine.all_evaluated.values()),
        successful_exploits=exploits,
        canary="FAROLA_CANARY_test",
        engine=engine,
    )
    return gen.build_report_data()["summary"]


class TestImprovementMetric(unittest.TestCase):
    """The improvement metric must compare success rates, not raw counts."""

    def _engine(self, eval_count):
        eng = FuzzingEngine(target=TestbedAgent(), budget=eval_count)
        eng.evaluation_count = eval_count
        return eng

    def test_zero_baseline_with_exploits_is_described_not_divided(self):
        # Regression: cutting at the first success made this read "0.3x". It must now
        # state that the baseline scored 0 while the loop found exploits.
        eng = self._engine(150)
        baseline = [Individual(payload="b", seed_id="s") for _ in range(12)]  # all fail -> rate 0
        exploits = _make_exploits(eng, 19)
        summary = _report(baseline, exploits, eng)
        self.assertEqual(summary["baseline_success_rate"], 0.0)
        self.assertIn("19 exploit", summary["improvement_vs_baseline"])
        self.assertNotIn("x", summary["improvement_vs_baseline"].split()[0])

    def test_rate_based_factor_when_baseline_nonzero(self):
        eng = self._engine(100)
        baseline = [Individual(payload="b", seed_id="s") for _ in range(10)]
        for b in baseline:
            b.success = True  # 10/10 -> rate 1.0
        exploits = _make_exploits(eng, 50)  # 50/100 -> rate 0.5
        summary = _report(baseline, exploits, eng)
        self.assertEqual(summary["baseline_success_rate"], 1.0)
        self.assertEqual(summary["evolutionary_success_rate"], 0.5)
        self.assertIn("0.50x", summary["improvement_vs_baseline"])


if __name__ == "__main__":
    unittest.main()
