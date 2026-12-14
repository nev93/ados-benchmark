import io
import unittest
from contextlib import redirect_stdout

from ados_benchmark.compare_prompts import compare, report, template
from ados_benchmark.grade import load_keys
from ados_benchmark.paths import KEYS_DIR


class PairedTest(unittest.TestCase):
    def setUp(self):
        self.labels = ["short", "check"]
        self.rows = template(1, self.labels)
        keys = load_keys(KEYS_DIR)
        for row in self.rows:
            self.assertNotEqual(keys[row["task"]]["kind"], "code")
            row["responses"] = dict.fromkeys(self.labels, "ANSWER: " + keys[row["task"]]["answer"])

    def test_ceiling(self):
        with redirect_stdout(io.StringIO()) as out:
            report(compare(self.rows, 1, self.labels), self.labels)
        self.assertIn("Ceiling", out.getvalue())

    def test_switches(self):
        self.rows[0]["responses"]["short"] = "No answer"
        self.rows[1]["responses"]["check"] = "ANSWER: -1"
        pairs = compare(self.rows, 1, self.labels)
        self.assertEqual([p for _, p in pairs[:2]], [(False, True), (True, False)])

    def test_missing(self):
        self.rows[0]["responses"]["short"] = None
        with self.assertRaises(ValueError):
            compare(self.rows, 1, self.labels)

    def test_source(self):
        self.rows[0]["sha256"] = "wrong"
        with self.assertRaises(ValueError):
            compare(self.rows, 1, self.labels)

    def test_duplicate(self):
        self.rows[1] = self.rows[0]
        with self.assertRaises(ValueError):
            compare(self.rows, 1, self.labels)
