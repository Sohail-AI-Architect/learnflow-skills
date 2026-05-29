from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import json
import httpx
import os
import logging
from kafka import KafkaProducer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "learning-events")

app = FastAPI(title="Triage Agent", version="1.0.0")

# Initialize Kafka producer (lazy to avoid blocking startup)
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


class TriageRequest(BaseModel):
    user_query: str
    user_id: str


class TriageResponse(BaseModel):
    concepts: List[str]
    difficulty_level: str
    recommended_agent: str


@app.get("/health")
async def health_check():
    prod = get_producer()
    kafka_ok = prod is not None
    return {
        "status": "healthy",
        "service": "triage-agent",
        "kafka_connected": kafka_ok,
        "note": "Kafka connection verified on first publish (lazy connect)" if kafka_ok else "Kafka producer not initialized"
    }


@app.on_event("shutdown")
async def shutdown():
    global producer
    if producer:
        producer.close()
        logger.info("Kafka producer closed")


@app.post("/triage", response_model=TriageResponse)
async def triage_query(request: TriageRequest):
    """
    Triage incoming user queries and extract key concepts.
    Publishes results to Kafka topic for downstream consumers.
    """
    logger.info(f"Triaging query for user {request.user_id}: {request.user_query}")

    # Simple keyword-based triage logic
    query_lower = request.user_query.lower()

    concepts = []
    difficulty = "beginner"
    agent = "concepts-agent"

    # Extract concepts based on keywords
    if "python" in query_lower:
        concepts.append("python")
    if "javascript" in query_lower or "js" in query_lower:
        concepts.append("javascript")
    if "algorithm" in query_lower:
        concepts.append("algorithms")
        difficulty = "intermediate"
    if "data structure" in query_lower:
        concepts.append("data-structures")
        difficulty = "intermediate"
    if "machine learning" in query_lower or "ml" in query_lower:
        concepts.append("machine-learning")
        difficulty = "advanced"

    if not concepts:
        concepts.append("general-programming")

    # Publish to Kafka topic
    kafka_event = {
        "user_id": request.user_id,
        "user_query": request.user_query,
        "concepts": concepts,
        "difficulty_level": difficulty,
        "recommended_agent": agent,
        "event_type": "triage_complete",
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
    else:
        logger.warning("Kafka producer not available, skipping publish")

    return TriageResponse(
        concepts=concepts,
        difficulty_level=difficulty,
        recommended_agent=agent
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
