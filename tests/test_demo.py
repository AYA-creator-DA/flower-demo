from http import HTTPStatus
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from flower_demo.model import evaluate, prepare_data, train
from flower_demo.serve import PredictionHandler


class FlowerDemoTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.output = Path(directory)
        self.model = self.output / "model.json"

    def task(self, *args):
        subprocess.run(
            [sys.executable, "-m", "flower_demo.tasks", *args],
            check=True,
            capture_output=True,
            text=True,
        )

    def request(self, path):
        request = Mock()
        request.makefile.return_value = BytesIO(f"GET {path} HTTP/1.1\r\nHost: localhost\r\n\r\n".encode())
        server = SimpleNamespace(model_path=self.model)
        PredictionHandler(request, ("127.0.0.1", 12345), server)
        response = b"".join(call.args[0] for call in request.sendall.call_args_list)
        headers, body = response.split(b"\r\n\r\n", 1)
        return int(headers.split()[1]), json.loads(body)

    def test_train_evaluate_and_serve(self):
        training = self.output / "train.json"
        testing = self.output / "test.json"
        report = self.output / "report.json"
        accuracy = self.output / "accuracy"
        self.task("prepare", "--training", training, "--testing", testing)
        self.task("train", "--training", training, "--model", self.model)
        self.task("evaluate", "--model", self.model, "--testing", testing, "--report", report, "--accuracy", accuracy)

        score = json.loads(accuracy.read_text())
        self.assertEqual(json.loads(report.read_text()), {"accuracy": score, "correct": 43, "samples": 45})
        self.assertGreaterEqual(score, 0.85)
        self.assertLess(score, 1.0)
        status, body = self.request("/predict?features=1.5,0.25")
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(body["flower"], "setosa")
        self.assertRegex(body["model_version"], r"^[0-9a-f]{12}$")

    def test_api_before_first_publish_and_with_bad_input(self):
        self.assertEqual(self.request("/health"), (HTTPStatus.OK, {"status": "ok"}))
        self.assertEqual(self.request("/predict?features=1.5,0.25")[0], HTTPStatus.SERVICE_UNAVAILABLE)
        self.assertEqual(self.request("/predict?features=NaN,0.25")[0], HTTPStatus.BAD_REQUEST)
        self.assertEqual(self.request("/predict?features=1.5")[0], HTTPStatus.BAD_REQUEST)

    def test_second_demo_seed_trains_a_different_model_below_perfect_accuracy(self):
        original_training, _ = prepare_data(42)
        training, testing = prepare_data(45)
        model = train(training)
        self.assertNotEqual(model, train(original_training))
        self.assertEqual(evaluate(model, testing)["correct"], 42)


if __name__ == "__main__":
    unittest.main()
