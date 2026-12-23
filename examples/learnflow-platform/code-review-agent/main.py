"""Code review agent: analyze submissions and publish review events to Kafka."""

from __future__ import annotations

import json
import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator, List

import httpx
from fastapi import FastAPI, HTTPException
from kafka import KafkaProducer
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "code.submissions")
DAPR_HTTP_PORT = os.getenv("DAPR_HTTP_PORT", "3500")
DAPR_APP_ID = os.getenv("DAPR_APP_ID", "code-review-agent")

producer: KafkaProducer | None = None


def get_producer() -> KafkaProducer | None:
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
        except Exception as exc:  # noqa: BLE001 - Kafka is optional at startup
            logger.warning("Kafka not available: %s", exc)
    return producer


def close_producer() -> None:
    global producer
    if producer is not None:
        try:
            producer.close()
        except Exception as exc:  # noqa: BLE001 - shutdown must not raise
            logger.warning("Kafka producer close failed: %s", exc)
        finally:
            producer = None


def publish_event(event: dict[str, object]) -> None:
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
    except Exception as exc:  # noqa: BLE001 - publishing is best effort
        logger.error("Error publishing to Kafka: %s", exc)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    close_producer()


app = FastAPI(title="Code Review Agent", version="1.0.0", lifespan=lifespan)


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
async def health_check() -> dict[str, object]:
    kafka_ok = producer is not None
    return {
        "status": "healthy",
        "service": DAPR_APP_ID,
        "kafka_connected": kafka_ok,
        "note": (
            "Kafka producer is initialized"
            if kafka_ok
            else "Kafka producer is not initialized; events are skipped until Kafka is reachable"
        ),
    }


@app.post("/review", response_model=ReviewFeedback)
async def review_code(submission: CodeSubmission) -> ReviewFeedback:
    """Run lightweight heuristic checks and publish a review event."""
    logger.info("Reviewing code for user %s: %s", submission.user_id, submission.problem)

    lines = submission.code.split("\n")
    has_documentation = any(
        "'''" in line or '"""' in line or line.lstrip().startswith("#") for line in lines
    )
    has_type_hints = ":" in submission.code and "def " in submission.code
    has_blank_lines = any(line.strip() == "" for line in lines)

    strengths: list[str] = []
    improvements: list[str] = []

    if len(lines) < 100:
        strengths.append("Code is concise and manageable")
    else:
        improvements.append("Consider breaking down into smaller functions")

    if has_documentation:
        strengths.append("Code includes documentation/comments")
    else:
        improvements.append("Add docstrings or comments to improve readability")

    if has_type_hints:
        strengths.append("Uses type hints for better code clarity")
    else:
        improvements.append("Consider adding type hints to function signatures")

    if has_blank_lines:
        strengths.append("Good use of whitespace for readability")
    else:
        improvements.append("Add blank lines between logical sections")

    score = max(0, min(100, 60 + len(strengths) * 10 - len(improvements) * 5))
    suggestions = [
        f"Consider adding unit tests for {submission.problem}",
        "Run a linter to ensure consistent code style",
    ]

    kafka_event = {
        "user_id": submission.user_id,
        "problem": submission.problem,
        "language": submission.language,
        "score": score,
        "strengths": strengths,
        "improvements": improvements,
        "event_type": "review_complete",
    }
    await run_in_threadpool(publish_event, kafka_event)

    return ReviewFeedback(
        user_id=submission.user_id,
        score=score,
        strengths=strengths,
        improvements=improvements,
        suggestions=suggestions,
    )


@app.post("/invoke/{target}")
async def invoke_agent(target: str) -> dict[str, object]:
    """Invoke another Dapr-enabled agent's health endpoint."""
    url = f"http://localhost:{DAPR_HTTP_PORT}/v1.0/invoke/{target}/method/health"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            return {"target": target, "status": response.json()}
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Failed to invoke {target}: {exc}") from exc


@app.get("/dapr/subscribe")
async def subscribe() -> list[dict[str, str]]:
    return [
        {
            "pubsubname": "pubsub",
            "topic": KAFKA_TOPIC,
            "route": "/review",
        }
    ]


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8002)
