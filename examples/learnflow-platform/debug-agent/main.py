"""Debug agent: match common error patterns and publish struggle alerts."""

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
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "struggle.alerts")
DAPR_HTTP_PORT = os.getenv("DAPR_HTTP_PORT", "3500")
DAPR_APP_ID = os.getenv("DAPR_APP_ID", "debug-agent")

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


app = FastAPI(title="Debug Agent", version="1.0.0", lifespan=lifespan)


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


ERROR_PATTERNS: dict[str, dict[str, object]] = {
    "syntaxerror": {
        "root_cause": "Syntax error in code",
        "explanation": "The code contains invalid syntax that prevents it from being parsed correctly.",
        "fix_suggestion": "Check for missing colons, parentheses, or incorrect indentation near the reported line.",
        "similar": ["Check line endings", "Verify string quotes are closed", "Ensure proper indentation"],
    },
    "nameerror": {
        "root_cause": "Undefined variable or function",
        "explanation": "The code is trying to use a variable or function that has not been defined yet.",
        "fix_suggestion": "Define the variable/function before use, or check for typos in the name.",
        "similar": ["Check variable scope", "Verify import statements", "Look for typos"],
    },
    "typeerror": {
        "root_cause": "Type mismatch in operation",
        "explanation": "An operation received a value of an unexpected type.",
        "fix_suggestion": "Use an explicit type conversion or check that variables hold the expected type.",
        "similar": ["Add type checking", "Verify function arguments", "Check return values"],
    },
    "indexerror": {
        "root_cause": "List index out of range",
        "explanation": "The code attempted to access an element at an index beyond the collection length.",
        "fix_suggestion": "Check bounds before accessing elements and use len() to verify size.",
        "similar": ["Add bounds checking", "Use try/except", "Verify loop ranges"],
    },
    "keyerror": {
        "root_cause": "Missing dictionary key",
        "explanation": "The code tried to access a dictionary key that does not exist.",
        "fix_suggestion": "Use dict.get() with a default, or check key membership with the in operator.",
        "similar": ["Use .get() method", "Add key existence checks", "Verify data structure"],
    },
    "importerror": {
        "root_cause": "Missing module or package",
        "explanation": "The code is trying to import a module that is not installed or not on the import path.",
        "fix_suggestion": "Install the missing package or verify the import path for typos.",
        "similar": ["Check package installation", "Verify import paths", "Review requirements.txt"],
    },
}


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


@app.post("/debug", response_model=DebugResponse)
async def debug_code(request: DebugRequest) -> DebugResponse:
    """Match an error message against known patterns and publish a struggle alert."""
    logger.info("Debugging code for user %s", request.user_id)

    normalized_error = request.error_message.lower().replace(" ", "")
    pattern = next(
        (value for name, value in ERROR_PATTERNS.items() if name in normalized_error),
        {
            "root_cause": "Unknown error",
            "explanation": "The code encountered an unexpected error. Review the error message and stack trace carefully.",
            "fix_suggestion": "Search for the error message in documentation or community forums.",
            "similar": ["Check recent changes", "Review stack trace", "Isolate the issue"],
        },
    )

    kafka_event = {
        "user_id": request.user_id,
        "error_message": request.error_message,
        "language": request.language,
        "root_cause": pattern["root_cause"],
        "event_type": "debug_complete",
    }
    await run_in_threadpool(publish_event, kafka_event)

    return DebugResponse(
        user_id=request.user_id,
        root_cause=str(pattern["root_cause"]),
        explanation=str(pattern["explanation"]),
        fix_suggestion=str(pattern["fix_suggestion"]),
        similar_issues=list(pattern["similar"]),  # type: ignore[arg-type]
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
            "route": "/debug",
        }
    ]


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8003)
