"""
Pydantic schemas for API request/response validation
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict
from app.models.models import ExecutionStatus, ResourceType


# Execution Schemas
class ExecutionRequest(BaseModel):
    """Schema for natural language execution request"""
    request: str = Field(..., description="Natural language infrastructure request")
    user_email: Optional[str] = Field(None, description="User email for permission checking")
    dry_run: bool = Field(False, description="If true, only generate plan without executing")


class ParsedIntent(BaseModel):
    """Schema for parsed intent from LLM"""
    action: str = Field(..., description="Primary action to perform")
    resources: List[Dict[str, Any]] = Field(..., description="Resources to operate on")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Additional parameters")
    constraints: Dict[str, Any] = Field(default_factory=dict, description="Constraints and validations")


class ExecutionPlan(BaseModel):
    """Schema for execution plan"""
    steps: List[Dict[str, Any]] = Field(..., description="Ordered execution steps")
    estimated_cost: Optional[float] = Field(None, description="Estimated cost in USD")
    estimated_duration: Optional[int] = Field(None, description="Estimated duration in seconds")
    risk_level: str = Field(..., description="Risk level: low, medium, high")
    validation_results: Dict[str, Any] = Field(default_factory=dict, description="Security validation results")


class ExecutionResponse(BaseModel):
    """Schema for execution response"""
    job_id: str = Field(..., description="Unique job identifier")
    status: ExecutionStatus = Field(..., description="Current job status")
    message: str = Field(..., description="Human-readable message")
    parsed_intent: Optional[ParsedIntent] = None
    execution_plan: Optional[ExecutionPlan] = None
    
    model_config = ConfigDict(from_attributes=True)


class JobStatus(BaseModel):
    """Schema for job status query"""
    job_id: str
    status: ExecutionStatus
    user_request: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Resource Schemas
class ResourceStateSchema(BaseModel):
    """Schema for resource state"""
    resource_id: str
    resource_type: ResourceType
    resource_name: str
    project_id: str
    region: Optional[str] = None
    zone: Optional[str] = None
    current_state: Dict[str, Any]
    desired_state: Optional[Dict[str, Any]] = None
    drift_detected: bool = False
    last_checked: datetime
    
    model_config = ConfigDict(from_attributes=True)


class InventoryResponse(BaseModel):
    """Schema for inventory response"""
    total_resources: int
    resources_by_type: Dict[str, int]
    resources: List[ResourceStateSchema]


class DriftDetectionRequest(BaseModel):
    """Schema for drift detection request"""
    resource_ids: Optional[List[str]] = Field(None, description="Specific resources to check, or all if None")
    auto_correct: bool = Field(False, description="Automatically correct drift if detected")


class DriftDetectionResponse(BaseModel):
    """Schema for drift detection response"""
    total_checked: int
    drifts_detected: int
    drifted_resources: List[ResourceStateSchema]
    corrections_applied: int = 0


# Alert Schemas
class AlertEventSchema(BaseModel):
    """Schema for alert event"""
    alert_id: str
    alert_type: str
    severity: str
    resource_id: Optional[str] = None
    message: str
    slm_classification: Optional[str] = None
    auto_remediated: bool = False
    resolved: bool = False
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Cost Schemas
class CostReport(BaseModel):
    """Schema for cost report"""
    total_cost: float
    currency: str = "USD"
    period_start: datetime
    period_end: datetime
    breakdown_by_service: Dict[str, float]
    breakdown_by_resource: Dict[str, float]


# Health Schemas
class HealthCheck(BaseModel):
    """Schema for health check response"""
    status: str
    version: str
    timestamp: datetime
    services: Dict[str, str]
