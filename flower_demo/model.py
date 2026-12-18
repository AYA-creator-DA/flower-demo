import json
from pathlib import Path
from random import Random
from statistics import mean


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")


def prepare_data(seed: int):
    random = Random(seed)
    train_rows = []
    test_rows = []
    centers = {"setosa": (1.5, 0.25), "versicolor": (4.3, 1.3), "virginica": (5.6, 2.0)}
    for label, (length, width) in centers.items():
        rows = [
            (label, [max(0.05, random.gauss(length, 0.45)), max(0.05, random.gauss(width, 0.20))])
            for _ in range(55)
        ]
        train_rows.extend(rows[:40])
        test_rows.extend(rows[40:])
    return train_rows, test_rows


def train(rows):
    groups = {}
    for label, features in rows:
        groups.setdefault(label, []).append(features)
    return {label: [mean(column) for column in zip(*points)] for label, points in groups.items()}


def predict(model, features):
    return min(
        model,
        key=lambda label: sum((value - center) ** 2 for value, center in zip(features, model[label])),
    )


def evaluate(model, rows):
    correct = sum(predict(model, features) == label for label, features in rows)
    return {"accuracy": correct / len(rows), "correct": correct, "samples": len(rows)}
