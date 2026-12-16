"""Machine learning: the metrics of the confusion matrix, on counts known in advance."""

import pytest
from sklearn.metrics import classification_report

from app.ml.metrics import binary_metrics


def test_metrics_of_a_known_confusion_matrix() -> None:
    # 40 countries that fell by 30% or more, 30 that did not:
    # 32 found (TP), 8 missed (FN), 21 correctly left out (TN), 9 false alarms (FP).
    y_true = [1] * 32 + [1] * 8 + [0] * 21 + [0] * 9
    y_pred = [1] * 32 + [0] * 8 + [0] * 21 + [1] * 9

    metrics = binary_metrics(y_true, y_pred)

    assert (metrics.tp, metrics.fn, metrics.tn, metrics.fp) == (32, 8, 21, 9)
    assert metrics.sensitivity == pytest.approx(32 / 40)
    assert metrics.specificity == pytest.approx(21 / 30)
    assert metrics.precision == pytest.approx(32 / 41)
    assert metrics.npv == pytest.approx(21 / 29)
    assert metrics.accuracy == pytest.approx(53 / 70)


def test_metrics_agree_with_classification_report() -> None:
    y_true = [0, 0, 0, 1, 1, 1, 1, 0, 1, 0]
    y_pred = [0, 1, 0, 1, 1, 0, 1, 0, 1, 1]

    metrics = binary_metrics(y_true, y_pred)
    report = classification_report(y_true, y_pred, output_dict=True)

    assert metrics.sensitivity == pytest.approx(report["1"]["recall"])
    assert metrics.specificity == pytest.approx(report["0"]["recall"])
    assert metrics.precision == pytest.approx(report["1"]["precision"])
    assert metrics.npv == pytest.approx(report["0"]["precision"])
    assert metrics.accuracy == pytest.approx(report["accuracy"])


def test_a_model_that_always_predicts_the_larger_class() -> None:
    # The baseline when most countries fell by 30%: it never says "did not fall".
    metrics = binary_metrics([1, 1, 0, 1], [1, 1, 1, 1])

    assert (metrics.tp, metrics.tn, metrics.fp, metrics.fn) == (3, 0, 1, 0)
    assert metrics.sensitivity == 1
    assert metrics.specificity == 0
    assert metrics.npv is None  # no country predicted negative
    assert metrics.accuracy == 0.75
