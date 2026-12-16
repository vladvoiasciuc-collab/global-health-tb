"""The metrics of a binary classifier, from its confusion matrix.

With the positive class (1) being "TB incidence fell by at least the
threshold (30% by default) between 2000-2004 and 2015-2019":
sensitivity = TP / (TP + FN), specificity = TN / (TN + FP),
precision (PPV) = TP / (TP + FP), NPV = TN / (TN + FN),
accuracy = (TP + TN) / total.
"""

from collections.abc import Sequence

from sklearn.metrics import confusion_matrix

from app.domain import BinaryMetrics


def binary_metrics(y_true: Sequence[int], y_pred: Sequence[int]) -> BinaryMetrics:
    # labels=[0, 1] keeps the matrix 2 x 2 even when a model predicts only
    # one class (the baseline does), so ravel() gives 4 values.
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return BinaryMetrics(
        tp=int(tp),
        tn=int(tn),
        fp=int(fp),
        fn=int(fn),
        sensitivity=_ratio(tp, tp + fn),
        specificity=_ratio(tn, tn + fp),
        precision=_ratio(tp, tp + fp),  # PPV
        npv=_ratio(tn, tn + fn),
        accuracy=_ratio(tp + tn, tp + tn + fp + fn),
    )


def _ratio(part: int, whole: int) -> float | None:
    """None instead of a division by zero, e.g. precision with no positive
    predictions."""
    return float(part / whole) if whole else None
