# ============================================================
#  Quant Strategy Testing Tool – Makefile
# ============================================================
.DEFAULT_GOAL := help

PYTHON     := python3
PIP        := $(PYTHON) -m pip
PACKAGE    := quant_tool
SRC_DIR    := src
TEST_DIR   := tests
COV_DIR    := htmlcov

# ─────────────────────────────────────────────────────────────
# Setup
# ─────────────────────────────────────────────────────────────
.PHONY: install
install:  ## Install the package and all runtime dependencies
	$(PIP) install -e .

.PHONY: install-dev
install-dev:  ## Install with development (testing + linting) extras
	$(PIP) install -e ".[dev]"

# ─────────────────────────────────────────────────────────────
# Linting / Formatting  (ruff)
# ─────────────────────────────────────────────────────────────
.PHONY: lint
lint:  ## Run ruff linter (check only, no fixes)
	ruff check $(SRC_DIR) $(TEST_DIR)

.PHONY: format
format:  ## Auto-format source files with ruff
	ruff format $(SRC_DIR) $(TEST_DIR)

.PHONY: format-check
format-check:  ## Check formatting without modifying files
	ruff format --check $(SRC_DIR) $(TEST_DIR)

# ─────────────────────────────────────────────────────────────
# Testing
# ─────────────────────────────────────────────────────────────
.PHONY: test
test:  ## Run the full test suite with coverage
	pytest $(TEST_DIR)

.PHONY: test-unit
test-unit:  ## Run unit tests only
	pytest $(TEST_DIR)/unit

.PHONY: test-integration
test-integration:  ## Run integration tests only
	pytest $(TEST_DIR)/integration

.PHONY: test-fast
test-fast:  ## Run tests without coverage (faster feedback)
	pytest $(TEST_DIR) --no-cov -x

.PHONY: coverage
coverage:  ## Open HTML coverage report in the browser
	open $(COV_DIR)/index.html

# ─────────────────────────────────────────────────────────────
# Application
# ─────────────────────────────────────────────────────────────
.PHONY: run
run:  ## Launch the PySide6 UI
	$(PYTHON) -m quant_tool.ui.main_window

# ─────────────────────────────────────────────────────────────
# Database
# ─────────────────────────────────────────────────────────────
.PHONY: db-init
db-init:  ## Initialise the SQLite database schema
	$(PYTHON) -c "from quant_tool.storage.db import init_db; init_db(); print('DB initialised.')"

# ─────────────────────────────────────────────────────────────
# Maintenance
# ─────────────────────────────────────────────────────────────
.PHONY: clean
clean:  ## Remove Python cache files and build artefacts
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache $(COV_DIR) .coverage dist build *.egg-info

.PHONY: clean-cache
clean-cache:  ## Remove the OHLCV Parquet cache
	rm -rf data/cache/*.parquet

.PHONY: clean-runs
clean-runs:  ## Remove all run log directories
	rm -rf runs/*/

# ─────────────────────────────────────────────────────────────
# CI – run everything in order
# ─────────────────────────────────────────────────────────────
.PHONY: ci
ci: format-check lint test  ## Full CI pipeline: format check + lint + test

# ─────────────────────────────────────────────────────────────
# Help
# ─────────────────────────────────────────────────────────────
.PHONY: help
help:  ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'
