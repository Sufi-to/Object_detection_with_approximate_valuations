"""
External API client for sending credit scoring data to rule-based API                # Extract the expected fields from th    except httpx.Ti    except httpx.Re    except Exception as e:
                 if response.status_code == 200:
                log_info("External API health check: API is reachable")
                return {"healthy": True, "status_code": response.status_code}
            else:
                log_error(f"External API health check: API returned {response.status_code}")
                return {"healthy": False, "status_code": response.status_code}or_msg = f"Unexpected error calling external API for loan {loan_id}: {str(e)}"
        log_error(f"External API unexpected error: {error_msg}")
        return {
            "success": False,
            "error": error_msg,
            "batch_id": batch_id,
            "loan_id": loan_id
        } as e:
        error_msg = f"Network error calling external API for loan {loan_id}: {str(e)}"
        log_error(f"External API network error: {error_msg}")
        return {
            "success": False,
            "error": error_msg,
            "batch_id": batch_id,
            "loan_id": loan_id
        }tion:
        error_msg = f"Timeout while calling external API for loan {loan_id}"
        log_error(f"External API timeout: {error_msg}")
        return {
            "success": False,
            "error": error_msg,
            "batch_id": batch_id,
            "loan_id": loan_id
        }esponse
                user_id_response = response_data.get('user_id', 'N/A')
                loan_id_response = response_data.get('loan_id', 'N/A')
                credit_score = response_data.get('credit_score', 'N/A')es non-blocking HTTP requests to external services.
"""
import httpx
import json
from datetime import datetime
from celery import current_task
from orion_africa_images.celery_app import celery_app
from orion_africa_images.log_utils import log_info, log_error, log_success


@celery_app.task(bind=True, name="send_to_rule_based_api")
def send_to_rule_based_api(self, data: dict):
    """
    Send createbatch response data to the external rule-based credit scoring API.
    This runs asynchronously in the background and logs the response.
    
    Args:
        data (dict): The createbatch response data to send
    """
    external_api_url = "https://rule-based-credit-scoring.onrender.com/evaluate_credit"
    
    try:
        # Log the start of the external API call
        batch_id = data.get('batch_id', 'unknown')
        loan_id = data.get('loan_id', 'unknown')
        
        # Helper function to serialize datetime objects
        def serialize_datetime(obj):
            if hasattr(obj, 'isoformat'):
                return obj.isoformat()
            elif isinstance(obj, dict):
                return {k: serialize_datetime(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [serialize_datetime(item) for item in obj]
            else:
                return obj
        
        # Serialize the data to handle datetime objects
        serialized_data = serialize_datetime(data)
        
        # Prepare the payload for the external API using the exact format it expects
        payload = {
            "message": serialized_data.get('message', 'Batch processed successfully'),
            "batch_id": serialized_data.get('batch_id'),
            "user_id": serialized_data.get('user_id'),
            "status": serialized_data.get('status', 'completed'),
            "total_files": serialized_data.get('total_files', 1),
            "estimated_completion_time": serialized_data.get('estimated_completion_time', 'Completed'),
            "status_check_url": serialized_data.get('status_check_url', ''),
            "loan_id": serialized_data.get('loan_id'),
            "analysis_result": serialized_data.get('analysis_result'),
            "timestamp": datetime.now().isoformat(),
            "source": "orion_africa_credit_scoring"
        }
        
        # Make the HTTP request with timeout
        with httpx.Client(timeout=30.0) as client:
            
            response = client.post(
                external_api_url,
                json=payload,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "Orion-Africa-Credit-Scoring/1.0"
                }
            )
            
            # Check if request was successful
            if response.status_code == 200:
                response_data = response.json()
                
                # Extract the expected fields from the simple response
                user_id_response = response_data.get('user_id', 'N/A')
                loan_id_response = response_data.get('loan_id', 'N/A')
                credit_score = response_data.get('credit_score', 'N/A')
                
                log_success(f"✅ EXTERNAL API: Credit score calculated for loan {loan_id}")
                log_success(f"� CREDIT SCORE: {credit_score} for user {user_id_response}, loan {loan_id_response}")
                
                return {
                    "success": True,
                    "status_code": response.status_code,
                    "user_id": user_id_response,
                    "loan_id": loan_id_response,
                    "credit_score": credit_score,
                    "batch_id": batch_id
                }
            else:
                error_msg = f"External API returned status {response.status_code}: {response.text}"
                log_error(f"External API error: {error_msg}")
                
                return {
                    "success": False,
                    "status_code": response.status_code,
                    "error": error_msg,
                    "batch_id": batch_id,
                    "loan_id": loan_id
                }
                
    except httpx.TimeoutException:
        error_msg = f"Timeout while calling credit scoring API for loan {loan_id}"
        log_error(f"External API timeout: {error_msg}")
        return {
            "success": False,
            "error": error_msg,
            "batch_id": batch_id,
            "loan_id": loan_id
        }
        
    except httpx.RequestError as e:
        error_msg = f"Network error calling credit scoring API for loan {loan_id}: {str(e)}"
        log_error(f"External API network error: {error_msg}")
        return {
            "success": False,
            "error": error_msg,
            "batch_id": batch_id,
            "loan_id": loan_id
        }
        
    except Exception as e:
        error_msg = f"Unexpected error calling credit scoring API for loan {loan_id}: {str(e)}"
        log_error(f"External API unexpected error: {error_msg}")
        return {
            "success": False,
            "error": error_msg,
            "batch_id": batch_id,
            "loan_id": loan_id
        }


@celery_app.task(name="check_external_api_health")
def check_external_api_health():
    """
    Check if the external rule-based credit scoring API is reachable.
    """
    external_api_url = "https://rule-based-credit-scoring.onrender.com"
    
    try:
        with httpx.Client(timeout=10.0) as client:
            # Try a simple GET request to check if the API is responsive
            response = client.get(external_api_url)
            
            if response.status_code == 200:
                log_info("✅ Credit Scoring API health check: API is reachable")
                return {"healthy": True, "status_code": response.status_code}
            else:
                log_error(f"⚠️ Credit Scoring API health check: API returned {response.status_code}")
                return {"healthy": False, "status_code": response.status_code}
                
    except Exception as e:
        log_error(f"❌ Credit Scoring API health check failed: {str(e)}")
        return {"healthy": False, "error": str(e)}
