import unittest

from goldai.ai_engine import evaluate_model
from goldai.data import synthetic_bars


class ModelTests(unittest.TestCase):
    def test_chronological_evaluation(self):
        result = evaluate_model(synthetic_bars(100), epochs=5)
        self.assertGreater(result["train_samples"], 0)
        self.assertGreater(result["test_samples"], 0)
        self.assertTrue(0 <= result["test_accuracy"] <= 1)
        self.assertEqual(result, evaluate_model(synthetic_bars(100), epochs=5))

    def test_short_data(self):
        with self.assertRaises(ValueError):
            evaluate_model(synthetic_bars(3))
