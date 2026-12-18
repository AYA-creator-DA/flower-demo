PROFILE := flower-demo
KFP_VERSION := 2.18.0
KFP_FETCH_TIMEOUT ?= 120s
KFP_MANIFESTS := github.com/kubeflow/pipelines/manifests/kustomize
IMAGE := flower-demo:1.0
KUBECTL := kubectl --context=$(PROFILE)
PYTHON ?= python3
SDK_PYTHON ?= .venv/bin/python
RUN_ARGS ?=

.PHONY: test compile image cluster install deploy ui run api

test:
	$(PYTHON) -m unittest discover -s tests -v

compile:
	$(SDK_PYTHON) pipeline.py compile

image:
	docker build -t $(IMAGE) .

cluster:
	minikube start -p $(PROFILE) --driver=docker --cpus=4 --memory=6144

install:
	$(KUBECTL) apply -k "$(KFP_MANIFESTS)/cluster-scoped-resources?ref=$(KFP_VERSION)&timeout=$(KFP_FETCH_TIMEOUT)"
	$(KUBECTL) wait --for=condition=Established crd/applications.app.k8s.io --timeout=120s
	$(KUBECTL) apply -k "$(KFP_MANIFESTS)/env/platform-agnostic?ref=$(KFP_VERSION)&timeout=$(KFP_FETCH_TIMEOUT)"
	$(KUBECTL) -n kubeflow rollout status deployment/mysql --timeout=10m
	$(KUBECTL) -n kubeflow rollout status deployment/ml-pipeline --timeout=10m
	$(KUBECTL) -n kubeflow rollout status deployment/ml-pipeline-ui --timeout=10m

deploy: image
	minikube -p $(PROFILE) image load --daemon --overwrite=true $(IMAGE)
	$(KUBECTL) -n kubeflow apply -f k8s/serving.yaml
	$(KUBECTL) -n kubeflow rollout restart deployment/flower-api
	$(KUBECTL) -n kubeflow rollout status deployment/flower-api --timeout=3m

ui:
	$(KUBECTL) -n kubeflow port-forward svc/ml-pipeline-ui 8080:80

run:
	$(SDK_PYTHON) pipeline.py run $(RUN_ARGS)

api:
	$(KUBECTL) -n kubeflow port-forward svc/flower-api 8000:8000
