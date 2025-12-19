"""
SLM Service - Gemma Small Language Model Integration
Handles lightweight classification and analysis tasks
"""

import json
from typing import Dict, Any, Optional
from vertexai.generative_models import GenerativeModel, GenerationConfig
import vertexai

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class SLMService:
    """Service for interacting with Gemma SLM for fast, cost-efficient tasks"""
    
    def __init__(self):
        """Initialize Gemma model"""
        vertexai.init(
            project=settings.gcp_project_id,
            location=settings.vertex_ai_location
        )
        
        self.generation_config = GenerationConfig(
            temperature=settings.gemma_temperature,
            max_output_tokens=settings.gemma_max_tokens,
        )
        
        self.model = GenerativeModel(
            settings.gemma_model,
            generation_config=self.generation_config
        )
        
        logger.info("SLM Service initialized", model=settings.gemma_model)
    
    async def classify_alert(self, alert_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Classify alert type and determine if auto-remediation is needed
        
        Args:
            alert_data: Raw alert data from GCP Monitoring
        
        Returns:
            Classification result with category and recommended action
        """
        logger.info("Classifying alert", alert_type=alert_data.get("alert_type"))
        
        prompt = f"""Classify this GCP monitoring alert and determine if auto-remediation is needed.

Alert Data:
{json.dumps(alert_data, indent=2)}

Respond with ONLY valid JSON:
{{
  "category": "resource_bottleneck|error_spike|security_issue|cost_anomaly|other",
  "severity": "critical|high|medium|low",
  "auto_remediate": true|false,
  "recommended_action": "specific action to take",
  "confidence": 0.0-1.0
}}"""
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text
            
            # Extract JSON from response
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            
            classification = json.loads(result_text)
            
            logger.info(
                "Alert classified",
                category=classification.get("category"),
                auto_remediate=classification.get("auto_remediate")
            )
            
            return classification
            
        except Exception as e:
            logger.error("Failed to classify alert", error=str(e))
            return {
                "category": "other",
                "severity": "medium",
                "auto_remediate": False,
                "recommended_action": "manual_review",
                "confidence": 0.0
            }
    
    async def analyze_traffic_pattern(self, traffic_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze traffic patterns for predictive scaling
        
        Args:
            traffic_data: Historical traffic data from BigQuery
        
        Returns:
            Analysis with scaling recommendations
        """
        logger.info("Analyzing traffic pattern")
        
        prompt = f"""Analyze this traffic pattern data and provide scaling recommendations.

Traffic Data:
{json.dumps(traffic_data, indent=2)}

Respond with ONLY valid JSON:
{{
  "trend": "increasing|decreasing|stable|volatile",
  "predicted_peak_time": "ISO timestamp or null",
  "recommended_scaling": {{
    "action": "scale_up|scale_down|maintain",
    "target_instances": 0,
    "timing": "immediate|scheduled"
  }},
  "confidence": 0.0-1.0
}}"""
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text
            
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            
            analysis = json.loads(result_text)
            
            logger.info(
                "Traffic pattern analyzed",
                trend=analysis.get("trend"),
                action=analysis.get("recommended_scaling", {}).get("action")
            )
            
            return analysis
            
        except Exception as e:
            logger.error("Failed to analyze traffic pattern", error=str(e))
            return {
                "trend": "stable",
                "predicted_peak_time": None,
                "recommended_scaling": {
                    "action": "maintain",
                    "target_instances": 0,
                    "timing": "immediate"
                },
                "confidence": 0.0
            }
    
    async def validate_terraform_security(self, terraform_code: str) -> Dict[str, Any]:
        """
        Quick security validation of Terraform code
        
        Args:
            terraform_code: Generated Terraform HCL code
        
        Returns:
            Security validation results
        """
        logger.info("Validating Terraform security")
        
        prompt = f"""Review this Terraform code for common security issues.

Terraform Code:
{terraform_code}

Check for:
- Public IP exposure
- Open security groups
- Unencrypted storage
- Missing IAM restrictions
- Hardcoded credentials

Respond with ONLY valid JSON:
{{
  "passed": true|false,
  "issues": [
    {{
      "severity": "critical|high|medium|low",
      "issue": "description",
      "line": 0,
      "recommendation": "how to fix"
    }}
  ],
  "score": 0-100
}}"""
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text
            
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            
            validation = json.loads(result_text)
            
            logger.info(
                "Security validation complete",
                passed=validation.get("passed"),
                issues=len(validation.get("issues", []))
            )
            
            return validation
            
        except Exception as e:
            logger.error("Failed to validate security", error=str(e))
            return {
                "passed": False,
                "issues": [{"severity": "high", "issue": "Validation failed", "line": 0, "recommendation": "Manual review required"}],
                "score": 0
            }


# Singleton instance
_slm_service: Optional[SLMService] = None


def get_slm_service() -> SLMService:
    """Get or create SLM service singleton"""
    global _slm_service
    if _slm_service is None:
        _slm_service = SLMService()
    return _slm_service
