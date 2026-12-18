"""Compile and submit the flower demo to standalone Kubeflow Pipelines."""

import argparse
from pathlib import Path
from time import strftime

from kfp import Client, compiler, dsl, kubernetes

IMAGE = "flower-demo:1.0"
PACKAGE = Path("build/flower-pipeline.yaml")


@dsl.container_component
def prepare_data(seed: int, training: dsl.Output[dsl.Dataset], testing: dsl.Output[dsl.Dataset]):
    return dsl.ContainerSpec(
        image=IMAGE,
        command=["python", "-m", "flower_demo.tasks", "prepare"],
        args=["--seed", seed, "--training", training.path, "--testing", testing.path],
    )


@dsl.container_component
def train_model(training: dsl.Input[dsl.Dataset], model: dsl.Output[dsl.Model]):
    return dsl.ContainerSpec(
        image=IMAGE,
        command=["python", "-m", "flower_demo.tasks", "train"],
        args=["--training", training.path, "--model", model.path],
    )


@dsl.container_component
def evaluate_model(
    model: dsl.Input[dsl.Model],
    testing: dsl.Input[dsl.Dataset],
    report: dsl.Output[dsl.Artifact],
    accuracy: dsl.OutputPath(float),
):
    return dsl.ContainerSpec(
        image=IMAGE,
        command=["python", "-m", "flower_demo.tasks", "evaluate"],
        args=[
            "--model", model.path, "--testing", testing.path,
            "--report", report.path, "--accuracy", accuracy,
        ],
    )


@dsl.container_component
def publish_model(model: dsl.Input[dsl.Model]):
    return dsl.ContainerSpec(
        image=IMAGE,
        command=["python", "-m", "flower_demo.tasks", "publish"],
        args=["--model", model.path],
    )


@dsl.pipeline(name="flower-demo", description="Train and publish a small flower classifier.")
def flower_pipeline(seed: int = 42, minimum_accuracy: float = 0.85):
    data = prepare_data(seed=seed)
    training = train_model(training=data.outputs["training"])
    evaluation = evaluate_model(model=training.outputs["model"], testing=data.outputs["testing"])
    with dsl.If(evaluation.outputs["accuracy"] >= minimum_accuracy, name="accuracy-gate"):
        publish = publish_model(model=training.outputs["model"])

    for task in (data, training, evaluation, publish):
        task.set_caching_options(False)
        kubernetes.set_image_pull_policy(task, "Never")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("compile")
    run = commands.add_parser("run")
    run.add_argument("--host", default="http://127.0.0.1:8080")
    run.add_argument("--seed", type=int, default=42)
    run.add_argument("--minimum-accuracy", type=float, default=0.85)
    args = parser.parse_args()

    if args.command == "run" and not 0 <= args.minimum_accuracy <= 1:
        parser.error("--minimum-accuracy must be between 0 and 1.")

    PACKAGE.parent.mkdir(exist_ok=True)
    compiler.Compiler().compile(flower_pipeline, str(PACKAGE))
    print(f"Compiled {PACKAGE}", flush=True)
    if args.command == "run":
        client = Client(host=args.host)
        run = client.create_run_from_pipeline_package(
            str(PACKAGE),
            arguments={"seed": args.seed, "minimum_accuracy": args.minimum_accuracy},
            run_name=strftime("flower-demo-%Y%m%d-%H%M%S"),
            experiment_name="Flower demo",
            service_account="pipeline-runner",
        )
        print(f"Watch the run at {args.host}/#/runs/details/{run.run_id}", flush=True)
        result = run.wait_for_run_completion(timeout=900)
        print(f"Pipeline status is {result.state}.")
        if result.state.lower() != "succeeded":
            raise SystemExit(1)


if __name__ == "__main__":
    main()
