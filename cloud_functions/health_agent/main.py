"""
Health Agent Cloud Function
Autonomous health monitoring and remediation
"""

import json
import base64
import os
from typing import Dict, Any
import functions_framework
from google.cloud import aiplatform
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig
import httpx


# Initialize Vertex AI
PROJECT_ID = os.environ.get("GCP_PROJECT_ID")
LOCATION = os.environ.get("VERTEX_AI_LOCATION", "us-central1")
API_ENDPOINT = os.environ.get("API_ENDPOINT", "http://localhost:8000")

vertexai.init(project=PROJECT_ID, location=LOCATION)

# Initialize Gemma model for classification
model = GenerativeModel(
    "gemma-2b-it",
    generation_config=GenerationConfig(temperature=0.3, max_output_tokens=512)
)


@functions_framework.cloud_event
def health_agent(cloud_event):
    """
    Cloud Function triggered by Pub/Sub alerts from GCP Monitoring
    
    This function:
    1. Receives alert from GCP Monitoring via Pub/Sub
    2. Uses Gemma SLM to classify the alert type
    3. Determines if auto-remediation is needed
    4. Calls the FastAPI backend to execute remediation
    """
    # Decode Pub/Sub message
    pubsub_message = base64.b64decode(cloud_event.data["message"]["data"]).decode()
    alert_data = json.loads(pubsub_message)
    
    print(f"Received alert: {alert_data.get('incident', {}).get('incident_id')}")
    
    try:
        # Classify alert using Gemma SLM
        classification = classify_alert(alert_data)
        
        print(f"Alert classified: {classification}")
        
        # Check if auto-remediation is recommended
        if classification.get("auto_remediate", False):
            # Execute remediation
            remediation_result = execute_remediation(
                alert_data,
                classification.get("recommended_action")
            )
            
            print(f"Remediation executed: {remediation_result}")
            
            return {
                "status": "remediated",
                "classification": classification,
                "remediation": remediation_result
            }
        else:
            print("Manual intervention required")
            return {
                "status": "manual_review_required",
                "classification": classification
            }
            
    except Exception as e:
        print(f"Error processing alert: {str(e)}")
        return {
            "status": "error",
            "error": str(e)
        }


def classify_alert(alert_data: Dict[str, Any]) -> Dict[str, Any]:
    """Classify alert using Gemma SLM"""
    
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
        response = model.generate_content(prompt)
        result_text = response.text
        
        # Extract JSON from response
        if "```json" in result_text:
            result_text = result_text.split("```json")[1].split("```")[0].strip()
        
        classification = json.loads(result_text)
        return classification
        
    except Exception as e:
        print(f"Classification error: {str(e)}")
        return {
            "category": "other",
            "severity": "medium",
            "auto_remediate": False,
            "recommended_action": "manual_review",
            "confidence": 0.0
        }


def execute_remediation(alert_data: Dict[str, Any], action: str) -> Dict[str, Any]:
    """Execute remediation by calling the FastAPI backend"""
    
    try:
        # Build natural language request for the API
        request_text = f"Auto-remediation for alert: {action}"
        
        # Call the execution API
        response = httpx.post(
            f"{API_ENDPOINT}/api/v1/execute",
            json={
                "request": request_text,
                "user_email": "health-agent@system",
                "dry_run": False
            },
            timeout=30.0
        )
        
        response.raise_for_status()
        return response.json()
        
    except Exception as e:
        print(f"Remediation execution error: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }
