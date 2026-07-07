variable "project" {
  type    = string
  default = "mediai"
}

variable "region" {
  type    = string
  default = "us-east-1"
}

variable "azs" {
  type    = list(string)
  default = ["us-east-1a", "us-east-1b"]
}

variable "gpu_instance_type" {
  type        = string
  default     = "g6.xlarge" # NVIDIA L4, ~24 GB — fits MedGemma 4B comfortably
  description = "GPU instance type for the vLLM/MedGemma node pool"
}

variable "db_password" {
  type        = string
  sensitive   = true
  description = "Postgres master password — inject from a secret manager, never commit"
}

variable "tags" {
  type = map(string)
  default = {
    project = "mediai"
    env     = "staging"
    note    = "research-prototype-not-a-medical-device"
  }
}
