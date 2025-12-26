"""
State API Routes
Handles infrastructure state and inventory queries
"""

from fastapi import APIRouter, HTTPException
from app.schemas.schemas import InventoryResponse, ResourceStateSchema
from app.services.mcp.server import get_mcp_server
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get("/state/inventory", response_model=InventoryResponse)
async def get_inventory(force_refresh: bool = False):
    """
    Get complete GCP infrastructure inventory
    
    Args:
        force_refresh: Force refresh cache even if not expired
    """
    logger.info("Getting infrastructure inventory", force_refresh=force_refresh)
    
    try:
        mcp_server = get_mcp_server()
        inventory = await mcp_server.get_full_inventory(force_refresh=force_refresh)
        
        # Convert to response format
        all_resources = []
        resources_by_type = {}
        
        # Process each resource type
        for resource_type in ["compute_instances", "gke_clusters", "storage_buckets", "cloud_functions", "cloud_run_services"]:
            resources = inventory.get(resource_type, [])
            resources_by_type[resource_type] = len(resources)
            
            # Convert to ResourceStateSchema (simplified for this example)
            # In a real implementation, this would map to actual database records
        
        logger.info("Inventory retrieved", total=sum(resources_by_type.values()))
        
        return InventoryResponse(
            total_resources=sum(resources_by_type.values()),
            resources_by_type=resources_by_type,
            resources=[]  # Would be populated from database in real implementation
        )
        
    except Exception as e:
        logger.error("Failed to get inventory", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/state/resource/{resource_id}")
async def get_resource(resource_id: str):
    """Get specific resource by ID"""
    logger.info("Getting resource", resource_id=resource_id)
    
    try:
        mcp_server = get_mcp_server()
        resource = await mcp_server.get_resource_by_id(resource_id)
        
        if not resource:
            raise HTTPException(status_code=404, detail="Resource not found")
        
        return resource
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get resource", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))
