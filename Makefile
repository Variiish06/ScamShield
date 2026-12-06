PY ?= $(if $(wildcard .venv/Scripts/python.exe),.venv/Scripts/python.exe,.venv/bin/python)
export PYTHONPATH := src

setup:
	python -m venv .venv
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
	$(PY) -m pip install -r requirements.txt

models:
	$(PY) -m scamshield.download_models

data:
	$(PY) -m scamshield.data.build_dataset
	$(PY) -m scamshield.data.validate
	$(PY) -m scamshield.data.make_card

train:
	$(PY) -m scamshield.models.baseline
	$(PY) -m scamshield.models.train_transformer

eval:
	$(PY) -m scamshield.evaluate

app:
	$(PY) -m scamshield.api.serve

test:
	$(PY) -m pytest -q tests

.PHONY: setup models data train eval app test
