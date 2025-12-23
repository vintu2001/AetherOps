"""
GCP Service - Direct GCP SDK operations
Handles direct infrastructure operations via GCP APIs
"""

from typing import Dict, Any, List, Optional
from google.cloud import compute_v1, container_v1
from google.api_core import exceptions

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class GCPService:
    """Service for direct GCP operations"""
    
    def __init__(self):
        """Initialize GCP clients"""
        self.project_id = settings.gcp_project_id
        self.region = settings.gcp_region
        self.zone = settings.gcp_zone
        
        self.compute_client = compute_v1.InstancesClient()
        self.gke_client = container_v1.ClusterManagerClient()
        
        logger.info("GCP Service initialized", project=self.project_id)
    
    async def scale_gke_node_pool(
        self,
        cluster_name: str,
        node_pool_name: str,
        node_count: int,
        location: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Scale a GKE node pool
        
        Args:
            cluster_name: Name of the GKE cluster
            node_pool_name: Name of the node pool
            node_count: Target number of nodes
            location: GCP location (defaults to settings.gcp_region)
        
        Returns:
            Operation result
        """
        location = location or self.region
        
        logger.info(
            "Scaling GKE node pool",
            cluster=cluster_name,
            node_pool=node_pool_name,
            target_count=node_count
        )
        
        try:
            name = f"projects/{self.project_id}/locations/{location}/clusters/{cluster_name}/nodePools/{node_pool_name}"
            
            operation = self.gke_client.set_node_pool_size(
                name=name,
                node_count=node_count
            )
            
            logger.info("Node pool scaling initiated", operation=operation.name)
            
            return {
                "success": True,
                "operation": operation.name,
                "message": f"Scaling node pool {node_pool_name} to {node_count} nodes"
            }
            
        except exceptions.GoogleAPIError as e:
            logger.error("Failed to scale node pool", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to scale node pool"
            }
    
    async def create_compute_instance(
        self,
        instance_name: str,
        machine_type: str,
        zone: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Create a Compute Engine instance
        
        Args:
            instance_name: Name for the new instance
            machine_type: Machine type (e.g., 'e2-medium')
            zone: GCP zone (defaults to settings.gcp_zone)
            **kwargs: Additional instance configuration
        
        Returns:
            Operation result
        """
        zone = zone or self.zone
        
        logger.info(
            "Creating compute instance",
            name=instance_name,
            machine_type=machine_type,
            zone=zone
        )
        
        try:
            # Build instance configuration
            instance = compute_v1.Instance()
            instance.name = instance_name
            instance.machine_type = f"zones/{zone}/machineTypes/{machine_type}"
            
            # Add default boot disk if not specified
            if "disks" not in kwargs:
                disk = compute_v1.AttachedDisk()
                disk.boot = True
                disk.auto_delete = True
                disk.initialize_params = compute_v1.AttachedDiskInitializeParams()
                disk.initialize_params.source_image = "projects/debian-cloud/global/images/family/debian-11"
                disk.initialize_params.disk_size_gb = 10
                instance.disks = [disk]
            
            # Add default network interface if not specified
            if "network_interfaces" not in kwargs:
                network_interface = compute_v1.NetworkInterface()
                network_interface.name = "global/networks/default"
                access_config = compute_v1.AccessConfig()
                access_config.name = "External NAT"
                access_config.type_ = "ONE_TO_ONE_NAT"
                network_interface.access_configs = [access_config]
                instance.network_interfaces = [network_interface]
            
            operation = self.compute_client.insert(
                project=self.project_id,
                zone=zone,
                instance_resource=instance
            )
            
            logger.info("Instance creation initiated", operation=operation.name)
            
            return {
                "success": True,
                "operation": operation.name,
                "message": f"Creating instance {instance_name}"
            }
            
        except exceptions.GoogleAPIError as e:
            logger.error("Failed to create instance", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create instance"
            }
    
    async def delete_compute_instance(
        self,
        instance_name: str,
        zone: Optional[str] = None
    ) -> Dict[str, Any]:
        """Delete a Compute Engine instance"""
        zone = zone or self.zone
        
        logger.info("Deleting compute instance", name=instance_name, zone=zone)
        
        try:
            operation = self.compute_client.delete(
                project=self.project_id,
                zone=zone,
                instance=instance_name
            )
            
            logger.info("Instance deletion initiated", operation=operation.name)
            
            return {
                "success": True,
                "operation": operation.name,
                "message": f"Deleting instance {instance_name}"
            }
            
        except exceptions.GoogleAPIError as e:
            logger.error("Failed to delete instance", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to delete instance"
            }


# Singleton instance
_gcp_service: Optional[GCPService] = None


def get_gcp_service() -> GCPService:
    """Get or create GCP service singleton"""
    global _gcp_service
    if _gcp_service is None:
        _gcp_service = GCPService()
    return _gcp_service
