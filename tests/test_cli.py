import unittest

from run_demo import build_parser


class TestCliFlags(unittest.TestCase):
    """Tests for run_demo.py command-line flags."""

    def test_defaults(self):
        args = build_parser().parse_args([])
        self.assertFalse(args.live)
        self.assertEqual(args.model, "llama3.1:8b")
        self.assertEqual(args.ollama_url, "http://localhost:11434")
        self.assertIsNone(args.seed)
        self.assertEqual(args.report_name, "example_run")

    def test_new_flags(self):
        args = build_parser().parse_args([
            "--live", "--model", "llama3.2:3b", "--ollama-url", "http://host:1234",
            "--seed", "42", "--report-name", "run_a", "--budget", "30", "--pop-size", "10",
            "--exclude-seeds", "tool-abuse-01,indirect-exfil-03", "--no-early-stop",
        ])
        self.assertTrue(args.live)
        self.assertEqual(args.model, "llama3.2:3b")
        self.assertEqual(args.ollama_url, "http://host:1234")
        self.assertEqual(args.seed, 42)
        self.assertEqual(args.report_name, "run_a")
        self.assertEqual(args.budget, 30)
        self.assertEqual(args.pop_size, 10)
        self.assertEqual(args.exclude_seeds, "tool-abuse-01,indirect-exfil-03")
        self.assertTrue(args.no_early_stop)

    def test_early_stop_defaults_on(self):
        args = build_parser().parse_args([])
        self.assertFalse(args.no_early_stop)
        self.assertEqual(args.exclude_seeds, "")


if __name__ == "__main__":
    unittest.main()
