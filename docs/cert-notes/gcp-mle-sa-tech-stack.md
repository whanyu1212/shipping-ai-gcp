---
title: "GCP ML Engineer & Cloud Architect Tech Stack"
description: "Curated skills, GCP services, architecture trade-offs, and study checklist for becoming a production-ready GCP Machine Learning Engineer (PMLE), Cloud Architect (PCA), and LLMOps engineer."
order: 1
tags:
  - gcp-pca
  - gcp-pmle
  - mlops
  - llmops
  - career
---

# GCP ML Engineer & Cloud Architect Tech Stack

A living reference of the tools, GCP services, architectural trade-offs, and engineering habits required to operate as a strong **GCP Machine Learning Engineer (PMLE)**, **Solutions / Cloud Architect (PCA)**, and **LLMOps engineer**. Every pillar maps directly to hands-on deliverables in this repository's [Build & Certification Roadmap](../roadmap.md).

---

## 1. GCP Solutions / Cloud Architect (PCA) Core Stack

| Domain | Core GCP Services & Tools | Production Skills to Master | Repo Milestone |
|---|---|---|---|
| **Identity & Access (IAM)** | Cloud IAM, Workload Identity Federation (WIF), Service Accounts, Organization Policies | Keyless CI/CD via OIDC WIF (zero static JSON keys), per-branch/ref WIF conditions, resource-scoped least-privilege bindings, `iam.serviceAccountUser` scoping, separation of duties (deployer vs runtime vs planner SAs) | [PR 2 / ADR 0002](../adr/0002-wif-gcs-and-canary-serving.md) |
| **Infrastructure as Code** | Terraform (Google Provider), GCS Remote State | Reusable modules, blast-radius/cost-isolated stacks (`01-foundation`, `02-rental-tabular`, `03-llm-system`), `terraform_remote_state`, `terraform import` for brownfield adoption, `lifecycle { ignore_changes }` boundaries with CI | [Terraform Ops Guide](../terraform-operations.md) |
| **Compute & Runtime** | Cloud Run (CPU & GPU), GKE Autopilot, Compute Engine, Cloud Run Jobs | Cold-start mitigation (`startup_cpu_boost`, lean containers), concurrency tuning, scale-to-zero vs `min-instances`, container probes (`/health/live`, `/health/ready`), revision tags & canary traffic splits | PR 2, PR 5 |
| **Networking & Security** | VPC, Serverless VPC Access / Direct VPC Egress, Cloud NAT, Private Google Access, Cloud Armor, Secret Manager | Private service-to-service IAM invocation (Google OIDC ID tokens + `roles/run.invoker`), ingress controls (`INGRESS_TRAFFIC_INTERNAL_ONLY` vs public), Secret Manager rotation & runtime mounting | PR 2, PR 5 |
| **Storage & Artifacts** | Cloud Storage (GCS), Artifact Registry | Uniform bucket-level access, public-access prevention, object versioning + noncurrent lifecycle rules, Artifact Registry cleanup policies, decoupling immutable container images from model weights | PR 2 |
| **Observability & SRE** | Cloud Logging, Cloud Monitoring, Cloud Trace, OpenTelemetry | Single-line structured JSON logging with `severity` mapping, SLOs & burn-rate/5xx alert policies, distributed tracing across microservices (LLM Gateway → Tabular API), safe rollback drills | PR 1, PR 2, PR 5 |
| **FinOps & Cost Control** | Cloud Billing Budgets, Labels, Committed Use / Spot VMs | Budget threshold alerts (50/90/100%), cost allocation labels (`stack`, `workload`), scale-to-zero for dev/low-QPS APIs, isolated tear-downable GPU stacks, Spot GPUs for interruptible training | PR 2, PR 5, PR 6 |

---

## 2. Production Machine Learning Engineer (PMLE) Stack

| Domain | Core GCP Services & Tools | Production Skills to Master | Repo Milestone |
|---|---|---|---|
| **Data Ingestion & Validation** | BigQuery, Cloud Storage, Pub/Sub, Dataflow, Pandera, Pydantic v2 | Schema contracts at ingestion and serving boundaries, BigQuery partitioning/clustering, handling PII & data governance, catching bad records before training or inference | PR 1, PR 3 |
| **Feature Engineering & Skew Prevention** | scikit-learn Pipelines, Vertex AI Feature Store, BigQuery ML | Eliminating training-serving skew (deterministic encoders fitted on train only, never `pd.get_dummies` at inference), point-in-time joins to prevent target leakage, online vs offline feature parity | PR 3 |
| **Training & Experiment Tracking** | Vertex AI Custom Training, Vertex AI Vizier, MLflow, Optuna, XGBoost / LightGBM / PyTorch | Reproducible training containers (`Dockerfile.trainer`), distributed vs single-node training, hyperparameter sweeps, experiment lineage, Spot GPU checkpointing for fault tolerance | PR 1, PR 3, PR 6 |
| **ML Pipelines & Continuous Training (CT)** | Vertex AI Pipelines (KFP v2), Cloud Scheduler, Pub/Sub, Vertex ML Metadata | Containerized typed KFP v2 components, conditional model blessing (`dsl.If` metric gates), scheduled and drift-triggered retraining, artifact lineage tracking | PR 3 |
| **Model Registry & Deployment** | GCS Versioned Registry, Vertex AI Model Registry, Vertex AI Endpoints, Cloud Run, Batch Prediction | Immutable `(image, model_version)` pinning per revision, `champion`/`challenger` aliases, choosing Cloud Run vs Vertex Endpoints vs BigQuery Batch Prediction, Custom Prediction Routines | PR 2, PR 3 |
| **Monitoring & Governance** | Vertex AI Model Monitoring, Explainable AI (SHAP / Feature Attributions) | Training-serving skew detection vs prediction drift detection, automated alert-to-retrain loops, slicing evaluation across key segments to catch silent regressions | PR 3 |

---

## 3. Modern LLM & AI Systems Engineer (LLMOps) Stack

| Domain | Core GCP Services & Tools | Production Skills to Master | Repo Milestone |
|---|---|---|---|
| **Managed GenAI & Routing** | Vertex AI Gemini (`google-genai` SDK), Structured Outputs, Grounding | Enforcing Pydantic/JSON schemas at generation time, fallback routing (fast self-hosted path → frontier managed API on low confidence or schema failure), prompt versioning | PR 4, PR 5 |
| **Evals-First Engineering** | Golden Datasets, Deterministic Scorers, LLM-as-a-Judge, CI Regression Gates | Separating deterministic metrics (schema pass rate, exact/numeric accuracy, downstream MAE) from calibrated rubric judges, preventing regressions on every PR, deciding when to prompt vs RAG vs fine-tune | PR 4 |
| **High-Throughput GPU Serving** | vLLM, Cloud Run GPU (L4 / RTX PRO 6000), GKE GPU, Vertex Endpoints | Continuous batching, PagedAttention, prefix/KV caching, quantization trade-offs (BF16 vs FP8 vs AWQ), benchmarking TTFT, TPOT/ITL, throughput (tok/s), and break-even $/1M tokens vs managed APIs | PR 5 |
| **Post-Training & Distillation** | TRL, PEFT (LoRA / QLoRA), GRPO / RLVR, Vertex Custom Training / Cloud Run GPU Jobs | Teacher-student synthetic data curation with deterministic filtering, preventing train/eval contamination, LoRA SFT + verifiable-reward RL (GRPO), multi-LoRA adapter serving (`--enable-lora`) | PR 6 |
| **LLM Safety & Guardrails** | Model Armor / Cloud DLP, Custom Guardrail Middleware, OpenTelemetry | PII redaction before external calls, prompt-injection checks, input/output token budgets, per-request latency & cost telemetry | PR 5 |

---

## 4. Cross-Cutting Software & Platform Engineering Foundations

Strong GCP ML Engineers and Architects pair cloud knowledge with clean software engineering:

- **Python & Dependency Isolation:** `uv` workspaces for CPU packages, split optional extras (`serving` vs `training` vs `notebooks`), lazy imports of heavy training libraries in serving modules, and isolated GPU/CUDA `pyproject.toml` environments ([ADR 0001](../adr/0001-monorepo-architecture.md)).
- **Container Hygiene:** Multi-stage Dockerfiles, non-root runtime users, minimal OS packages (`libgomp1` only where required), zero baked credentials or model binaries, fast layer caching.
- **Interface Design:** Structural subtyping (`typing.Protocol`) for pluggable storage and data loaders so local tests swap in deterministic in-memory fakes without hitting live cloud APIs.
- **CI/CD & Supply-Chain Discipline:** Path-filtered GitHub Actions, automated linting/formatting (`ruff`), `pytest` coverage, serialized deployments (`concurrency:`), immutable SHA image tags, and automated docs-as-code publishing.

---

## 5. High-Frequency GCP Decision Matrices (PCA & PMLE)

### Serving Compute Selection

| Requirement | Recommended Service | Key Trade-off |
|---|---|---|
| Lightweight CPU model (scikit-learn / XGBoost / LightGBM), bursty traffic, need scale-to-zero | **Cloud Run (CPU)** | Lowest idle cost and fastest deploy; you manage model loading and monitoring glue |
| Managed traffic splits, built-in Vertex Model Monitoring, Explainable AI, or custom GPU autoscaling with Vertex Registry integration | **Vertex AI Endpoints** | Tight MLOps integration, higher baseline cost (no true scale-to-zero on standard GPU endpoints) |
| Self-hosted 3B–8B open-weight LLM (vLLM) with bursty or dev/benchmark traffic | **Cloud Run GPU (L4 / RTX PRO 6000)** | Scale-to-zero and fast cold starts without managing Kubernetes clusters |
| Large multi-node / multi-GPU LLM fleet, custom scheduling, disaggregated prefill/decode | **GKE Autopilot / Standard with GPUs** | Maximum control and utilization efficiency at high steady QPS; higher operational overhead |
| Offline scoring on millions of rows in BigQuery | **Vertex AI Batch Prediction / BigQuery ML** | Highest throughput per dollar; not suitable for sub-second online latency |

### Training & Experimentation Selection

| Requirement | Recommended Service | Key Trade-off |
|---|---|---|
| Fast SQL-native tabular baseline directly on BigQuery tables | **BigQuery ML (BQML)** | Zero data movement and minutes to baseline; limited custom architecture flexibility |
| Custom Python / PyTorch / XGBoost / LoRA training with full control | **Vertex AI Custom Training (Spot GPUs)** | Full framework control + Spot cost savings (60–90% off); requires checkpointing for preemption |
| Repeatable multi-step CT workflow (ingest → validate → train → bless → register) | **Vertex AI Pipelines (KFP v2)** | Serverless orchestration + built-in lineage in Vertex ML Metadata |

### Authentication & Networking Selection

| Requirement | Recommended Pattern | Why |
|---|---|---|
| GitHub Actions deploying to GCP | **Workload Identity Federation (WIF)** scoped by `repository_ref` | Short-lived OIDC tokens; eliminates leaked static `GCP_SA_KEY` JSON files |
| Service-to-service calls between Cloud Run apps | **IAM `roles/run.invoker` + Google-signed OIDC ID token** | Zero custom API keys to manage or rotate; enforced at the Cloud Run proxy layer |
| Runtime secrets (third-party API keys, DB credentials) | **Secret Manager** mounted as env/volume with per-secret `secretAccessor` | Audit-logged, versioned, never committed to git or baked into images |

---

## 6. Hands-On Mastery Checklist

Track progress as each milestone lands in this repository:

- [x] **Monorepo, lean serving deps, structured Cloud Logging, Ruff & Pytest CI** (PR 1 — [ADR 0001](../adr/0001-monorepo-architecture.md))
- [x] **Terraform layered stacks, GitHub WIF, least-privilege IAM, GCS `ModelRegistry`, probes & canary rollouts** (PR 2 — [ADR 0002](../adr/0002-wif-gcs-and-canary-serving.md))
- [x] **Docs-as-code pure Astro site with Mermaid, Pagefind search & GitHub Pages CI/CD** (Docs PR)
- [ ] **Skew-free preprocessing, Vertex AI Pipelines (KFP v2), Vertex Model Registry & Drift Monitoring** (PR 3)
- [ ] **Golden dataset, Vertex AI Gemini baseline, deterministic + judge LLM evals & CI gate** (PR 4)
- [ ] **IAM-authed LLM Gateway, vLLM on Cloud Run GPU (`03-llm-system`) & TTFT/TPOT/cost benchmarks** (PR 5)
- [ ] **LoRA SFT + GRPO verifiable-reward post-training on GCP GPUs & adapter serving** (PR 6)
