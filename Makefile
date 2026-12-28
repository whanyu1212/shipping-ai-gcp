.PHONY: help sync lint format test test-cov serve-rental train-rental docker-rental tf-fmt tf-validate docs-dev docs-build

help:
	@echo "shipping-ai-gcp monorepo targets:"
	@echo "  make sync          Install all CPU workspace & dev dependencies with uv"
	@echo "  make lint          Run ruff lint & format checks across the repo"
	@echo "  make format        Auto-format code with ruff"
	@echo "  make test          Run pytest suite across libs/ and workloads/"
	@echo "  make test-cov      Run pytest with coverage report"
	@echo "  make serve-rental  Run rental_tabular FastAPI server locally"
	@echo "  make train-rental  Run rental_tabular training orchestrator"
	@echo "  make docker-rental Build lean serving image for rental_tabular"
	@echo "  make tf-fmt        Check Terraform formatting across infra/terraform"
	@echo "  make tf-validate   Init (no backend) and validate Terraform stacks"
	@echo "  make docs-dev      Run pure Astro docs site locally"
	@echo "  make docs-build    Type-check, build Astro docs site & generate Pagefind index"

sync:
	uv sync --all-extras

lint:
	uv run ruff check libs workloads
	uv run ruff format --check libs workloads

format:
	uv run ruff check --fix libs workloads
	uv run ruff format libs workloads

test:
	uv run pytest -v

test-cov:
	uv run pytest -v --cov=platform_common --cov=rental_prediction --cov-report=term-missing

serve-rental:
	cd workloads/rental_tabular && uv run uvicorn rental_prediction.api.main:app --reload --port 8000

train-rental:
	uv run python workloads/rental_tabular/scripts/train_orchestrator.py \
		--model-type both \
		--n-trials 20 \
		--data-path workloads/rental_tabular/data/rent_apartments.csv \
		--registry-path workloads/rental_tabular/models \
		--output artifacts/training_report.json

docker-rental:
	docker build -f workloads/rental_tabular/Dockerfile -t rental-prediction-api:local .

tf-fmt:
	terraform fmt -check -recursive infra/terraform

tf-validate:
	@for stack in infra/terraform/stacks/01-foundation infra/terraform/stacks/02-rental-tabular; do \
		echo "=== Validating $$stack ==="; \
		(cd "$$stack" && terraform init -backend=false -input=false && terraform validate) || exit 1; \
	done

docs-dev:
	cd website && pnpm run dev

docs-build:
	cd website && pnpm run build
