.PHONY: build-ApiFunction build-RunnerFunction

build-ApiFunction build-RunnerFunction:
	uv export --frozen --no-dev --no-editable -o $(ARTIFACTS_DIR)/requirements.txt
	uv pip install --no-installer-metadata --no-compile-bytecode --python-platform aarch64-manylinux2014 --python 3.12 --target $(ARTIFACTS_DIR) -r $(ARTIFACTS_DIR)/requirements.txt
	rm $(ARTIFACTS_DIR)/requirements.txt
	cp -r src/price_tracker $(ARTIFACTS_DIR)/
