"""Concepts agent: explain programming concepts and log queries to PostgreSQL."""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, URL

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres")
POSTGRES_PORT = os.getenv("POSTGRES_SERVICE_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "learnflow")
POSTGRES_USER = os.getenv("POSTGRES_USER", "learnflow")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")


def build_database_url() -> Optional[URL | str]:
    """Build a connection URL from explicit env vars; never use a fallback password."""
    configured = os.getenv("DATABASE_URL")
    if configured:
        return configured
    if not POSTGRES_PASSWORD:
        return None
    try:
        port = int(POSTGRES_PORT)
    except ValueError:
        logger.warning("Invalid POSTGRES_SERVICE_PORT; database logging disabled")
        return None
    return URL.create(
        "postgresql+psycopg2",
        username=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        host=POSTGRES_HOST,
        port=port,
        database=POSTGRES_DB,
    )


DATABASE_URL = build_database_url()
db_engine: Engine | None = None


def get_db() -> Engine | None:
    """Return a verified database engine, or None when PostgreSQL is unavailable."""
    global db_engine
    if db_engine is not None:
        return db_engine
    if DATABASE_URL is None:
        return None

    engine: Engine | None = None
    try:
        engine = create_engine(
            DATABASE_URL,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 3},
        )
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 - database is optional for explanations
        logger.warning("PostgreSQL not available: %s", exc)
        if engine is not None:
            engine.dispose()
        return None

    db_engine = engine
    logger.info("Connected to PostgreSQL at %s:%s/%s", POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB)
    return db_engine


def ensure_schema() -> None:
    """Create the analytics table when a database connection is available."""
    db = get_db()
    if db is None:
        return
    try:
        with db.begin() as connection:
            connection.execute(
                text(
                    """
                    CREATE TABLE IF NOT EXISTS concept_log (
                        id SERIAL PRIMARY KEY,
                        user_id VARCHAR(255),
                        concept VARCHAR(255),
                        difficulty VARCHAR(50),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
            )
    except Exception as exc:  # noqa: BLE001 - schema setup must not block startup
        logger.warning("Could not initialize DB tables: %s", exc)


def close_db() -> None:
    global db_engine
    if db_engine is not None:
        db_engine.dispose()
        db_engine = None


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    ensure_schema()
    yield
    close_db()


app = FastAPI(title="Concepts Agent", version="1.0.0", lifespan=lifespan)

CONCEPT_DB: dict[str, dict[str, object]] = {
    "python": {
        "explanation": (
            "Python is a high-level, interpreted programming language known for "
            "its simplicity and readability."
        ),
        "examples": [
            "print('Hello, World!')",
            "def greet(name): return f'Hello, {name}!'",
            "numbers = [1, 2, 3, 4, 5]",
        ],
        "related_concepts": ["variables", "functions", "data-types"],
        "resources": [
            {"title": "Python Official Docs", "url": "https://docs.python.org"},
            {
                "title": "Python Tutorial",
                "url": "https://www.python.org/about/gettingstarted/",
            },
        ],
    },
    "javascript": {
        "explanation": (
            "JavaScript is a versatile programming language primarily used for "
            "web development."
        ),
        "examples": [
            "console.log('Hello, World!');",
            "const greet = (name) => `Hello, ${name}!`;",
            "const numbers = [1, 2, 3, 4, 5];",
        ],
        "related_concepts": ["dom", "async-await", "promises"],
        "resources": [
            {
                "title": "MDN Web Docs",
                "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript",
            }
        ],
    },
    "algorithms": {
        "explanation": (
            "Algorithms are step-by-step procedures for solving problems or "
            "performing computations."
        ),
        "examples": ["Binary Search", "Bubble Sort", "Depth-First Search"],
        "related_concepts": ["data-structures", "complexity", "optimization"],
        "resources": [
            {
                "title": "Introduction to Algorithms",
                "url": "https://mitpress.mit.edu/books/introduction-algorithms",
            }
        ],
    },
}


class ConceptRequest(BaseModel):
    concepts: List[str]
    user_id: str
    difficulty_level: str


class ConceptResponse(BaseModel):
    concept: str
    explanation: str
    examples: List[str]
    related_concepts: List[str]
    resources: List[Dict[str, str]]


class LearningPathResponse(BaseModel):
    concepts: List[ConceptResponse]
    estimated_time: str


@app.get("/health")
async def health_check() -> dict[str, object]:
    db_ok = get_db() is not None
    return {
        "status": "healthy",
        "service": "concepts-agent",
        "postgres_connected": db_ok,
    }


@app.post("/explain", response_model=ConceptResponse)
async def explain_concept(request: ConceptRequest) -> ConceptResponse:
    """Return an explanation for the first requested concept and log the query."""
    logger.info("Explaining concepts for user %s", request.user_id)

    if not request.concepts:
        raise HTTPException(status_code=400, detail="No concepts provided")

    concept = request.concepts[0]
    concept_data = CONCEPT_DB.get(
        concept,
        {
            "explanation": f"Detailed explanation for {concept} concept.",
            "examples": [f"Example 1 for {concept}", f"Example 2 for {concept}"],
            "related_concepts": ["related-1", "related-2"],
            "resources": [{"title": f"{concept} resources", "url": "#"}],
        },
    )

    db = get_db()
    if db is not None:
        try:
            with db.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO concept_log (user_id, concept, difficulty) "
                        "VALUES (:uid, :concept, :difficulty)"
                    ),
                    {
                        "uid": request.user_id,
                        "concept": concept,
                        "difficulty": request.difficulty_level,
                    },
                )
            logger.info("Logged concept query to PostgreSQL: %s", concept)
        except Exception as exc:  # noqa: BLE001 - logging is best effort
            logger.warning("Could not log to PostgreSQL: %s", exc)

    return ConceptResponse(
        concept=concept,
        explanation=str(concept_data["explanation"]),
        examples=list(concept_data["examples"]),  # type: ignore[arg-type]
        related_concepts=list(concept_data["related_concepts"]),  # type: ignore[arg-type]
        resources=list(concept_data["resources"]),  # type: ignore[arg-type]
    )


@app.post("/learning-path", response_model=LearningPathResponse)
async def generate_learning_path(request: ConceptRequest) -> LearningPathResponse:
    """Build a learning path by explaining each requested concept in order."""
    logger.info("Generating learning path for user %s", request.user_id)

    concepts_responses = []
    for concept in request.concepts:
        concept_request = ConceptRequest(
            concepts=[concept],
            user_id=request.user_id,
            difficulty_level=request.difficulty_level,
        )
        concepts_responses.append(await explain_concept(concept_request))

    return LearningPathResponse(
        concepts=concepts_responses,
        estimated_time=f"{len(request.concepts) * 30} minutes",
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
