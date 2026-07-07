# MediAI infrastructure skeleton (AWS EKS example).
#
# This is a STARTING POINT, not a turnkey apply. It provisions a VPC, an EKS cluster with a
# CPU node group (API/web) and a separate GPU node group (vLLM/MedGemma), plus managed Postgres
# and Redis. Review sizing, security groups, IAM, encryption, and compliance controls with your
# cloud/security team before use. Deploying real PHI requires legal/clinical sign-off.

terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  # backend "s3" { ... }   # use a remote, locked state backend in real use
}

provider "aws" {
  region = var.region
}

# ── Network ──────────────────────────────────────────────────────────────────
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.0"

  name = "${var.project}-vpc"
  cidr = "10.0.0.0/16"

  azs             = var.azs
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24"]

  enable_nat_gateway = true
  single_nat_gateway = true
  tags               = var.tags
}

# ── EKS cluster + node groups ────────────────────────────────────────────────
module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.0"

  cluster_name    = "${var.project}-eks"
  cluster_version = "1.30"

  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets

  eks_managed_node_groups = {
    # CPU pool: API, web, datastores. Scales with the HPA.
    cpu = {
      instance_types = ["m6i.large"]
      min_size       = 2
      max_size       = 10
      desired_size   = 2
      labels         = { workload = "cpu" }
    }
    # GPU pool: vLLM (MedGemma) + optional MedSigLIP/MedCPT servers. Tainted so only GPU workloads
    # (with matching tolerations, see k8s/50-vllm-gpu.yaml) land here.
    gpu = {
      instance_types = [var.gpu_instance_type] # e.g. g5.xlarge (A10G) or g6.xlarge (L4)
      min_size       = 0                        # scale to zero when idle — GPUs are expensive
      max_size       = 2
      desired_size   = 0
      labels         = { workload = "gpu" }
      taints = [{
        key    = "nvidia.com/gpu"
        value  = "true"
        effect = "NO_SCHEDULE"
      }]
    }
  }
  tags = var.tags
}

# ── Managed data services ────────────────────────────────────────────────────
resource "aws_db_instance" "postgres" {
  identifier            = "${var.project}-pg"
  engine                = "postgres"
  engine_version        = "16"
  instance_class        = "db.t3.medium"
  allocated_storage     = 20
  storage_encrypted     = true
  db_name               = "mediai"
  username              = "mediai"
  password              = var.db_password   # source from a secret manager, not tfvars
  skip_final_snapshot   = true
  publicly_accessible   = false
  vpc_security_group_ids = []               # attach an app-scoped SG
  tags                  = var.tags
}

resource "aws_elasticache_cluster" "redis" {
  cluster_id           = "${var.project}-redis"
  engine               = "redis"
  node_type            = "cache.t3.micro"
  num_cache_nodes      = 1
  parameter_group_name = "default.redis7"
  tags                 = var.tags
}

# Object storage for uploads/artifacts (encrypted, private).
resource "aws_s3_bucket" "artifacts" {
  bucket = "${var.project}-artifacts"
  tags   = var.tags
}

resource "aws_s3_bucket_server_side_encryption_configuration" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}

resource "aws_s3_bucket_public_access_block" "artifacts" {
  bucket                  = aws_s3_bucket.artifacts.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
