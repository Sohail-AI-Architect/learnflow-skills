"""Unit tests for the four FastAPI agents with mocked Kafka and PostgreSQL."""

from __future__ import annotations

import uuid
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from conftest import PLATFORM_DIR, load_module_from_path

ENV_KEYS = (
    "KAFKA_BOOTSTRAP_SERVERS",
    "KAFKA_TOPIC",
    "POSTGRES_HOST",
    "POSTGRES_SERVICE_PORT",
    "POSTGRES_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "DATABASE_URL",
    "DAPR_HTTP_PORT",
    "DAPR_APP_ID",
)


def load_agent(monkeypatch: pytest.MonkeyPatch, agent_dir: str, env: dict[str, str] | None = None):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    if env:
        for key, value in env.items():
            monkeypatch.setenv(key, value)
    path = PLATFORM_DIR / agent_dir / "main.py"
    return load_module_from_path(path, f"agent_{agent_dir.replace('-', '_')}_{uuid.uuid4().hex}")


class FakeFuture:
    def __init__(self, topic: str) -> None:
        self.topic = topic
        self.partition = 0
        self.offset = 42

    def get(self, timeout: float | None = None):
        return SimpleNamespace(topic=self.topic, partition=self.partition, offset=self.offset)


class FakeProducer:
    instances: list["FakeProducer"] = []

    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs
        self.sent: list[tuple[str, dict[str, object]]] = []
        self.closed = False
        FakeProducer.instances.append(self)

    def send(self, topic: str, event: dict[str, object]) -> FakeFuture:
        self.sent.append((topic, event))
        return FakeFuture(topic)

    def close(self) -> None:
        self.closed = True


class BrokenProducer:
    def __init__(self, **kwargs: Any) -> None:
        raise RuntimeError("Kafka unavailable in test")


@pytest.fixture(autouse=True)
def reset_fake_producer() -> None:
    FakeProducer.instances.clear()


# ---------------------------------------------------------------------------
# Triage agent
# ---------------------------------------------------------------------------


def test_triage_agent_health_triage_and_kafka_publish(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = load_agent(monkeypatch, "triage-agent", {"KAFKA_BOOTSTRAP_SERVERS": "kafka-test:9092"})
    monkeypatch.setattr(agent, "KafkaProducer", FakeProducer)

    with TestClient(agent.app) as client:
        initial_health = client.get("/health")
        assert initial_health.status_code == 200
        assert initial_health.json()["status"] == "healthy"
        assert initial_health.json()["kafka_connected"] is False

        response = client.post(
            "/triage",
            json={
                "user_query": "How do I learn Python algorithms and data structures?",
                "user_id": "user-1",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["concepts"] == ["python", "algorithms", "data-structures"]
        assert body["difficulty_level"] == "intermediate"
        assert body["recommended_agent"] == "concepts-agent"

        connected_health = client.get("/health")
        assert connected_health.json()["kafka_connected"] is True

        subscribe = client.get("/dapr/subscribe")
        assert subscribe.status_code == 200
        assert subscribe.json() == [
            {"pubsubname": "pubsub", "topic": "learning.events", "route": "/triage"}
        ]

    fake = FakeProducer.instances[0]
    assert fake.kwargs["bootstrap_servers"] == "kafka-test:9092"
    assert fake.kwargs["acks"] == "all"
    assert fake.kwargs["retries"] == 3
    assert fake.closed is True
    assert len(fake.sent) == 1
    topic, event = fake.sent[0]
    assert topic == "learning.events"
    assert event["event_type"] == "triage_complete"
    assert event["user_id"] == "user-1"
    assert event["concepts"] == ["python", "algorithms", "data-structures"]
    assert event["difficulty_level"] == "intermediate"


def test_triage_agent_general_and_advanced_queries(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = load_agent(monkeypatch, "triage-agent")
    monkeypatch.setattr(agent, "KafkaProducer", BrokenProducer)

    with TestClient(agent.app) as client:
        general = client.post("/triage", json={"user_query": "Where do I start?", "user_id": "u"})
        assert general.status_code == 200
        assert general.json()["concepts"] == ["general-programming"]
        assert general.json()["difficulty_level"] == "beginner"

        advanced = client.post(
            "/triage",
            json={"user_query": "Teach me machine learning with JavaScript", "user_id": "u"},
        )
        assert advanced.status_code == 200
        assert "machine-learning" in advanced.json()["concepts"]
        assert "javascript" in advanced.json()["concepts"]
        assert advanced.json()["difficulty_level"] == "advanced"
        assert client.get("/health").json()["kafka_connected"] is False


# ---------------------------------------------------------------------------
# Concepts agent
# ---------------------------------------------------------------------------


def test_concepts_agent_without_database(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = load_agent(monkeypatch, "concepts-agent")
    assert agent.DATABASE_URL is None

    with TestClient(agent.app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json() == {
            "status": "healthy",
            "service": "concepts-agent",
            "postgres_connected": False,
        }

        explain = client.post(
            "/explain",
            json={"concepts": ["python"], "user_id": "u1", "difficulty_level": "beginner"},
        )
        assert explain.status_code == 200
        body = explain.json()
        assert body["concept"] == "python"
        assert "Python" in body["explanation"]
        assert len(body["examples"]) == 3
        assert "functions" in body["related_concepts"]
        assert body["resources"][0]["url"] == "https://docs.python.org"

        empty = client.post(
            "/explain",
            json={"concepts": [], "user_id": "u1", "difficulty_level": "beginner"},
        )
        assert empty.status_code == 400

        path = client.post(
            "/learning-path",
            json={"concepts": ["python", "unknown-topic"], "user_id": "u1", "difficulty_level": "beginner"},
        )
        assert path.status_code == 200
        path_body = path.json()
        assert len(path_body["concepts"]) == 2
        assert path_body["concepts"][1]["concept"] == "unknown-topic"
        assert "Detailed explanation" in path_body["concepts"][1]["explanation"]
        assert path_body["estimated_time"] == "60 minutes"


def test_concepts_agent_builds_url_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = load_agent(
        monkeypatch,
        "concepts-agent",
        {
            "POSTGRES_HOST": "db.internal",
            "POSTGRES_SERVICE_PORT": "5433",
            "POSTGRES_DB": "learnflow_test",
            "POSTGRES_USER": "tester",
            "POSTGRES_PASSWORD": "unit-test-placeholder-value",
        },
    )
    url = agent.DATABASE_URL
    assert url is not None
    assert url.drivername == "postgresql+psycopg2"
    assert url.host == "db.internal"
    assert url.port == 5433
    assert url.database == "learnflow_test"
    assert url.username == "tester"
    assert url.password == "unit-test-placeholder-value"

    override = load_agent(
        monkeypatch,
        "concepts-agent",
        {"DATABASE_URL": "postgresql+psycopg2://tester@db.internal:5432/learnflow"},
    )
    assert override.DATABASE_URL == "postgresql+psycopg2://tester@db.internal:5432/learnflow"


def test_concepts_agent_invalid_port_disables_database(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = load_agent(
        monkeypatch,
        "concepts-agent",
        {"POSTGRES_PASSWORD": "unit-test-placeholder-value", "POSTGRES_SERVICE_PORT": "not-a-port"},
    )
    assert agent.DATABASE_URL is None


class FakeConnection:
    def __init__(self, log: list[tuple[str, Any]], fail_on_insert: bool = False) -> None:
        self.log = log
        self.fail_on_insert = fail_on_insert

    def execute(self, statement: Any, params: dict[str, Any] | None = None) -> None:
        text = str(statement)
        self.log.append((text, params))
        if self.fail_on_insert and "INSERT INTO concept_log" in text:
            raise RuntimeError("simulated database failure")


class FakeBegin:
    def __init__(self, connection: FakeConnection) -> None:
        self.connection = connection

    def __enter__(self) -> FakeConnection:
        return self.connection

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class FakeEngine:
    def __init__(self, log: list[tuple[str, Any]], fail_on_insert: bool = False) -> None:
        self.connection = FakeConnection(log, fail_on_insert=fail_on_insert)
        self.disposed = False

    def begin(self) -> FakeBegin:
        return FakeBegin(self.connection)

    def connect(self) -> FakeBegin:
        return FakeBegin(self.connection)

    def dispose(self) -> None:
        self.disposed = True


@pytest.mark.parametrize("fail_on_insert", [False, True])
def test_concepts_agent_logs_to_postgres_best_effort(
    monkeypatch: pytest.MonkeyPatch, fail_on_insert: bool
) -> None:
    agent = load_agent(monkeypatch, "concepts-agent")
    log: list[tuple[str, Any]] = []
    fake_engine = FakeEngine(log, fail_on_insert=fail_on_insert)
    monkeypatch.setattr(agent, "ensure_schema", lambda: None)
    monkeypatch.setattr(agent, "db_engine", fake_engine)

    with TestClient(agent.app) as client:
        assert client.get("/health").json()["postgres_connected"] is True
        response = client.post(
            "/explain",
            json={"concepts": ["python"], "user_id": "user-7", "difficulty_level": "advanced"},
        )
        assert response.status_code == 200
        assert response.json()["concept"] == "python"

    assert fake_engine.disposed is True
    assert len(log) == 1
    statement, params = log[0]
    assert "INSERT INTO concept_log" in statement
    assert params == {"uid": "user-7", "concept": "python", "difficulty": "advanced"}


# ---------------------------------------------------------------------------
# Code review agent
# ---------------------------------------------------------------------------


def test_code_review_agent_publishes_review_event(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = load_agent(monkeypatch, "code-review-agent")
    monkeypatch.setattr(agent, "KafkaProducer", FakeProducer)

    code = 'def add(a: int, b: int) -> int:\n    """Add two numbers."""\n\n    return a + b\n'
    with TestClient(agent.app) as client:
        assert client.get("/health").json()["kafka_connected"] is False
        response = client.post(
            "/review",
            json={"user_id": "u2", "code": code, "language": "python", "problem": "Two Sum"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["user_id"] == "u2"
        assert body["score"] == 100
        assert len(body["strengths"]) >= 3
        assert body["improvements"] == []
        assert len(body["suggestions"]) == 2
        assert client.get("/health").json()["kafka_connected"] is True
        assert client.get("/dapr/subscribe").json() == [
            {"pubsubname": "pubsub", "topic": "code.submissions", "route": "/review"}
        ]

    fake = FakeProducer.instances[0]
    assert fake.closed is True
    topic, event = fake.sent[0]
    assert topic == "code.submissions"
    assert event["event_type"] == "review_complete"
    assert event["score"] == 100
    assert event["problem"] == "Two Sum"


def test_code_review_agent_handles_plain_code_and_no_kafka(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = load_agent(monkeypatch, "code-review-agent")
    monkeypatch.setattr(agent, "KafkaProducer", BrokenProducer)

    with TestClient(agent.app) as client:
        response = client.post(
            "/review",
            json={"user_id": "u3", "code": "x=1", "language": "python", "problem": "Warmup"},
        )
        assert response.status_code == 200
        body = response.json()
        assert 0 <= body["score"] <= 100
        assert len(body["improvements"]) == 3
        assert body["strengths"] == ["Code is concise and manageable"]
        assert client.get("/health").json()["kafka_connected"] is False


def test_code_review_agent_invokes_dapr_target(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = load_agent(monkeypatch, "code-review-agent")
    requested_urls: list[str] = []

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, str]:
            return {"status": "healthy"}

    class FakeAsyncClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            assert kwargs["timeout"] == 10.0

        async def __aenter__(self) -> "FakeAsyncClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        async def get(self, url: str) -> FakeResponse:
            requested_urls.append(url)
            return FakeResponse()

    monkeypatch.setattr(agent.httpx, "AsyncClient", FakeAsyncClient)
    with TestClient(agent.app) as client:
        response = client.post("/invoke/triage-agent")
        assert response.status_code == 200
        assert response.json() == {"target": "triage-agent", "status": {"status": "healthy"}}

    assert requested_urls == ["http://localhost:3500/v1.0/invoke/triage-agent/method/health"]


def test_code_review_agent_invoke_error_returns_502(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = load_agent(monkeypatch, "code-review-agent")

    class FailingAsyncClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        async def __aenter__(self) -> "FailingAsyncClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:
            return False

        async def get(self, url: str):
            raise httpx.ConnectError("cannot connect")

    monkeypatch.setattr(agent.httpx, "AsyncClient", FailingAsyncClient)
    with TestClient(agent.app) as client:
        response = client.post("/invoke/missing-agent")
        assert response.status_code == 502
        assert "Failed to invoke missing-agent" in response.json()["detail"]


# ---------------------------------------------------------------------------
# Debug agent
# ---------------------------------------------------------------------------


def test_debug_agent_matches_patterns_and_publishes(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = load_agent(monkeypatch, "debug-agent")
    monkeypatch.setattr(agent, "KafkaProducer", FakeProducer)

    with TestClient(agent.app) as client:
        assert client.get("/health").json()["kafka_connected"] is False
        response = client.post(
            "/debug",
            json={
                "user_id": "u4",
                "code": "def broken(:\n    pass",
                "error_message": "SyntaxError: invalid syntax",
                "language": "python",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["root_cause"] == "Syntax error in code"
        assert "syntax" in body["explanation"].lower()
        assert body["fix_suggestion"]
        assert len(body["similar_issues"]) == 3
        assert client.get("/health").json()["kafka_connected"] is True
        assert client.get("/dapr/subscribe").json() == [
            {"pubsubname": "pubsub", "topic": "struggle.alerts", "route": "/debug"}
        ]

    fake = FakeProducer.instances[0]
    assert fake.closed is True
    topic, event = fake.sent[0]
    assert topic == "struggle.alerts"
    assert event["event_type"] == "debug_complete"
    assert event["root_cause"] == "Syntax error in code"
    assert event["language"] == "python"


def test_debug_agent_unknown_error_and_no_kafka(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = load_agent(monkeypatch, "debug-agent")
    monkeypatch.setattr(agent, "KafkaProducer", BrokenProducer)

    with TestClient(agent.app) as client:
        response = client.post(
            "/debug",
            json={
                "user_id": "u5",
                "code": "print(1)",
                "error_message": "Something unexpected happened",
                "language": "python",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["root_cause"] == "Unknown error"
        assert len(body["similar_issues"]) == 3
        assert client.get("/health").json()["kafka_connected"] is False
