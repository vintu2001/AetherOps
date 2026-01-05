# Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         User Request                         │
│                    (Natural Language)                        │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                           │
│                   (Cloud Run)                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Execution   │  │    State     │  │    Drift     │      │
│  │   Routes     │  │   Routes     │  │   Routes     │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└──────────────┬──────────────┬──────────────┬────────────────┘
               │              │              │
               ▼              ▼              ▼
┌──────────────────────────────────────────────────────────────┐
│                      Service Layer                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │   LLM    │  │   SLM    │  │   MCP    │  │   GCP    │    │
│  │ (Gemini) │  │ (Gemma)  │  │  Server  │  │  Service │    │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘    │
└──────────────┬──────────────┬──────────────┬────────────────┘
               │              │              │
               ▼              ▼              ▼
┌──────────────────────────────────────────────────────────────┐
│                    External Services                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │ Vertex   │  │   GCP    │  │Terraform │  │PostgreSQL│    │
│  │   AI     │  │   APIs   │  │          │  │          │    │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘    │
└──────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. FastAPI Backend (Cloud Run)
- **Purpose**: Central command plane
- **Responsibilities**:
  - Receive natural language requests
  - Coordinate service calls
  - Manage execution jobs
  - Provide REST API

### 2. LLM Service (Gemini 1.5 Pro)
- **Purpose**: Complex reasoning and planning
- **Responsibilities**:
  - Parse natural language intent
  - Generate execution plans
  - Create Terraform code
  - Context-aware decision making

### 3. SLM Service (Gemma-2b)
- **Purpose**: Fast, cost-efficient classification
- **Responsibilities**:
  - Alert classification
  - Traffic pattern analysis
  - Security validation
  - Quick decision making

### 4. MCP Server
- **Purpose**: Infrastructure context provider
- **Responsibilities**:
  - Fetch current GCP state
  - Cache infrastructure inventory
  - Provide context to LLM
  - Track resource changes

### 5. Health Agent (Cloud Function)
- **Purpose**: Autonomous remediation
- **Responsibilities**:
  - Receive monitoring alerts
  - Classify issues with SLM
  - Trigger auto-remediation
  - Call API for execution

## Data Flow

1. **User Request** → FastAPI receives natural language request
2. **Context Gathering** → MCP server fetches current infrastructure state
3. **Intent Parsing** → LLM analyzes request with context
4. **Plan Generation** → LLM creates detailed execution plan
5. **Security Validation** → SLM validates Terraform code
6. **Execution** → Terraform applies changes to GCP
7. **State Update** → Database records new state
8. **Monitoring** → GCP Monitoring tracks changes
9. **Auto-Remediation** → Health agent responds to alerts

## Key Design Decisions

### Why Two AI Models?

- **Gemini (LLM)**: Complex reasoning, context understanding, code generation
- **Gemma (SLM)**: Fast classification, low latency, cost-effective

### Why MCP?

- Provides real-time infrastructure context
- Enables drift detection
- Allows LLM to make informed decisions
- Reduces hallucination risk

### Why Cloud Run?

- Auto-scaling based on demand
- Pay-per-use pricing
- Managed infrastructure
- Easy deployment

## Security Considerations

1. **IAM**: Service accounts with minimal permissions
2. **Validation**: Multi-layer security checks
3. **Secrets**: Google Secret Manager integration
4. **Audit**: Complete logging of all operations
5. **Network**: VPC and firewall rules
