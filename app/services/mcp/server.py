"""
MCP Server - Model Context Protocol Implementation
Exposes GCP infrastructure inventory as context for LLM
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
from google.cloud import compute_v1, container_v1, storage, functions_v1
from google.cloud.run_v2 import ServicesClient

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class MCPServer:
    """
    Model Context Protocol Server
    Provides current GCP infrastructure state as context for LLM decisions
    """
    
    def __init__(self):
        """Initialize GCP clients"""
        self.project_id = settings.gcp_project_id
        self.region = settings.gcp_region
        
        # Initialize GCP clients
        self.compute_client = compute_v1.InstancesClient()
        self.gke_client = container_v1.ClusterManagerClient()
        self.storage_client = storage.Client()
        self.functions_client = functions_v1.CloudFunctionsServiceClient()
        self.cloudrun_client = ServicesClient()
        
        # Cache for inventory
        self._inventory_cache: Optional[Dict[str, Any]] = None
        self._cache_timestamp: Optional[datetime] = None
        
        logger.info("MCP Server initialized", project=self.project_id)
    
    async def get_full_inventory(self, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Get complete GCP infrastructure inventory
        
        Args:
            force_refresh: Force refresh cache even if not expired
        
        Returns:
            Complete inventory of all GCP resources
        """
        # Check cache
        if not force_refresh and self._is_cache_valid():
            logger.info("Returning cached inventory")
            return self._inventory_cache
        
        logger.info("Fetching fresh inventory")
        
        # Fetch all resources in parallel
        inventory = await asyncio.gather(
            self._get_compute_instances(),
            self._get_gke_clusters(),
            self._get_storage_buckets(),
            self._get_cloud_functions(),
            self._get_cloud_run_services(),
            return_exceptions=True
        )
        
        result = {
            "timestamp": datetime.utcnow().isoformat(),
            "project_id": self.project_id,
            "compute_instances": inventory[0] if not isinstance(inventory[0], Exception) else [],
            "gke_clusters": inventory[1] if not isinstance(inventory[1], Exception) else [],
            "storage_buckets": inventory[2] if not isinstance(inventory[2], Exception) else [],
            "cloud_functions": inventory[3] if not isinstance(inventory[3], Exception) else [],
            "cloud_run_services": inventory[4] if not isinstance(inventory[4], Exception) else [],
        }
        
        # Calculate totals
        result["summary"] = {
            "total_compute_instances": len(result["compute_instances"]),
            "total_gke_clusters": len(result["gke_clusters"]),
            "total_storage_buckets": len(result["storage_buckets"]),
            "total_cloud_functions": len(result["cloud_functions"]),
            "total_cloud_run_services": len(result["cloud_run_services"]),
        }
        
        # Update cache
        self._inventory_cache = result
        self._cache_timestamp = datetime.utcnow()
        
        logger.info("Inventory fetched", summary=result["summary"])
        return result
    
    async def _get_compute_instances(self) -> List[Dict[str, Any]]:
        """Get all Compute Engine instances"""
        instances = []
        
        try:
            # List instances across all zones
            aggregated_list = self.compute_client.aggregated_list(
                project=self.project_id
            )
            
            for zone, response in aggregated_list:
                if response.instances:
                    for instance in response.instances:
                        instances.append({
                            "id": instance.id,
                            "name": instance.name,
                            "zone": zone.split("/")[-1],
                            "machine_type": instance.machine_type.split("/")[-1],
                            "status": instance.status,
                            "network_interfaces": [
                                {
                                    "network": ni.network.split("/")[-1],
                                    "internal_ip": ni.network_i_p,
                                    "external_ip": ni.access_configs[0].nat_i_p if ni.access_configs else None
                                }
                                for ni in instance.network_interfaces
                            ],
                        })
        except Exception as e:
            logger.error("Failed to fetch compute instances", error=str(e))
        
        return instances
    
    async def _get_gke_clusters(self) -> List[Dict[str, Any]]:
        """Get all GKE clusters"""
        clusters = []
        
        try:
            parent = f"projects/{self.project_id}/locations/-"
            response = self.gke_client.list_clusters(parent=parent)
            
            for cluster in response.clusters:
                clusters.append({
                    "name": cluster.name,
                    "location": cluster.location,
                    "status": cluster.status.name,
                    "node_pools": [
                        {
                            "name": np.name,
                            "node_count": np.initial_node_count,
                            "machine_type": np.config.machine_type,
                            "status": np.status.name,
                        }
                        for np in cluster.node_pools
                    ],
                    "current_node_count": cluster.current_node_count,
                })
        except Exception as e:
            logger.error("Failed to fetch GKE clusters", error=str(e))
        
        return clusters
    
    async def _get_storage_buckets(self) -> List[Dict[str, Any]]:
        """Get all Cloud Storage buckets"""
        buckets = []
        
        try:
            for bucket in self.storage_client.list_buckets():
                buckets.append({
                    "name": bucket.name,
                    "location": bucket.location,
                    "storage_class": bucket.storage_class,
                    "created": bucket.time_created.isoformat() if bucket.time_created else None,
                })
        except Exception as e:
            logger.error("Failed to fetch storage buckets", error=str(e))
        
        return buckets
    
    async def _get_cloud_functions(self) -> List[Dict[str, Any]]:
        """Get all Cloud Functions"""
        functions = []
        
        try:
            parent = f"projects/{self.project_id}/locations/-"
            for function in self.functions_client.list_functions(parent=parent):
                functions.append({
                    "name": function.name.split("/")[-1],
                    "runtime": function.runtime,
                    "status": function.status.name,
                    "trigger": "http" if function.https_trigger else "event",
                })
        except Exception as e:
            logger.error("Failed to fetch cloud functions", error=str(e))
        
        return functions
    
    async def _get_cloud_run_services(self) -> List[Dict[str, Any]]:
        """Get all Cloud Run services"""
        services = []
        
        try:
            parent = f"projects/{self.project_id}/locations/{self.region}"
            for service in self.cloudrun_client.list_services(parent=parent):
                services.append({
                    "name": service.name.split("/")[-1],
                    "url": service.uri,
                    "status": "ready" if service.terminal_condition else "unknown",
                })
        except Exception as e:
            logger.error("Failed to fetch cloud run services", error=str(e))
        
        return services
    
    def _is_cache_valid(self) -> bool:
        """Check if inventory cache is still valid"""
        if self._inventory_cache is None or self._cache_timestamp is None:
            return False
        
        age_seconds = (datetime.utcnow() - self._cache_timestamp).total_seconds()
        return age_seconds < settings.mcp_refresh_interval
    
    async def get_resource_by_id(self, resource_id: str) -> Optional[Dict[str, Any]]:
        """Get specific resource by ID"""
        inventory = await self.get_full_inventory()
        
        # Search across all resource types
        for resource_type in ["compute_instances", "gke_clusters", "storage_buckets", "cloud_functions", "cloud_run_services"]:
            for resource in inventory.get(resource_type, []):
                if resource.get("id") == resource_id or resource.get("name") == resource_id:
                    return resource
        
        return None


# Singleton instance
_mcp_server: Optional[MCPServer] = None


def get_mcp_server() -> MCPServer:
    """Get or create MCP server singleton"""
    global _mcp_server
    if _mcp_server is None:
        _mcp_server = MCPServer()
    return _mcp_server
