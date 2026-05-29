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
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "code.submissions")
DAPR_HTTP_PORT = os.getenv("DAPR_HTTP_PORT", "3500")
DAPR_APP_ID = os.getenv("DAPR_APP_ID", "code-review-agent")

app = FastAPI(title="Code Review Agent", version="1.0.0")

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


class CodeSubmission(BaseModel):
    user_id: str
    code: str
    language: str
    problem: str


class ReviewFeedback(BaseModel):
    user_id: str
    score: int
    strengths: List[str]
    improvements: List[str]
    suggestions: List[str]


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


@app.post("/review", response_model=ReviewFeedback)
async def review_code(submission: CodeSubmission):
    """
    Review submitted code and provide quality feedback.
    Publishes results to Kafka topic for downstream consumers.
    """
    logger.info(f"Reviewing code for user {submission.user_id}: {submission.problem}")

    lines = submission.code.split("\n")
    total_lines = len(lines)
    has_docstring = any("'''" in line or '"""' in line or "#" in line for line in lines)
    has_type_hints = ":" in submission.code and "def " in submission.code
    has_empty_lines = any(line.strip() == "" for line in lines)

    strengths = []
    improvements = []

    if total_lines < 100:
        strengths.append("Code is concise and manageable")
    else:
        improvements.append("Consider breaking down into smaller functions")

    if has_docstring:
        strengths.append("Code includes documentation/comments")
    else:
        improvements.append("Add docstrings or comments to improve readability")

    if has_type_hints:
        strengths.append("Uses type hints for better code clarity")
    else:
        improvements.append("Consider adding type hints to function signatures")

    if has_empty_lines:
        strengths.append("Good use of whitespace for readability")
    else:
        improvements.append("Add blank lines between logical sections")

    score = min(100, 60 + len(strengths) * 10 - len(improvements) * 5)

    suggestions = [
        f"Consider adding unit tests for {submission.problem}",
        "Run a linter to ensure consistent code style",
    ]

    feedback = ReviewFeedback(
        user_id=submission.user_id,
        score=score,
        strengths=strengths,
        improvements=improvements,
        suggestions=suggestions,
    )

    # Publish to Kafka
    kafka_event = {
        "user_id": submission.user_id,
        "problem": submission.problem,
        "language": submission.language,
        "score": score,
        "strengths": strengths,
        "improvements": improvements,
        "event_type": "review_complete",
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

    return feedback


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
            "topic": "code.submissions",
            "route": "/review",
        }
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
