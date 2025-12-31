variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "region" {
  description = "GCP Region"
  type        = string
  default     = "us-central1"
}

variable "api_image" {
  description = "Docker image for the API"
  type        = string
  default     = "gcr.io/PROJECT_ID/aetherops-api:latest"
}
