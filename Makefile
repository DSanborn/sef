PYTHON ?= python3
.PHONY: check test docs demo
check: test docs
	$(PYTHON) tools/release_check.py

test:
	$(PYTHON) -B -m unittest discover -s tests -v

docs:
	$(PYTHON) tools/check_docs.py

demo:
	$(PYTHON) -B examples/demo.py
