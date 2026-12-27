import threading
import time
from unittest import mock

from django.test import SimpleTestCase, TestCase

from newslens_predict import InvalidArticle

from . import services
from .constants import CATEGORIES
from .models import ModelVersion
from .services import ModelNotReady, PredictionError, classify, get_active_model_version


def good_result(category="Sports"):
    """A correct result: one category at 0.94, six at 0.01 (sums to exactly 1)."""
    probabilities = {name: 0.01 for name in CATEGORIES}
    probabilities[category] = 0.94
    return {
        "category": category, "confidence": 0.94, "probabilities": probabilities,
        "word_count": 60, "warnings": [],
    }


class StubPredictor:
    categories = CATEGORIES

    def __init__(self, result=None, error=None):
        self.result, self.error, self.calls = result, error, []

    def predict(self, text, model="lstm"):
        self.calls.append(model)
        if self.error:
            raise self.error
        return self.result


class ServiceTestCase(SimpleTestCase):
    def setUp(self):
        services._predictor = None
        services._models_used.clear()
        self.addCleanup(setattr, services, "_predictor", None)

    def use(self, stub):
        patcher = mock.patch.object(services, "get_predictor", return_value=stub)
        patcher.start()
        self.addCleanup(patcher.stop)
        return stub


class GetPredictorTests(ServiceTestCase):
    def test_created_once_and_from_base_dir(self):
        with mock.patch.object(services, "NewsLensPredictor") as cls:
            first, second = services.get_predictor(), services.get_predictor()
        self.assertIs(first, second)
        cls.assert_called_once()
        model_dir = cls.call_args.args[0]
        self.assertTrue(model_dir.is_absolute())
        self.assertEqual(model_dir.parts[-2:], ("ml_artifacts", "model"))

    def test_created_once_even_with_many_threads(self):
        def slow_constructor(path):
            time.sleep(0.2)  # give other threads time to arrive
            return object()

        with mock.patch.object(services, "NewsLensPredictor", side_effect=slow_constructor) as cls:
            results = []
            threads = [threading.Thread(target=lambda: results.append(services.get_predictor())) for _ in range(8)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(cls.call_count, 1)
        self.assertEqual(len({id(r) for r in results}), 1)


class ClassifyTests(ServiceTestCase):
    def test_good_result_is_returned(self):
        stub = self.use(StubPredictor(result=good_result()))
        self.assertEqual(classify("লেখা", model="lr")["category"], "Sports")
        self.assertEqual(stub.calls, ["lr"])

    def test_unknown_model_is_a_value_error(self):
        self.use(StubPredictor(result=good_result()))
        with self.assertRaises(ValueError):
            classify("লেখা", model="gpt")

    def test_invalid_article_passes_through(self):
        self.use(StubPredictor(error=InvalidArticle("No Bangla words were found.")))
        with self.assertRaises(InvalidArticle):
            classify("hello world")

    def test_lstm_failure_is_prediction_error_and_never_falls_back_to_lr(self):
        stub = self.use(StubPredictor(error=RuntimeError("torch exploded")))
        with self.assertLogs("predictor", level="ERROR"):
            with self.assertRaises(PredictionError) as caught:
                classify("লেখা", model="lstm")
        self.assertEqual(stub.calls, ["lstm"])  # lr was never tried
        self.assertIsInstance(caught.exception.__cause__, RuntimeError)

    def test_failure_log_does_not_contain_the_article_text(self):
        self.use(StubPredictor(error=RuntimeError("boom")))
        secret = "গোপন-নিবন্ধ-লেখা"
        with self.assertLogs("predictor", level="ERROR") as logs:
            with self.assertRaises(PredictionError):
                classify(secret)
        self.assertNotIn(secret, "\n".join(logs.output))

    def test_first_prediction_time_is_logged_once_per_model(self):
        self.use(StubPredictor(result=good_result()))
        with self.assertLogs("predictor", level="INFO") as logs:
            classify("লেখা")
            classify("লেখা")
        self.assertEqual(len([line for line in logs.output if "First lstm prediction" in line]), 1)


class ValidateResultTests(ServiceTestCase):
    def check(self, mutate):
        result = good_result()
        mutate(result)
        self.use(StubPredictor(result=result))
        with self.assertLogs("predictor", level="ERROR"):
            with self.assertRaises(PredictionError):
                classify("লেখা")

    def test_each_kind_of_wrong_result_is_rejected(self):
        cases = {
            "extra key": lambda r: r.update(extra=1),
            "missing key": lambda r: r.pop("warnings"),
            "six categories": lambda r: r["probabilities"].pop("Crime"),
            "unknown category name": lambda r: r["probabilities"].update({"Politics": r["probabilities"].pop("Crime")}),
            "probability above 1": lambda r: r["probabilities"].update(Sports=1.2),
            "negative probability": lambda r: r["probabilities"].update(Crime=-0.01),
            "sum is not 1": lambda r: r["probabilities"].update(Crime=0.2),
            "category is not the maximum": lambda r: r.update(category="Crime"),
            "category not in probabilities": lambda r: r.update(category="Politics"),
            "confidence mismatch": lambda r: r.update(confidence=0.5),
            "confidence is text": lambda r: r.update(confidence="0.94"),
            "word_count zero": lambda r: r.update(word_count=0),
            "word_count float": lambda r: r.update(word_count=60.0),
            "word_count bool": lambda r: r.update(word_count=True),
            "warnings not a list": lambda r: r.update(warnings="short"),
            "warning not text": lambda r: r.update(warnings=[1]),
        }
        for label, mutate in cases.items():
            with self.subTest(label):
                self.check(mutate)

    def test_rounding_tolerance_is_accepted(self):
        result = good_result()
        result["probabilities"]["Crime"] = 0.0101  # sum 1.0001, inside 1e-3
        self.use(StubPredictor(result=result))
        classify("লেখা")


class ActiveModelVersionTests(TestCase):
    def make(self, kind, active):
        return ModelVersion.objects.create(
            name=f"{kind} model", kind=kind, test_accuracy=0.5, test_macro_f1=0.5, fresh_accuracy=0.5,
            fresh_macro_f1=0.5, artifact_sha256="0" * 64, is_active=active,
        )

    def test_returns_the_active_one(self):
        self.make("lstm", False)
        active = self.make("lstm", True)
        self.assertEqual(get_active_model_version("lstm"), active)

    def test_missing_active_version_is_model_not_ready(self):
        self.make("lr", True)
        with self.assertRaises(ModelNotReady):
            get_active_model_version("lstm")
