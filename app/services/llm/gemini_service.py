"""
LLM Service - Google Vertex AI (Gemini) Integration
Handles natural language understanding and execution plan generation
"""

import json
from typing import Dict, Any, Optional
from google.cloud import aiplatform
from vertexai.generative_models import GenerativeModel, GenerationConfig
import vertexai

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.schemas import ParsedIntent, ExecutionPlan

logger = get_logger(__name__)


class LLMService:
    """Service for interacting with Google Vertex AI (Gemini)"""
    
    def __init__(self):
        """Initialize Vertex AI and Gemini model"""
        vertexai.init(
            project=settings.gcp_project_id,
            location=settings.vertex_ai_location
        )
        
        self.generation_config = GenerationConfig(
            temperature=settings.vertex_ai_temperature,
            top_p=settings.vertex_ai_top_p,
            top_k=settings.vertex_ai_top_k,
            max_output_tokens=settings.vertex_ai_max_tokens,
        )
        
        self.model = GenerativeModel(
            settings.vertex_ai_model,
            generation_config=self.generation_config
        )
        
        logger.info("LLM Service initialized", model=settings.vertex_ai_model)
    
    async def parse_intent(self, user_request: str, context: Optional[Dict[str, Any]] = None) -> ParsedIntent:
        """
        Parse natural language request into structured intent
        
        Args:
            user_request: Natural language infrastructure request
            context: Optional context from MCP server (current infrastructure state)
        
        Returns:
            ParsedIntent object with structured action, resources, and parameters
        """
        logger.info("Parsing intent", request=user_request)
        
        # Build prompt with context
        prompt = self._build_intent_prompt(user_request, context)
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text
            
            # Parse JSON response
            parsed_data = json.loads(result_text)
            
            intent = ParsedIntent(
                action=parsed_data.get("action", ""),
                resources=parsed_data.get("resources", []),
                parameters=parsed_data.get("parameters", {}),
                constraints=parsed_data.get("constraints", {})
            )
            
            logger.info("Intent parsed successfully", action=intent.action)
            return intent
            
        except Exception as e:
            logger.error("Failed to parse intent", error=str(e))
            raise
    
    async def generate_execution_plan(
        self, 
        intent: ParsedIntent, 
        context: Optional[Dict[str, Any]] = None
    ) -> ExecutionPlan:
        """
        Generate detailed execution plan from parsed intent
        
        Args:
            intent: Parsed intent object
            context: Optional infrastructure context
        
        Returns:
            ExecutionPlan with steps, cost estimates, and validations
        """
        logger.info("Generating execution plan", action=intent.action)
        
        prompt = self._build_execution_plan_prompt(intent, context)
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text
            
            # Parse JSON response
            plan_data = json.loads(result_text)
            
            plan = ExecutionPlan(
                steps=plan_data.get("steps", []),
                estimated_cost=plan_data.get("estimated_cost"),
                estimated_duration=plan_data.get("estimated_duration"),
                risk_level=plan_data.get("risk_level", "medium"),
                validation_results=plan_data.get("validation_results", {})
            )
            
            logger.info("Execution plan generated", steps=len(plan.steps), risk=plan.risk_level)
            return plan
            
        except Exception as e:
            logger.error("Failed to generate execution plan", error=str(e))
            raise
    
    async def generate_terraform_code(
        self, 
        execution_plan: ExecutionPlan,
        intent: ParsedIntent
    ) -> str:
        """
        Generate Terraform HCL code from execution plan
        
        Args:
            execution_plan: Execution plan object
            intent: Original parsed intent
        
        Returns:
            Terraform HCL code as string
        """
        logger.info("Generating Terraform code")
        
        prompt = self._build_terraform_prompt(execution_plan, intent)
        
        try:
            response = self.model.generate_content(prompt)
            terraform_code = response.text
            
            # Extract code from markdown if present
            if "```hcl" in terraform_code:
                terraform_code = terraform_code.split("```hcl")[1].split("```")[0].strip()
            elif "```terraform" in terraform_code:
                terraform_code = terraform_code.split("```terraform")[1].split("```")[0].strip()
            
            logger.info("Terraform code generated", lines=len(terraform_code.split("\n")))
            return terraform_code
            
        except Exception as e:
            logger.error("Failed to generate Terraform code", error=str(e))
            raise
    
    def _build_intent_prompt(self, user_request: str, context: Optional[Dict[str, Any]]) -> str:
        """Build prompt for intent parsing"""
        context_str = ""
        if context:
            context_str = f"\n\nCurrent Infrastructure Context:\n{json.dumps(context, indent=2)}"
        
        return f"""You are an expert DevOps AI assistant for Google Cloud Platform. Parse the following natural language request into a structured JSON format.

User Request: {user_request}{context_str}

Respond with ONLY valid JSON in this exact format:
{{
  "action": "primary action (e.g., scale, create, delete, update)",
  "resources": [
    {{
      "type": "GCP resource type (e.g., gke_cluster, compute_instance)",
      "name": "resource name or identifier",
      "properties": {{}}
    }}
  ],
  "parameters": {{
    "region": "GCP region if specified",
    "zone": "GCP zone if specified",
    "count": "number if scaling",
    "size": "instance size/type if specified"
  }},
  "constraints": {{
    "cost_threshold": "percentage or amount if mentioned",
    "notification": "notification requirements if any"
  }}
}}

Respond with ONLY the JSON, no additional text."""
    
    def _build_execution_plan_prompt(self, intent: ParsedIntent, context: Optional[Dict[str, Any]]) -> str:
        """Build prompt for execution plan generation"""
        context_str = ""
        if context:
            context_str = f"\n\nCurrent Infrastructure:\n{json.dumps(context, indent=2)}"
        
        return f"""You are an expert DevOps AI creating an execution plan for GCP infrastructure changes.

Intent:
{intent.model_dump_json(indent=2)}{context_str}

Create a detailed execution plan with ordered steps. Respond with ONLY valid JSON:
{{
  "steps": [
    {{
      "order": 1,
      "action": "specific action",
      "resource": "resource identifier",
      "command": "gcloud or terraform command",
      "description": "what this step does",
      "dependencies": ["previous step numbers if any"]
    }}
  ],
  "estimated_cost": 0.0,
  "estimated_duration": 300,
  "risk_level": "low|medium|high",
  "validation_results": {{
    "security_checks": "passed|failed",
    "policy_compliance": "compliant|non-compliant",
    "warnings": []
  }}
}}

Consider GCP best practices, security, and cost optimization. Respond with ONLY the JSON."""
    
    def _build_terraform_prompt(self, execution_plan: ExecutionPlan, intent: ParsedIntent) -> str:
        """Build prompt for Terraform code generation"""
        return f"""You are an expert Terraform developer for Google Cloud Platform.

Intent:
{intent.model_dump_json(indent=2)}

Execution Plan:
{execution_plan.model_dump_json(indent=2)}

Generate production-ready Terraform HCL code that implements this plan. Include:
- Provider configuration for GCP
- All necessary resources
- Variables for configurability
- Outputs for important values
- Comments explaining key decisions

Follow Terraform and GCP best practices. Use the latest provider syntax.

Respond with ONLY the Terraform code, wrapped in ```hcl code blocks."""


# Singleton instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Get or create LLM service singleton"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
