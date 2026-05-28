from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
import json
import httpx
import os
import logging
from sqlalchemy import create_engine, text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "learning-events")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres")
POSTGRES_PORT = os.getenv("POSTGRES_SERVICE_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "learnflow")
POSTGRES_USER = os.getenv("POSTGRES_USER", "learnflow")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "learnflow123")

DATABASE_URL = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"

app = FastAPI(title="Concepts Agent", version="1.0.0")

# Database connection
db_engine = None


def get_db():
    global db_engine
    if db_engine is None:
        try:
            db_engine = create_engine(DATABASE_URL)
            with db_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info(f"Connected to PostgreSQL at {POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}")
        except Exception as e:
            logger.warning(f"PostgreSQL not available: {e}")
    return db_engine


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
async def health_check():
    db = get_db()
    db_ok = db is not None
    return {
        "status": "healthy",
        "service": "concepts-agent",
        "postgres_connected": db_ok,
    }


@app.on_event("startup")
async def startup():
    # Initialize DB tables if connected
    db = get_db()
    if db:
        try:
            with db.connect() as conn:
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS concept_log (
                        id SERIAL PRIMARY KEY,
                        user_id VARCHAR(255),
                        concept VARCHAR(255),
                        difficulty VARCHAR(50),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                conn.commit()
                logger.info("Database tables initialized")
        except Exception as e:
            logger.warning(f"Could not initialize DB tables: {e}")


@app.on_event("shutdown")
async def shutdown():
    global db_engine
    if db_engine:
        db_engine.dispose()
        logger.info("Database engine disposed")


@app.post("/explain", response_model=ConceptResponse)
async def explain_concept(request: ConceptRequest):
    """
    Provide detailed explanations for programming concepts.
    Logs query to PostgreSQL for analytics.
    """
    logger.info(f"Explaining concepts for user {request.user_id}: {request.concepts}")

    if not request.concepts:
        raise HTTPException(status_code=400, detail="No concepts provided")

    concept = request.concepts[0]

    # Mock concept explanations
    concept_db = {
        "python": {
            "explanation": "Python is a high-level, interpreted programming language known for its simplicity and readability.",
            "examples": [
                "print('Hello, World!')",
                "def greet(name): return f'Hello, {name}!'",
                "numbers = [1, 2, 3, 4, 5]"
            ],
            "related_concepts": ["variables", "functions", "data-types"],
            "resources": [
                {"title": "Python Official Docs", "url": "https://docs.python.org"},
                {"title": "Python Tutorial", "url": "https://www.python.org/about/gettingstarted/"}
            ]
        },
        "javascript": {
            "explanation": "JavaScript is a versatile programming language primarily used for web development.",
            "examples": [
                "console.log('Hello, World!');",
                "const greet = (name) => `Hello, ${name}!`;",
                "const numbers = [1, 2, 3, 4, 5];"
            ],
            "related_concepts": ["dom", "async-await", "promises"],
            "resources": [
                {"title": "MDN Web Docs", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript"}
            ]
        },
        "algorithms": {
            "explanation": "Algorithms are step-by-step procedures for solving problems or performing computations.",
            "examples": [
                "Binary Search",
                "Bubble Sort",
                "Depth-First Search"
            ],
            "related_concepts": ["data-structures", "complexity", "optimization"],
            "resources": [
                {"title": "Introduction to Algorithms", "url": "https://mitpress.mit.edu/books/introduction-algorithms"}
            ]
        }
    }

    concept_data = concept_db.get(concept, {
        "explanation": f"Detailed explanation for {concept} concept.",
        "examples": [f"Example 1 for {concept}", f"Example 2 for {concept}"],
        "related_concepts": ["related-1", "related-2"],
        "resources": [{"title": f"{concept} resources", "url": "#"}]
    })

    # Log to PostgreSQL
    db = get_db()
    if db:
        try:
            with db.connect() as conn:
                conn.execute(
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
                conn.commit()
                logger.info(f"Logged concept query to PostgreSQL: {concept}")
        except Exception as e:
            logger.warning(f"Could not log to PostgreSQL: {e}")

    return ConceptResponse(
        concept=concept,
        explanation=concept_data["explanation"],
        examples=concept_data["examples"],
        related_concepts=concept_data["related_concepts"],
        resources=concept_data["resources"]
    )


@app.post("/learning-path", response_model=LearningPathResponse)
async def generate_learning_path(request: ConceptRequest):
    """
    Generate a personalized learning path based on concepts and difficulty.
    """
    logger.info(f"Generating learning path for user {request.user_id}")

    concepts_responses = []
    for concept in request.concepts:
        concept_req = ConceptRequest(
            concepts=[concept],
            user_id=request.user_id,
            difficulty_level=request.difficulty_level
        )
        concept_resp = await explain_concept(concept_req)
        concepts_responses.append(concept_resp)

    estimated_time = f"{len(request.concepts) * 30} minutes"

    return LearningPathResponse(
        concepts=concepts_responses,
        estimated_time=estimated_time
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
