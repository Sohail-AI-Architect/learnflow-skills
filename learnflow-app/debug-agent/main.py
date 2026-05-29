from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
import json
import httpx
import os
import logging
from kafka import KafkaProducer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "struggle.alerts")
DAPR_HTTP_PORT = os.getenv("DAPR_HTTP_PORT", "3500")
DAPR_APP_ID = os.getenv("DAPR_APP_ID", "debug-agent")

app = FastAPI(title="Debug Agent", version="1.0.0")

producer = None


def get_producer():
    global producer
    if producer is None:
        try:
            producer = KafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                acks="all",
                retries=3,
            )
            logger.info(f"Connected to Kafka at {KAFKA_BOOTSTRAP_SERVERS}")
        except Exception as e:
            logger.warning(f"Kafka not available: {e}")
    return producer


class DebugRequest(BaseModel):
    user_id: str
    code: str
    error_message: str
    language: str


class DebugResponse(BaseModel):
    user_id: str
    root_cause: str
    explanation: str
    fix_suggestion: str
    similar_issues: List[str]


# Common error patterns
ERROR_PATTERNS = {
    "syntaxerror": {
        "root_cause": "Syntax error in code",
        "explanation": "The code contains invalid syntax that prevents it from being parsed correctly.",
        "fix_suggestion": "Check for missing colons, parentheses, or incorrect indentation near the reported line.",
        "similar": ["Check line endings", "Verify string quotes are closed", "Ensure proper indentation"],
    },
    "nameerror": {
        "root_cause": "Undefined variable or function",
        "explanation": "The code is trying to use a variable or function that hasn't been defined yet.",
        "fix_suggestion": "Ensure the variable/function is defined before use, or check for typos in the name.",
        "similar": ["Check variable scope", "Verify import statements", "Look for typos"],
    },
    "typeerror": {
        "root_cause": "Type mismatch in operation",
        "explanation": "An operation received a value of an unexpected type.",
        "fix_suggestion": "Use type conversion (str(), int(), etc.) or check that variables hold the expected type.",
        "similar": ["Add type checking", "Verify function arguments", "Check return values"],
    },
    "indexerror": {
        "root_cause": "List index out of range",
        "explanation": "The code attempted to access an element at an index that exceeds the list length.",
        "fix_suggestion": "Check array/list bounds before accessing elements. Use len() to verify size.",
        "similar": ["Add bounds checking", "Use try/except", "Verify loop ranges"],
    },
    "keyerror": {
        "root_cause": "Missing dictionary key",
        "explanation": "The code tried to access a dictionary key that doesn't exist.",
        "fix_suggestion": "Use dict.get() with a default value, or check if the key exists with 'in' operator.",
        "similar": ["Use .get() method", "Add key existence checks", "Verify data structure"],
    },
    "importerror": {
        "root_cause": "Missing module or package",
        "explanation": "The code is trying to import a module that isn't installed or available.",
        "fix_suggestion": "Install the missing package using pip, or check the import path for typos.",
        "similar": ["Check package installation", "Verify import paths", "Review requirements.txt"],
    },
}


@app.get("/health")
async def health_check():
    prod = get_producer()
    kafka_ok = prod is not None
    return {
        "status": "healthy",
        "service": DAPR_APP_ID,
        "kafka_connected": kafka_ok,
        "note": "Kafka connection verified on first publish (lazy connect)" if kafka_ok else "Kafka producer not initialized"
    }


@app.on_event("shutdown")
async def shutdown():
    global producer
    if producer:
        producer.close()
        logger.info("Kafka producer closed")


@app.post("/debug", response_model=DebugResponse)
async def debug_code(request: DebugRequest):
    """
    Analyze code errors and provide debugging assistance.
    Publishes struggle alerts to Kafka for analytics.
    """
    logger.info(f"Debugging code for user {request.user_id}: {request.error_message}")

    error_lower = request.error_message.lower()
    detected_pattern = None

    for pattern_name, pattern_data in ERROR_PATTERNS.items():
        if pattern_name in error_lower.replace(" ", ""):
            detected_pattern = pattern_data
            break

    if detected_pattern is None:
        # Generic fallback
        detected_pattern = {
            "root_cause": "Unknown error",
            "explanation": "The code encountered an unexpected error. Review the error message and stack trace carefully.",
            "fix_suggestion": "Search for the error message in documentation or community forums.",
            "similar": ["Check recent changes", "Review stack trace", "Isolate the issue"],
        }

    response = DebugResponse(
        user_id=request.user_id,
        root_cause=detected_pattern["root_cause"],
        explanation=detected_pattern["explanation"],
        fix_suggestion=detected_pattern["fix_suggestion"],
        similar_issues=detected_pattern["similar"],
    )

    # Publish to Kafka
    kafka_event = {
        "user_id": request.user_id,
        "error_message": request.error_message,
        "language": request.language,
        "root_cause": detected_pattern["root_cause"],
        "event_type": "debug_complete",
    }

    prod = get_producer()
    if prod:
        try:
            future = prod.send(KAFKA_TOPIC, kafka_event)
            record_metadata = future.get(timeout=5)
            logger.info(
                f"Published to Kafka topic={record_metadata.topic} "
                f"partition={record_metadata.partition} offset={record_metadata.offset}"
            )
        except Exception as e:
            logger.error(f"Error publishing to Kafka: {e}")

    return response


@app.post("/invoke/{target}")
async def invoke_agent(target: str):
    """
    Invoke another Dapr-enabled agent via Dapr service invocation.
    """
    async with httpx.AsyncClient() as client:
        url = f"http://localhost:{DAPR_HTTP_PORT}/v1.0/invoke/{target}/method/health"
        try:
            response = await client.get(url)
            return {"target": target, "status": response.json()}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to invoke {target}: {e}")


@app.get("/dapr/subscribe")
async def subscribe():
    """Subscribe to Dapr pub/sub topics."""
    return [
        {
            "pubsubname": "pubsub",
            "topic": "struggle.alerts",
            "route": "/debug",
        }
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
