import argparse
import hashlib
import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from flower_demo.model import predict


class PredictionHandler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/health":
            return self.send_json(200, {"status": "ok"})
        if url.path != "/predict":
            return self.send_json(404, {"error": "Unknown endpoint"})

        try:
            query = parse_qs(url.query)
            values = [float(value) for value in query["features"][0].split(",")]
            if len(values) != 2 or any(not math.isfinite(value) or not 0 < value <= 20 for value in values):
                raise ValueError
        except (KeyError, ValueError):
            return self.send_json(400, {"error": "Provide two petal measurements in cm, from above 0 to 20."})

        try:
            model_bytes = self.server.model_path.read_bytes()
        except FileNotFoundError:
            return self.send_json(503, {"error": "Waiting for the pipeline to publish a model."})

        label = predict(json.loads(model_bytes), values)
        version = hashlib.sha256(model_bytes).hexdigest()[:12]
        return self.send_json(200, {"flower": label, "model_version": version})


class PredictionServer(ThreadingHTTPServer):
    def __init__(self, address, model_path):
        self.model_path = model_path
        super().__init__(address, PredictionHandler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Serve flower predictions over HTTP.")
    parser.add_argument("--model", type=Path, default=Path("/model/model.json"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with PredictionServer((args.host, args.port), args.model) as server:
        server.serve_forever()
