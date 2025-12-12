# AetherOps - Intelligent Cloud Orchestrator

An AI-First approach to DevOps on Google Cloud Platform, featuring agentic infrastructure management with MCP-ADK architecture and SLM/LLM stack.

## 🚀 Overview

AetherOps transforms cloud infrastructure management by leveraging Large Language Models (LLMs) and Small Language Models (SLMs) to enable natural language-driven DevOps operations. Instead of writing manual scripts, operators can describe their intent in plain English, and the system handles the rest.

## 🏗️ Architecture

### Core Components

1. **API Layer (FastAPI)**: Central command plane that receives natural language requests
2. **Reasoning Engine (LLM)**: Google Vertex AI (Gemini 1.5 Pro) for intent parsing and execution planning
3. **State Awareness (MCP Server)**: Model Context Protocol implementation exposing GCP inventory
4. **Agentic Health Loop**: Cloud Functions + SLM for autonomous remediation

### Data Flow

```
User Request (NL) → FastAPI → LLM (Gemini) → Execution Plan → Terraform/GCP SDK
                                    ↑
                                    |
                            MCP Server (Context)
```

## ✨ Key Features

- **Natural Language to IaC**: Convert English prompts to validated Terraform plans
- **Contextual Drift Detection**: Automatic detection and correction of infrastructure drift
- **Predictive Scaling**: SLM-powered traffic analysis for preemptive scaling
- **Security Guardrails**: Validation against GCP Organization Policies
- **Autonomous Remediation**: Event-driven healing via Cloud Functions

## 🛠️ Tech Stack

- **Backend**: Python 3.11, FastAPI
- **AI/ML**: Google Vertex AI (Gemini 1.5 Pro), Gemma-2b SLM, LangChain
- **Infrastructure**: Cloud Run, Cloud Functions, Pub/Sub
- **Database**: PostgreSQL
- **IaC**: Terraform, Google Cloud SDK
- **Monitoring**: GCP Cloud Monitoring, BigQuery

## 📋 Prerequisites

- Python 3.11+
- Google Cloud Platform account with billing enabled
- Terraform 1.5+
- PostgreSQL 14+
- gcloud CLI configured

## 🚀 Quick Start

### 1. Clone and Setup

```bash
git clone https://github.com/yourusername/AetherOps.git
cd AetherOps
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure GCP

```bash
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
```

### 3. Environment Setup

```bash
cp .env.example .env
# Edit .env with your configuration
```

### 4. Database Setup

```bash
# Create PostgreSQL database
createdb aetherops

# Run migrations
alembic upgrade head
```

### 5. Run the API

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Deploy to GCP

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

## 📖 Usage Examples

### Natural Language Infrastructure Request

```bash
curl -X POST http://localhost:8000/api/v1/execute \
  -H "Content-Type: application/json" \
  -d '{
    "request": "Scale the web-tier node pool to 5 instances in us-east1 and notify me if the cost increases by 20%"
  }'
```

### Check Infrastructure State

```bash
curl http://localhost:8000/api/v1/state/inventory
```

### Drift Detection

```bash
curl -X POST http://localhost:8000/api/v1/drift/detect
```

## 🏗️ Project Structure

```
AetherOps/
├── app/
│   ├── api/              # FastAPI routes and endpoints
│   ├── core/             # Core configuration and settings
│   ├── models/           # Database models
│   ├── services/         # Business logic
│   │   ├── llm/          # LLM integration (Gemini)
│   │   ├── slm/          # SLM integration (Gemma)
│   │   ├── mcp/          # MCP server implementation
│   │   ├── terraform/    # Terraform management
│   │   └── gcp/          # GCP SDK utilities
│   └── schemas/          # Pydantic schemas
├── cloud_functions/      # GCP Cloud Functions
│   └── health_agent/     # Autonomous health monitoring
├── terraform/            # Infrastructure as Code
│   ├── modules/          # Reusable Terraform modules
│   └── environments/     # Environment-specific configs
├── tests/                # Test suite
├── scripts/              # Utility scripts
└── docs/                 # Documentation
```

## 🔒 Security

- All LLM-generated code is validated against GCP Organization Policies
- IAM permissions follow principle of least privilege
- Secrets managed via Google Secret Manager
- Audit logging enabled for all operations

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test suite
pytest tests/test_llm_service.py
```

## 📊 Monitoring

The system includes comprehensive monitoring:

- Request/response logging
- LLM token usage tracking
- Infrastructure change auditing
- Cost tracking and alerting
- Performance metrics

## 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guidelines](CONTRIBUTING.md) first.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Google Cloud Platform for Vertex AI and infrastructure
- Instalily for the MCP-ADK architecture inspiration
- The LangChain community for agent frameworks

## 📞 Support

For issues and questions:
- GitHub Issues: [Create an issue](https://github.com/yourusername/AetherOps/issues)
- Documentation: [Read the docs](./docs)

---

**Built with ❤️ for the AI-First DevOps era**
