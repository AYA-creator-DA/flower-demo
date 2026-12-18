# Flower Classifier on Kubeflow and Minikube

Give this app two numbers, a flower's petal length and width in centimeters, and it predicts a flower type. The point of the project is to see how code goes from your computer to a running service, and how you can check what happened along the way.

**DevOps** is a way of working that brings software development and operations together. Here you practice it by automating tests, packaging the app, running it the same way each time, and using logs to see what it did.

## Windows quick start

Open the project folder in File Explorer, type `powershell` in the address bar and press Enter. Use a Windows copy of the project, for example `C:\flower`. Install Python 3.12 with the Windows Python launcher.

### Try the model and API with Python alone

```powershell
py -3.12 demo.py
```

Expect **95.6%**. Leave PowerShell open and visit [the sample prediction](http://127.0.0.1:8000/predict?features=1.5,0.25). Look for **setosa**. Press Ctrl+C to stop and free port 8000. This local demo trains, checks and serves the model directly. The next section runs the full Kubeflow workflow.

### Run Kubeflow from Windows PowerShell

Install Git for Windows, Minikube, kubectl and Docker Desktop for Windows. Start Docker Desktop in Linux containers mode. Docker runs the Linux environment in the background. You can use PowerShell throughout. Allow 4 CPUs and 6 GiB for Minikube. [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) · [Minikube](https://minikube.sigs.k8s.io/docs/start/) · [kubectl](https://kubernetes.io/docs/tasks/tools/install-kubectl-windows/)

If you already started the demo inside Ubuntu, finish that run there. Windows and Ubuntu keep separate Minikube settings. These steps start a fresh Windows-managed profile. Run one line at a time and stop if a command fails.

**PowerShell A** — run setup from the extracted project folder. This installs the Python tools, tests and compiles the pipeline, starts Minikube, downloads Kubeflow, builds the Docker image and starts the API. The first setup may take several minutes. If it stops, check the last error before retrying. The script uses a local copy of the manifests and extends the Argo download timeout.

```powershell
py -3.12 windows_setup.py
```

Wait for `Setup complete`. Then open the dashboard connection and leave it running.

```powershell
kubectl --context=flower-win -n kubeflow port-forward svc/ml-pipeline-ui 8080:80
```

**PowerShell B** — open a second window in the project folder. Start training and follow the link it prints. After the run succeeds, forward the API port.

```powershell
.\.venv-win\Scripts\python.exe pipeline.py run
kubectl --context=flower-win -n kubeflow port-forward svc/flower-api 8000:8000
```

Open [the dashboard](http://127.0.0.1:8080) and [the prediction](http://127.0.0.1:8000/predict?features=1.5,0.25). Give the model file a moment to refresh. For the second run, open another PowerShell in the same folder and run `.\.venv-win\Scripts\python.exe pipeline.py run --seed 45 --minimum-accuracy 1.0`. Check that publishing was skipped. Press Ctrl+C in the forwarding windows when finished and run `minikube stop -p flower-win`.

## The project in two parts

```text
On GitHub   Code change → Run tests → Compile the pipeline → Build and check the image
On Minikube Prepare data → Train → Evaluate → Publish if the model passes → Serve predictions
```

| Term | What it means in this project |
| --- | --- |
| **Git and GitHub** | Git records changes to your files. GitHub can host that history and run automated checks through GitHub Actions. A pull request is a proposal to merge a change. |
| **Continuous integration (CI)** | Check code changes automatically. On GitHub, a push or pull request runs the Python tests, compiles the pipeline, and builds the Docker image. GitHub Actions also runs a quick check that the image can execute the data preparation command. |
| **Docker image and container** | An image packages the Python runtime and our code. A container is a running instance of that image. We use the same image for training tasks and for the prediction API. |
| **Kubernetes and Minikube** | Kubernetes starts and manages containers. A cluster is the environment it manages. Minikube creates a small cluster on your computer. A pod is where Kubernetes runs a container. |
| **Kubeflow Pipelines** | Runs the machine learning steps in order on Kubernetes. Each step has a job, such as training the model. The steps can pass saved files, called artifacts, to one another. |
| **Infrastructure as code** | Describe the desired setup in a file. Here, a Kubernetes YAML file tells the cluster how to run the API, give it a stable address, and check that it responds. |
| **Continuous delivery (CD)** | Automate the steps that make a change ready to release. In this demo you start the pipeline by hand. Kubeflow checks the score and automatically publishes a model that passes. GitHub Actions handles the checks and image build on GitHub, and `make deploy` starts the API on your local cluster. |
| **Observability** | See what the system is doing. Kubeflow shows the status and logs of each task. The API has a health endpoint and reports which model answered each prediction. |

## What happens to the model

1. **Prepare the data.** Python creates 165 synthetic examples for three flower types. Each example has two measurements and a known label. The pipeline saves 120 examples for training and 45 for testing.
2. **Train.** The model learns the average petal length and width for each flower type using the training examples. Given a new flower, it picks the type with the closest average.
3. **Evaluate.** The pipeline predicts labels for the 45 test examples and compares its guesses with their known labels. Accuracy is the fraction it gets right. The separate test examples show how the model does on data it did not train on.
4. **Publish if it passes.** The default target is 85%. If the score meets the target, Kubeflow copies the model file into a Kubernetes ConfigMap, which stores a small piece of information for an app to use. The API reads that file when it answers a request. If the score is below the target, Kubeflow skips publishing.

## Try the Python code first

Open a terminal in the folder containing this README. A terminal is where you type the commands below. The `Makefile` stores shortcuts such as `make test`, so you can run a group of commands by name.

With Python 3.12 and Make installed, you can try the project without a cluster.

```bash
make test
```

Look for `Ran 3 tests` and `OK`. These tests check training and evaluation, sample predictions, and how the app handles bad input or a missing model.

## Run the full demo on Linux, macOS or WSL

### 1. Check what you need

Use a terminal on Linux, macOS, or Windows with WSL. Install Python 3.12, Git, Make, Docker, Minikube, `kubectl`, and `curl`. Start Docker before running the commands. Allow internet access for the first setup and make sure Docker can spare the 4 CPUs and 6 GiB of memory requested for the cluster. Install Git, Make, and `curl` using your system's package manager if they are missing. See the official setup guides for [Python](https://www.python.org/downloads/), [Docker](https://docs.docker.com/get-started/get-docker/), [Minikube](https://minikube.sigs.k8s.io/docs/start/), and [kubectl](https://kubernetes.io/docs/tasks/tools/).

```bash
python3 --version
docker info
minikube version
kubectl version --client
git --version
make --version
curl --version
```

Each command should show version or system information. If `docker info` says it cannot connect, start Docker and try again. If a command is missing, install that tool before continuing. `kubectl` is the command-line tool for talking to Kubernetes.

### 2. Install the Python tools and start the cluster

In terminal **A**, from the project folder, run these commands one at a time.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make cluster
make install
make deploy
```

| What you ran | What it does and what to expect |
| --- | --- |
| The two Python commands | Create a project-specific Python environment in `.venv` and install the Kubeflow tools listed in `requirements.txt`. |
| `make cluster` | Starts a local Minikube cluster named `flower-demo`. A Minikube profile is a named cluster configuration. |
| `make install` | Installs Kubeflow Pipelines and waits for its web interface and backend to be ready. The first setup can take several minutes while it downloads images. |
| `make deploy` | Builds the Docker image, loads it into Minikube, and starts the prediction API. Look for `flower-api` to finish rolling out. It can answer health checks now and will be able to predict after a model is published. |

### 3. Train and publish a model

In terminal **A**, run `make ui` and leave it open. This uses *port forwarding*, which sends traffic from a port on your computer to a service inside the cluster. Open the [Kubeflow Pipelines dashboard](http://127.0.0.1:8080) in your browser. `127.0.0.1` means your own computer, and `8080` is the port your browser connects to.

Open terminal **B**, go to the same project folder, and run this command.

```bash
make run
```

This *compiles* `pipeline.py`, meaning it turns the Python pipeline definition into a YAML file Kubeflow can read. It then submits a run and prints a link. Open the link and click **evaluate-model** in the run graph. Look at its logs for **43 out of 45 (95.6%)**. Because that clears the 85% target, **publish-model** should also succeed.

### 4. Get a prediction

Open terminal **C**, go to the project folder, and run `make api`. Leave it running to forward port `8000` to the prediction API. An API is a way for another program to ask the app for something. In this case, a browser or the command-line tool `curl` can ask for a prediction by opening a URL.

Go back to terminal **B** and send a request with a petal length of 1.5 cm and a width of 0.25 cm.

```bash
curl -fsS --retry 24 --retry-delay 5 'http://127.0.0.1:8000/predict?features=1.5,0.25'
```

The response is JSON, a text format for structured data. Look for `"flower": "setosa"` and a `model_version` value. That value identifies the model file used for the answer. You can also open the [prediction URL](http://127.0.0.1:8000/predict?features=1.5,0.25) in your browser. If it says the model is still being published, wait briefly and refresh. The `curl` command already retries while Kubernetes updates the model file.

### 5. See what happens when a model misses the target

Write down the `model_version` from the last response. Then run this in terminal **B**.

```bash
make run RUN_ARGS="--seed 45 --minimum-accuracy 1.0"
```

A *seed* is a number that lets Python generate the same synthetic examples each time you use it. Seed 45 gives this run different examples. The new model scores **93.3%**, below the new target of 100%. The run can still show **Succeeded** because it evaluated the model and followed the rule. In the graph, **publish-model** is skipped. Ask for a prediction again and compare `model_version` with the value you wrote down.

## If something gets stuck

| What you see | What to check |
| --- | --- |
| The dashboard or prediction URL will not open | Check that the terminal running `make ui` or `make api` is still open. Look for a forwarding message or an error. |
| A pipeline step turns red | Click the step in Kubeflow and read its logs. They show which command failed. |
| Setup takes a long time | Run `kubectl --context=flower-demo -n kubeflow get pods`. This lists the pods in the `kubeflow` namespace, the part of the cluster where this demo runs. |
| You want to check whether the API is alive | With `make api` running, open [the health endpoint](http://127.0.0.1:8000/health). It returns `{"status": "ok"}` when the API responds. For API logs, run `kubectl --context=flower-demo -n kubeflow logs deployment/flower-api`. |

To stop, press **Ctrl+C** in terminals **A** and **C** to close the two port forwards. Run `minikube stop -p flower-demo` to turn off the cluster and keep it for later. Use `minikube delete -p flower-demo` when you want to remove the cluster and its saved run history.

## Where to look in the code

| File | What you will find |
| --- | --- |
| [Makefile](Makefile) | The full commands behind shortcuts such as `make test` and `make deploy`. |
| [Dockerfile](Dockerfile) | The instructions Docker uses to build the image and start the API. |
| [pipeline.py](pipeline.py) | The order of the Kubeflow steps and the rule for publishing. Run `make compile` after installing the Python tools to generate `build/flower-pipeline.yaml` without starting the cluster. |
| [flower_demo/tasks.py](flower_demo/tasks.py) | The Python commands each pipeline step runs. |
| [flower_demo/model.py](flower_demo/model.py) | How the example data is made and how the model learns and predicts. |
| [flower_demo/serve.py](flower_demo/serve.py) | How the app answers health and prediction requests. |
| [k8s/serving.yaml](k8s/serving.yaml) | The Deployment keeps an API pod running. The Service gives that pod a stable address. The ConfigMap holds the model. A Role and RoleBinding give the pipeline permission to update it. |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | The checks GitHub will run after you push the project to a repository with GitHub Actions enabled. Open the repository's **Actions** tab to see each check and its output. |

## What to say in a short demo

> I built a flower classifier to show how code becomes a running service. GitHub Actions checks the code and builds the Docker image. Minikube gives me a small Kubernetes cluster on my computer. Inside that cluster, Kubeflow prepares the examples, trains a model, and checks its accuracy. When the model passes, the API starts using it. I can show the decision in the dashboard and check the model version in the prediction response.

[Standalone Kubeflow Pipelines installation](https://www.kubeflow.org/docs/components/pipelines/operator-guides/installation/) · [Minikube image loading](https://minikube.sigs.k8s.io/docs/commands/image/#minikube-image-load)
