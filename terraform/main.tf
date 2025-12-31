# AetherOps Infrastructure - Main Configuration

terraform {
  required_version = ">= 1.5.0"
  
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
  
  backend "gcs" {
    bucket = "aetherops-terraform-state"
    prefix = "terraform/state"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# Enable required APIs
resource "google_project_service" "required_apis" {
  for_each = toset([
    "compute.googleapis.com",
    "container.googleapis.com",
    "cloudfunctions.googleapis.com",
    "run.googleapis.com",
    "pubsub.googleapis.com",
    "aiplatform.googleapis.com",
    "cloudmonitoring.googleapis.com",
    "logging.googleapis.com",
    "secretmanager.googleapis.com",
    "bigquery.googleapis.com",
  ])
  
  service            = each.value
  disable_on_destroy = false
}

# Cloud Run service for FastAPI backend
resource "google_cloud_run_service" "api" {
  name     = "aetherops-api"
  location = var.region
  
  template {
    spec {
      containers {
        image = var.api_image
        
        env {
          name  = "GCP_PROJECT_ID"
          value = var.project_id
        }
        
        env {
          name  = "DATABASE_URL"
          value = "postgresql://${google_sql_user.db_user.name}:${random_password.db_password.result}@${google_sql_database_instance.postgres.connection_name}/${google_sql_database.database.name}"
        }
        
        resources {
          limits = {
            cpu    = "2"
            memory = "2Gi"
          }
        }
      }
      
      service_account_name = google_service_account.api_sa.email
    }
    
    metadata {
      annotations = {
        "autoscaling.knative.dev/maxScale" = "10"
        "autoscaling.knative.dev/minScale" = "1"
      }
    }
  }
  
  traffic {
    percent         = 100
    latest_revision = true
  }
  
  depends_on = [google_project_service.required_apis]
}

# Allow unauthenticated access (configure appropriately for production)
resource "google_cloud_run_service_iam_member" "api_public" {
  service  = google_cloud_run_service.api.name
  location = google_cloud_run_service.api.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# PostgreSQL database
resource "google_sql_database_instance" "postgres" {
  name             = "aetherops-db"
  database_version = "POSTGRES_14"
  region           = var.region
  
  settings {
    tier = "db-f1-micro"
    
    backup_configuration {
      enabled    = true
      start_time = "03:00"
    }
    
    ip_configuration {
      ipv4_enabled = true
      authorized_networks {
        name  = "all"
        value = "0.0.0.0/0"  # Configure appropriately for production
      }
    }
  }
  
  deletion_protection = false
}

resource "google_sql_database" "database" {
  name     = "aetherops"
  instance = google_sql_database_instance.postgres.name
}

resource "random_password" "db_password" {
  length  = 32
  special = true
}

resource "google_sql_user" "db_user" {
  name     = "aetherops"
  instance = google_sql_database_instance.postgres.name
  password = random_password.db_password.result
}

# Pub/Sub topic for monitoring alerts
resource "google_pubsub_topic" "alerts" {
  name = "cloud-monitoring-alerts"
}

resource "google_pubsub_subscription" "health_agent_sub" {
  name  = "health-agent-subscription"
  topic = google_pubsub_topic.alerts.name
  
  ack_deadline_seconds = 60
  
  push_config {
    push_endpoint = google_cloudfunctions2_function.health_agent.service_config[0].uri
  }
}

# Cloud Function for health agent
resource "google_cloudfunctions2_function" "health_agent" {
  name     = "health-agent"
  location = var.region
  
  build_config {
    runtime     = "python311"
    entry_point = "health_agent"
    
    source {
      storage_source {
        bucket = google_storage_bucket.functions_bucket.name
        object = google_storage_bucket_object.health_agent_source.name
      }
    }
  }
  
  service_config {
    max_instance_count = 10
    min_instance_count = 0
    available_memory   = "256M"
    timeout_seconds    = 60
    
    environment_variables = {
      GCP_PROJECT_ID       = var.project_id
      VERTEX_AI_LOCATION   = var.region
      API_ENDPOINT         = google_cloud_run_service.api.status[0].url
    }
    
    service_account_email = google_service_account.function_sa.email
  }
  
  event_trigger {
    trigger_region = var.region
    event_type     = "google.cloud.pubsub.topic.v1.messagePublished"
    pubsub_topic   = google_pubsub_topic.alerts.id
  }
}

# Storage bucket for Cloud Functions source
resource "google_storage_bucket" "functions_bucket" {
  name     = "${var.project_id}-functions-source"
  location = var.region
}

# Upload Cloud Function source (placeholder - would be actual zip in production)
resource "google_storage_bucket_object" "health_agent_source" {
  name   = "health-agent-source.zip"
  bucket = google_storage_bucket.functions_bucket.name
  source = "${path.module}/../cloud_functions/health_agent.zip"
}

# Service Accounts
resource "google_service_account" "api_sa" {
  account_id   = "aetherops-api"
  display_name = "AetherOps API Service Account"
}

resource "google_service_account" "function_sa" {
  account_id   = "aetherops-function"
  display_name = "AetherOps Cloud Function Service Account"
}

# IAM roles for API service account
resource "google_project_iam_member" "api_roles" {
  for_each = toset([
    "roles/compute.admin",
    "roles/container.admin",
    "roles/storage.admin",
    "roles/aiplatform.user",
    "roles/monitoring.viewer",
  ])
  
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.api_sa.email}"
}

# IAM roles for function service account
resource "google_project_iam_member" "function_roles" {
  for_each = toset([
    "roles/aiplatform.user",
    "roles/logging.logWriter",
  ])
  
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.function_sa.email}"
}

# Outputs
output "api_url" {
  value       = google_cloud_run_service.api.status[0].url
  description = "URL of the deployed API"
}

output "database_connection" {
  value       = google_sql_database_instance.postgres.connection_name
  description = "Database connection name"
  sensitive   = true
}

output "health_agent_url" {
  value       = google_cloudfunctions2_function.health_agent.service_config[0].uri
  description = "Health agent function URL"
}
