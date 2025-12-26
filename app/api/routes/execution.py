"""
Execution API Routes
Handles natural language infrastructure requests
"""

import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.schemas.schemas import ExecutionRequest, ExecutionResponse, JobStatus
from app.models.models import ExecutionJob, ExecutionStatus
from app.services.llm.gemini_service import get_llm_service
from app.services.slm.gemma_service import get_slm_service
from app.services.mcp.server import get_mcp_server
from app.services.terraform.terraform_service import get_terraform_service
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post("/execute", response_model=ExecutionResponse)
async def execute_request(request: ExecutionRequest, background_tasks: BackgroundTasks):
    """
    Execute a natural language infrastructure request
    
    This endpoint:
    1. Parses the natural language request using LLM
    2. Gets current infrastructure context from MCP server
    3. Generates execution plan
    4. Validates security with SLM
    5. Generates and executes Terraform code (if not dry_run)
    """
    logger.info("Received execution request", request=request.request, dry_run=request.dry_run)
    
    try:
        # Generate unique job ID
        job_id = str(uuid.uuid4())
        
        # Get services
        llm_service = get_llm_service()
        slm_service = get_slm_service()
        mcp_server = get_mcp_server()
        
        # Get current infrastructure context
        context = await mcp_server.get_full_inventory()
        
        # Parse intent using LLM
        parsed_intent = await llm_service.parse_intent(request.request, context)
        
        # Generate execution plan
        execution_plan = await llm_service.generate_execution_plan(parsed_intent, context)
        
        # Generate Terraform code
        terraform_code = await llm_service.generate_terraform_code(execution_plan, parsed_intent)
        
        # Validate security with SLM
        security_validation = await slm_service.validate_terraform_security(terraform_code)
        
        if not security_validation.get("passed") and not request.dry_run:
            logger.warning("Security validation failed", issues=security_validation.get("issues"))
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Security validation failed",
                    "issues": security_validation.get("issues")
                }
            )
        
        # Create job record (in a real implementation, this would use the database)
        job_data = {
            "job_id": job_id,
            "user_request": request.request,
            "parsed_intent": parsed_intent.model_dump(),
            "execution_plan": execution_plan.model_dump(),
            "terraform_code": terraform_code,
            "status": ExecutionStatus.PENDING if not request.dry_run else ExecutionStatus.COMPLETED,
        }
        
        if not request.dry_run:
            # Execute in background
            background_tasks.add_task(
                execute_terraform,
                job_id,
                terraform_code,
                execution_plan.model_dump()
            )
            
            message = f"Job {job_id} created and queued for execution"
            status = ExecutionStatus.PENDING
        else:
            message = f"Dry run completed. Execution plan generated but not executed."
            status = ExecutionStatus.COMPLETED
        
        logger.info("Execution request processed", job_id=job_id, dry_run=request.dry_run)
        
        return ExecutionResponse(
            job_id=job_id,
            status=status,
            message=message,
            parsed_intent=parsed_intent,
            execution_plan=execution_plan
        )
        
    except Exception as e:
        logger.error("Execution request failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/jobs/{job_id}", response_model=JobStatus)
async def get_job_status(job_id: str):
    """Get the status of an execution job"""
    logger.info("Getting job status", job_id=job_id)
    
    # In a real implementation, this would query the database
    # For now, return a mock response
    return JobStatus(
        job_id=job_id,
        status=ExecutionStatus.COMPLETED,
        user_request="Mock request",
        created_at=datetime.utcnow()
    )


async def execute_terraform(job_id: str, terraform_code: str, execution_plan: dict):
    """Background task to execute Terraform"""
    logger.info("Executing Terraform", job_id=job_id)
    
    try:
        terraform_service = get_terraform_service()
        
        # Apply Terraform
        success, output = await terraform_service.apply(
            terraform_code,
            auto_approve=True
        )
        
        if success:
            logger.info("Terraform execution completed", job_id=job_id)
        else:
            logger.error("Terraform execution failed", job_id=job_id, output=output)
            
    except Exception as e:
        logger.error("Terraform execution error", job_id=job_id, error=str(e))
