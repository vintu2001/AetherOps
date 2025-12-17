"""
Database models for AetherOps
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, JSON, Float, ForeignKey, Enum
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class ExecutionStatus(str, enum.Enum):
    """Execution status enumeration"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ResourceType(str, enum.Enum):
    """GCP resource type enumeration"""
    COMPUTE_INSTANCE = "compute_instance"
    GKE_CLUSTER = "gke_cluster"
    CLOUD_FUNCTION = "cloud_function"
    CLOUD_RUN = "cloud_run"
    STORAGE_BUCKET = "storage_bucket"
    PUBSUB_TOPIC = "pubsub_topic"
    BIGQUERY_DATASET = "bigquery_dataset"


class ExecutionJob(Base):
    """Model for tracking execution jobs"""
    __tablename__ = "execution_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(255), unique=True, index=True, nullable=False)
    user_request = Column(Text, nullable=False)
    parsed_intent = Column(JSON, nullable=True)
    execution_plan = Column(JSON, nullable=True)
    terraform_code = Column(Text, nullable=True)
    status = Column(Enum(ExecutionStatus), default=ExecutionStatus.PENDING, nullable=False)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    resources = relationship("ResourceState", back_populates="job")
    logs = relationship("ExecutionLog", back_populates="job")


class ResourceState(Base):
    """Model for tracking GCP resource state"""
    __tablename__ = "resource_states"
    
    id = Column(Integer, primary_key=True, index=True)
    resource_id = Column(String(255), unique=True, index=True, nullable=False)
    resource_type = Column(Enum(ResourceType), nullable=False)
    resource_name = Column(String(255), nullable=False)
    project_id = Column(String(255), nullable=False)
    region = Column(String(100), nullable=True)
    zone = Column(String(100), nullable=True)
    current_state = Column(JSON, nullable=False)
    desired_state = Column(JSON, nullable=True)
    drift_detected = Column(Boolean, default=False)
    last_checked = Column(DateTime, default=datetime.utcnow, nullable=False)
    job_id = Column(Integer, ForeignKey("execution_jobs.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    job = relationship("ExecutionJob", back_populates="resources")


class ExecutionLog(Base):
    """Model for execution logs"""
    __tablename__ = "execution_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("execution_jobs.id"), nullable=False)
    log_level = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    metadata = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    job = relationship("ExecutionJob", back_populates="logs")


class CostTracking(Base):
    """Model for cost tracking"""
    __tablename__ = "cost_tracking"
    
    id = Column(Integer, primary_key=True, index=True)
    resource_id = Column(String(255), nullable=False, index=True)
    service_name = Column(String(255), nullable=False)
    cost_amount = Column(Float, nullable=False)
    currency = Column(String(10), default="USD", nullable=False)
    billing_period_start = Column(DateTime, nullable=False)
    billing_period_end = Column(DateTime, nullable=False)
    metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class AlertEvent(Base):
    """Model for alert events from GCP Monitoring"""
    __tablename__ = "alert_events"
    
    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(String(255), unique=True, index=True, nullable=False)
    alert_type = Column(String(100), nullable=False)
    severity = Column(String(20), nullable=False)
    resource_id = Column(String(255), nullable=True)
    message = Column(Text, nullable=False)
    raw_data = Column(JSON, nullable=False)
    slm_classification = Column(String(100), nullable=True)
    auto_remediated = Column(Boolean, default=False)
    remediation_action = Column(JSON, nullable=True)
    resolved = Column(Boolean, default=False)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class UserPermission(Base):
    """Model for user permissions"""
    __tablename__ = "user_permissions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_email = Column(String(255), unique=True, index=True, nullable=False)
    role = Column(String(50), nullable=False)
    allowed_projects = Column(JSON, nullable=True)
    allowed_operations = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
