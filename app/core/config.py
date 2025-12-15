"""
Core configuration and settings for AetherOps
"""

from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application
    app_name: str = "AetherOps"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_workers: int = 4
    
    # Database
    database_url: str
    db_pool_size: int = 10
    db_max_overflow: int = 20
    
    # GCP
    gcp_project_id: str
    gcp_region: str = "us-central1"
    gcp_zone: str = "us-central1-a"
    
    # Vertex AI
    vertex_ai_location: str = "us-central1"
    vertex_ai_model: str = "gemini-1.5-pro"
    vertex_ai_temperature: float = 0.7
    vertex_ai_max_tokens: int = 2048
    vertex_ai_top_p: float = 0.95
    vertex_ai_top_k: int = 40
    
    # Gemma SLM
    gemma_model: str = "gemma-2b-it"
    gemma_temperature: float = 0.3
    gemma_max_tokens: int = 512
    
    # MCP Server
    mcp_server_host: str = "0.0.0.0"
    mcp_server_port: int = 8001
    mcp_refresh_interval: int = 300
    
    # Terraform
    terraform_workspace: str = "default"
    terraform_state_bucket: str
    terraform_lock_table: str = "terraform-locks"
    
    # Pub/Sub
    pubsub_topic_alerts: str = "cloud-monitoring-alerts"
    pubsub_subscription_health: str = "health-agent-subscription"
    
    # Cloud Functions
    cloud_function_region: str = "us-central1"
    health_agent_url: Optional[str] = None
    
    # Security
    secret_key: str
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expiration: int = 3600
    
    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 9090
    enable_tracing: bool = True
    
    # Cost Management
    cost_alert_threshold: float = 0.20
    cost_check_interval: int = 3600
    
    # Rate Limiting
    rate_limit_per_minute: int = 60
    rate_limit_per_hour: int = 1000
    
    # Cache
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl: int = 300
    
    # Feature Flags
    enable_drift_detection: bool = True
    enable_predictive_scaling: bool = True
    enable_auto_remediation: bool = True
    enable_security_validation: bool = True
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Export settings instance
settings = get_settings()
