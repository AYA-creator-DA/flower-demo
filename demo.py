"""Train the flower model and serve it locally with Python alone."""

from pathlib import Path
from tempfile import TemporaryDirectory

from flower_demo.model import evaluate, prepare_data, train, write_json
from flower_demo.serve import PredictionServer


def main():
    training, testing = prepare_data(seed=42)
    model = train(training)
    score = evaluate(model, testing)
    print(f"Accuracy {score['accuracy']:.1%} ({score['correct']}/{score['samples']})")
    if score["accuracy"] < 0.85:
        raise SystemExit("The model missed the 85% target.")

    with TemporaryDirectory() as directory:
        path = Path(directory) / "model.json"
        write_json(path, model)
        with PredictionServer(("127.0.0.1", 8000), path) as server:
            print("Open http://127.0.0.1:8000/predict?features=1.5,0.25")
            print("Press Ctrl+C to stop.")
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
