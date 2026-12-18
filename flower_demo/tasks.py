"""Commands executed by the four Kubeflow pipeline steps."""

import argparse
import hashlib
import json
from pathlib import Path
import ssl
from urllib.request import Request, urlopen

from flower_demo.model import evaluate, prepare_data, train, write_json


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def prepare_task(args):
    train_rows, test_rows = prepare_data(args.seed)
    write_json(args.training, train_rows)
    write_json(args.testing, test_rows)
    print(f"Created {len(train_rows)} training rows and {len(test_rows)} test rows.")


def train_task(args):
    model = train(read_json(args.training))
    write_json(args.model, model)
    print(f"Learned the average petal measurements for {len(model)} flower types.")


def evaluate_task(args):
    report = evaluate(read_json(args.model), read_json(args.testing))
    write_json(args.report, report)
    write_json(args.accuracy, report["accuracy"])
    print(f"Accuracy {report['accuracy']:.1%} ({report['correct']}/{report['samples']}).")


def publish_task(args):
    credentials = Path("/var/run/secrets/kubernetes.io/serviceaccount")
    token = (credentials / "token").read_text().strip()
    namespace = (credentials / "namespace").read_text().strip()
    model = args.model.read_text(encoding="utf-8")
    version = hashlib.sha256(model.encode()).hexdigest()[:12]
    request = Request(
        f"https://kubernetes.default.svc/api/v1/namespaces/{namespace}/configmaps/flower-model",
        data=json.dumps({"data": {"model.json": model}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/merge-patch+json"},
        method="PATCH",
    )
    context = ssl.create_default_context(cafile=str(credentials / "ca.crt"))
    with urlopen(request, context=context, timeout=15) as response:
        print(f"Published model {version} to flower-model (HTTP {response.status}).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)

    prepare = commands.add_parser("prepare")
    prepare.add_argument("--seed", type=int, default=42)
    prepare.add_argument("--training", required=True, type=Path)
    prepare.add_argument("--testing", required=True, type=Path)
    prepare.set_defaults(run=prepare_task)

    training = commands.add_parser("train")
    training.add_argument("--training", required=True, type=Path)
    training.add_argument("--model", required=True, type=Path)
    training.set_defaults(run=train_task)

    evaluation = commands.add_parser("evaluate")
    evaluation.add_argument("--model", required=True, type=Path)
    evaluation.add_argument("--testing", required=True, type=Path)
    evaluation.add_argument("--report", required=True, type=Path)
    evaluation.add_argument("--accuracy", required=True, type=Path)
    evaluation.set_defaults(run=evaluate_task)

    publish = commands.add_parser("publish")
    publish.add_argument("--model", required=True, type=Path)
    publish.set_defaults(run=publish_task)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
