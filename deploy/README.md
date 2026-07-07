# MediAI deployment (Phase 6)

Infrastructure scaffolding for running MediAI as a multi-tenant platform. **These are starting
points, not turnkey production configs** — review security, IAM, encryption, networking, and
compliance with your cloud/security/legal teams first. MediAI is a research prototype, **not an
FDA-cleared device**; deploying real PHI requires sign-off.

## Layout

```
deploy/
├── k8s/            # Kubernetes manifests (apply in numeric order)
│   ├── 00-namespace.yaml
│   ├── 10-config.yaml      # ConfigMap + DEV secret placeholder (use a secret manager!)
│   ├── 20-datastores.yaml  # Postgres/Redis/Qdrant in-cluster (prefer managed in prod)
│   ├── 30-api.yaml         # CPU API Deployment + Service
│   ├── 40-web.yaml         # Next.js web Deployment + Service
│   ├── 50-vllm-gpu.yaml    # GPU inference (MedGemma) — GPU node pool only
│   ├── 60-hpa.yaml         # HPA for the CPU API tier
│   └── 70-ingress.yaml     # TLS ingress (/api → API, / → web)
└── terraform/      # AWS EKS example: VPC + CPU/GPU node groups + RDS + ElastiCache + S3
```

## Kubernetes (CPU-only first)

```bash
kubectl apply -f deploy/k8s/00-namespace.yaml
# Replace the placeholder secret with a real one from your secret manager before this:
kubectl apply -f deploy/k8s/10-config.yaml
kubectl apply -f deploy/k8s/20-datastores.yaml
kubectl apply -f deploy/k8s/30-api.yaml -f deploy/k8s/40-web.yaml
kubectl apply -f deploy/k8s/60-hpa.yaml -f deploy/k8s/70-ingress.yaml
```

The whole stack runs **without any GPU** — Phases 1–6 default to the CPU implementations.

## Enabling the GPU models (Phase 2/3/5)

1. Provision a GPU node pool (see `terraform/` — the `gpu` managed node group; scales to zero when
   idle) with the NVIDIA device plugin installed.
2. `kubectl apply -f deploy/k8s/50-vllm-gpu.yaml` (accept the MedGemma HAI-DEF license on Hugging
   Face and set `HUGGING_FACE_HUB_TOKEN` in the secret first).
3. Flip the backends in `10-config.yaml` and restart the API:
   `MEDIAI_REASONING_BACKEND=vllm`, `MEDIAI_RAG_GENERATOR=vllm`, `MEDIAI_RAG_EMBEDDER=medcpt`,
   `MEDIAI_IMAGING_BACKEND=medsiglip`.

Because CPU (API) and GPU (inference) are separate tiers with separate autoscaling, you scale the
expensive GPU pool independently of API traffic.

## Terraform

```bash
cd deploy/terraform
terraform init
terraform plan  -var="db_password=$(op read op://vault/mediai/db)"   # inject from a secret manager
terraform apply -var="db_password=..."
```

Uses the community `vpc` and `eks` modules. The GPU node group is **tainted** (`nvidia.com/gpu`) so
only tolerating workloads (the vLLM Deployment) schedule there.

## Compliance controls shipped in the app

- **Append-only audit log** (`/admin/audit`, admin-only) — records logins, report creation, erasure.
- **Right-to-erasure** — `DELETE /patients/{id}` and `DELETE /reports/{id}` purge derived data too.
- **Multi-tenant** — JWTs carry a `tenant`; audit is tenant-scoped.
- **Rate limiting** — per-client token bucket middleware (Redis-backed in prod).
- **Security headers** — HSTS, X-Frame-Options, nosniff, Referrer-Policy, Permissions-Policy.
- **Metrics** — Prometheus text at `/metrics`.
- **Interoperability** — FHIR R4 (`/reports/{id}/fhir`) and HL7 v2 ORU (`/reports/{id}/hl7`).

Still required before real clinical use: a real IdP (replace the demo auth stub), TLS everywhere,
KMS-backed encryption at rest, a WORM audit store, BAA/DPA with vendors, and clinical validation.
