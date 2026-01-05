# Deployment Guide

## Prerequisites

- GCP account with billing enabled
- `gcloud` CLI installed and configured
- Docker installed
- Terraform 1.5+

## Step 1: Configure GCP

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud auth application-default login
```

## Step 2: Build and Push Docker Image

```bash
# Build the image
docker build -t gcr.io/YOUR_PROJECT_ID/aetherops-api:latest .

# Push to Google Container Registry
docker push gcr.io/YOUR_PROJECT_ID/aetherops-api:latest
```

## Step 3: Deploy Infrastructure with Terraform

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your values

terraform init
terraform plan
terraform apply
```

## Step 4: Deploy Cloud Function

```bash
cd cloud_functions/health_agent
zip -r ../health_agent.zip .
cd ../..

gcloud functions deploy health-agent \
  --gen2 \
  --runtime=python311 \
  --region=us-central1 \
  --source=cloud_functions/health_agent.zip \
  --entry-point=health_agent \
  --trigger-topic=cloud-monitoring-alerts
```

## Step 5: Verify Deployment

```bash
# Get the API URL
terraform output api_url

# Test the API
curl $(terraform output -raw api_url)/api/v1/health
```

## Environment Variables

Make sure to set these in Cloud Run:

- `GCP_PROJECT_ID`
- `DATABASE_URL`
- `VERTEX_AI_LOCATION`
- All other variables from `.env.example`

## Monitoring

- Check Cloud Run logs: `gcloud run services logs read aetherops-api`
- Check Cloud Function logs: `gcloud functions logs read health-agent`
- View metrics in GCP Console

## Troubleshooting

### API not responding
- Check Cloud Run logs
- Verify environment variables are set
- Ensure database is accessible

### Cloud Function not triggering
- Verify Pub/Sub topic exists
- Check IAM permissions
- Review function logs
