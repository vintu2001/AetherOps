"""
Terraform Service - Manages Terraform operations
Handles plan, apply, and destroy operations
"""

import os
import tempfile
from typing import Dict, Any, Optional, Tuple
from python_terraform import Terraform, IsFlagged

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class TerraformService:
    """Service for managing Terraform operations"""
    
    def __init__(self):
        """Initialize Terraform service"""
        self.workspace = settings.terraform_workspace
        logger.info("Terraform Service initialized", workspace=self.workspace)
    
    async def plan(self, terraform_code: str, variables: Optional[Dict[str, Any]] = None) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Create a Terraform plan
        
        Args:
            terraform_code: Terraform HCL code
            variables: Optional Terraform variables
        
        Returns:
            Tuple of (success, output, plan_data)
        """
        logger.info("Creating Terraform plan")
        
        # Create temporary directory for Terraform files
        with tempfile.TemporaryDirectory() as temp_dir:
            # Write Terraform code to file
            tf_file = os.path.join(temp_dir, "main.tf")
            with open(tf_file, "w") as f:
                f.write(terraform_code)
            
            # Write variables if provided
            if variables:
                tfvars_file = os.path.join(temp_dir, "terraform.tfvars.json")
                import json
                with open(tfvars_file, "w") as f:
                    json.dump(variables, f)
            
            # Initialize Terraform
            tf = Terraform(working_dir=temp_dir)
            
            try:
                # Initialize
                return_code, stdout, stderr = tf.init()
                if return_code != 0:
                    logger.error("Terraform init failed", stderr=stderr)
                    return False, stderr, {}
                
                # Plan
                return_code, stdout, stderr = tf.plan(
                    out="tfplan",
                    capture_output=True
                )
                
                if return_code != 0:
                    logger.error("Terraform plan failed", stderr=stderr)
                    return False, stderr, {}
                
                logger.info("Terraform plan created successfully")
                
                # Parse plan output
                plan_data = {
                    "output": stdout,
                    "plan_file": "tfplan",
                    "changes": self._parse_plan_output(stdout)
                }
                
                return True, stdout, plan_data
                
            except Exception as e:
                logger.error("Terraform plan error", error=str(e))
                return False, str(e), {}
    
    async def apply(
        self,
        terraform_code: str,
        variables: Optional[Dict[str, Any]] = None,
        auto_approve: bool = False
    ) -> Tuple[bool, str]:
        """
        Apply Terraform configuration
        
        Args:
            terraform_code: Terraform HCL code
            variables: Optional Terraform variables
            auto_approve: Auto-approve the apply
        
        Returns:
            Tuple of (success, output)
        """
        logger.info("Applying Terraform configuration", auto_approve=auto_approve)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Write Terraform code
            tf_file = os.path.join(temp_dir, "main.tf")
            with open(tf_file, "w") as f:
                f.write(terraform_code)
            
            # Write variables if provided
            if variables:
                tfvars_file = os.path.join(temp_dir, "terraform.tfvars.json")
                import json
                with open(tfvars_file, "w") as f:
                    json.dump(variables, f)
            
            tf = Terraform(working_dir=temp_dir)
            
            try:
                # Initialize
                return_code, stdout, stderr = tf.init()
                if return_code != 0:
                    logger.error("Terraform init failed", stderr=stderr)
                    return False, stderr
                
                # Apply
                kwargs = {"capture_output": True}
                if auto_approve:
                    kwargs["auto_approve"] = IsFlagged
                
                return_code, stdout, stderr = tf.apply(**kwargs)
                
                if return_code != 0:
                    logger.error("Terraform apply failed", stderr=stderr)
                    return False, stderr
                
                logger.info("Terraform apply completed successfully")
                return True, stdout
                
            except Exception as e:
                logger.error("Terraform apply error", error=str(e))
                return False, str(e)
    
    async def destroy(
        self,
        terraform_code: str,
        variables: Optional[Dict[str, Any]] = None,
        auto_approve: bool = False
    ) -> Tuple[bool, str]:
        """
        Destroy Terraform-managed infrastructure
        
        Args:
            terraform_code: Terraform HCL code
            variables: Optional Terraform variables
            auto_approve: Auto-approve the destroy
        
        Returns:
            Tuple of (success, output)
        """
        logger.info("Destroying Terraform infrastructure", auto_approve=auto_approve)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            tf_file = os.path.join(temp_dir, "main.tf")
            with open(tf_file, "w") as f:
                f.write(terraform_code)
            
            if variables:
                tfvars_file = os.path.join(temp_dir, "terraform.tfvars.json")
                import json
                with open(tfvars_file, "w") as f:
                    json.dump(variables, f)
            
            tf = Terraform(working_dir=temp_dir)
            
            try:
                # Initialize
                return_code, stdout, stderr = tf.init()
                if return_code != 0:
                    return False, stderr
                
                # Destroy
                kwargs = {"capture_output": True}
                if auto_approve:
                    kwargs["auto_approve"] = IsFlagged
                
                return_code, stdout, stderr = tf.destroy(**kwargs)
                
                if return_code != 0:
                    logger.error("Terraform destroy failed", stderr=stderr)
                    return False, stderr
                
                logger.info("Terraform destroy completed successfully")
                return True, stdout
                
            except Exception as e:
                logger.error("Terraform destroy error", error=str(e))
                return False, str(e)
    
    def _parse_plan_output(self, output: str) -> Dict[str, int]:
        """Parse Terraform plan output to extract change counts"""
        changes = {
            "add": 0,
            "change": 0,
            "destroy": 0
        }
        
        # Simple parsing - look for plan summary
        lines = output.split("\n")
        for line in lines:
            if "to add" in line.lower():
                try:
                    changes["add"] = int(line.split()[0])
                except:
                    pass
            elif "to change" in line.lower():
                try:
                    changes["change"] = int(line.split()[0])
                except:
                    pass
            elif "to destroy" in line.lower():
                try:
                    changes["destroy"] = int(line.split()[0])
                except:
                    pass
        
        return changes


# Singleton instance
_terraform_service: Optional[TerraformService] = None


def get_terraform_service() -> TerraformService:
    """Get or create Terraform service singleton"""
    global _terraform_service
    if _terraform_service is None:
        _terraform_service = TerraformService()
    return _terraform_service
