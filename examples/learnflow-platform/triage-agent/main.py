"""Triage agent: route learner queries and publish triage events to Kafka."""

from __future__ import annotations

import json
import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator, List

from fastapi import FastAPI
from kafka import KafkaProducer
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "learning.events")

producer: KafkaProducer | None = None


def get_producer() -> KafkaProducer | None:
    """Create the Kafka producer lazily so the API can start without Kafka."""
    global producer
    if producer is None:
        try:
            producer = KafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda value: json.dumps(value).encode("utf-8"),
                acks="all",
                retries=3,
                request_timeout_ms=5000,
            )
            logger.info("Connected to Kafka at %s", KAFKA_BOOTSTRAP_SERVERS)
        except Exception as exc:  # noqa: BLE001 - Kafka is an optional dependency at startup
            logger.warning("Kafka not available: %s", exc)
    return producer


def close_producer() -> None:
    """Close the shared producer during application shutdown."""
    global producer
    if producer is not None:
        try:
            producer.close()
        except Exception as exc:  # noqa: BLE001 - shutdown must not raise
            logger.warning("Kafka producer close failed: %s", exc)
        finally:
            producer = None


def publish_event(event: dict[str, object]) -> None:
    """Publish an event synchronously; callers run this in a worker thread."""
    prod = get_producer()
    if prod is None:
        logger.warning("Kafka producer not available, skipping publish")
        return
    try:
        future = prod.send(KAFKA_TOPIC, event)
        metadata = future.get(timeout=5)
        logger.info(
            "Published to Kafka topic=%s partition=%s offset=%s",
            metadata.topic,
            metadata.partition,
            metadata.offset,
        )
    except Exception as exc:  # noqa: BLE001 - event publishing is best effort
        logger.error("Error publishing to Kafka: %s", exc)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    close_producer()


app = FastAPI(title="Triage Agent", version="1.0.0", lifespan=lifespan)


class TriageRequest(BaseModel):
    user_query: str
    user_id: str


class TriageResponse(BaseModel):
    concepts: List[str]
    difficulty_level: str
    recommended_agent: str


@app.get("/health")
async def health_check() -> dict[str, object]:
    kafka_ok = producer is not None
    return {
        "status": "healthy",
        "service": "triage-agent",
        "kafka_connected": kafka_ok,
        "note": (
            "Kafka producer is initialized"
            if kafka_ok
            else "Kafka producer is not initialized; events are skipped until Kafka is reachable"
        ),
    }


@app.post("/triage", response_model=TriageResponse)
async def triage_query(request: TriageRequest) -> TriageResponse:
    """Extract concepts and difficulty from a learner query."""
    logger.info("Triaging query for user %s", request.user_id)

    query_lower = request.user_query.lower()
    concepts: list[str] = []
    difficulty = "beginner"
    agent = "concepts-agent"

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

    kafka_event = {
        "user_id": request.user_id,
        "user_query": request.user_query,
        "concepts": concepts,
        "difficulty_level": difficulty,
        "recommended_agent": agent,
        "event_type": "triage_complete",
    }
    await run_in_threadpool(publish_event, kafka_event)

    return TriageResponse(
        concepts=concepts,
        difficulty_level=difficulty,
        recommended_agent=agent,
    )


@app.get("/dapr/subscribe")
async def subscribe() -> list[dict[str, str]]:
    """Declare Dapr pub/sub subscriptions for this service."""
    return [
        {
            "pubsubname": "pubsub",
            "topic": KAFKA_TOPIC,
            "route": "/triage",
        }
    ]


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
