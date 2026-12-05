.PHONY: build-ApiFunction build-RunnerFunction

build-ApiFunction:
	uv export --frozen --no-dev --no-editable --no-emit-project -o $(ARTIFACTS_DIR)/requirements.txt
	uv pip install --python-platform aarch64-manylinux_2_28 --python 3.12 --only-binary :all: --target $(ARTIFACTS_DIR) -r $(ARTIFACTS_DIR)/requirements.txt
	rm $(ARTIFACTS_DIR)/requirements.txt
	cp -r src/price_tracker $(ARTIFACTS_DIR)/

build-RunnerFunction:
	uv export --frozen --no-dev --no-editable --no-emit-project -o $(ARTIFACTS_DIR)/requirements.txt
	uv pip install --python-platform aarch64-manylinux_2_28 --python 3.12 --only-binary :all: --target $(ARTIFACTS_DIR) -r $(ARTIFACTS_DIR)/requirements.txt
	rm $(ARTIFACTS_DIR)/requirements.txt
	cp -r src/price_tracker $(ARTIFACTS_DIR)/
