"""Prepare the local flower-win cluster from a Windows project copy."""

import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PYTHON = ROOT / ".venv-win/Scripts/python.exe"
KFP = ROOT / "build/kfp"
IMAGE = "flower-demo:1.0"


def run(*args):
    print(">", *args, flush=True)
    subprocess.run(args, check=True, cwd=ROOT)


def manifests():
    if not (KFP / ".git").is_dir():
        run("git", "clone", "--depth", "1", "--branch", "2.18.0", "--sparse",
            "https://github.com/kubeflow/pipelines.git", KFP)
    run("git", "-C", KFP, "sparse-checkout", "set", "manifests/kustomize")
    folder = KFP / "manifests/kustomize"
    for path in folder.rglob("kustomization.yaml"):
        original = path.read_bytes()
        updated = re.sub(rb'(argo-workflows/[^\s]*?ref=v4\.1\.6)(?![&\d])',
                         rb'\g<1>&timeout=180s', original)
        if original != updated:
            path.write_bytes(updated)
    return folder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memory", type=int, default=5000, help="Minikube memory in MiB")
    args = parser.parse_args()
    for tool in ("git", "docker", "minikube", "kubectl"):
        if not shutil.which(tool):
            raise SystemExit(f"Install {tool} and reopen PowerShell.")
    if subprocess.check_output(["docker", "info", "--format", "{{.OSType}}"], text=True).strip() != "linux":
        raise SystemExit("Switch Docker Desktop to Linux containers.")
    if not PYTHON.exists():
        run(sys.executable, "-m", "venv", ".venv-win")
    run(PYTHON, "-m", "pip", "install", "-r", "requirements.txt")
    run(PYTHON, "-m", "unittest", "discover", "-s", "tests", "-v")
    run(PYTHON, "pipeline.py", "compile")
    run("minikube", "start", "-p", "flower-win", "--driver=docker", "--cpus=4", f"--memory={args.memory}")
    folder = manifests()
    kubectl = ["kubectl", "--context=flower-win"]
    namespace = [*kubectl, "-n", "kubeflow"]
    run(*kubectl, "apply", "-k", folder / "cluster-scoped-resources")
    run(*kubectl, "wait", "--for=condition=Established", "crd/applications.app.k8s.io", "--timeout=120s")
    run(*kubectl, "apply", "-k", folder / "env/platform-agnostic")
    for service in ("mysql", "ml-pipeline", "ml-pipeline-ui"):
        run(*namespace, "rollout", "status", "deployment/" + service, "--timeout=10m")
    run("docker", "build", "-t", IMAGE, ".")
    run("minikube", "-p", "flower-win", "image", "load", "--daemon", "--overwrite=true", IMAGE)
    run(*namespace, "apply", "-f", "k8s/serving.yaml")
    run(*namespace, "rollout", "restart", "deployment/flower-api")
    run(*namespace, "rollout", "status", "deployment/flower-api", "--timeout=3m")
    print("Setup complete. Open the dashboard connection as described in README.md.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"Setup stopped at {error.cmd[0]}. Check the error above before retrying.")
