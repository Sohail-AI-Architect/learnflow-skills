"""Static checks for the example Kubernetes manifests, Dockerfiles, and proxy."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from conftest import PLATFORM_DIR

K8S_DIR = PLATFORM_DIR / "k8s"

EXPECTED_DEPLOYMENTS = {
    ("learnflow", "kafka"): ("kafka", 9092),
    ("learnflow", "postgres"): ("postgres", 5432),
    ("learnflow", "triage-agent"): ("triage-agent", 8000),
    ("learnflow", "concepts-agent"): ("concepts-agent", 8001),
    ("learnflow", "code-review-agent"): ("code-review-agent", 8002),
    ("learnflow", "debug-agent"): ("debug-agent", 8003),
    ("learnflow", "frontend"): ("frontend", 3000),
}


def load_yaml_docs(path: Path) -> list[dict]:
    docs = list(yaml.safe_load_all(path.read_text(encoding="utf-8")))
    assert all(isinstance(doc, dict) for doc in docs), path
    return docs


def test_long_lived_pods_are_hardened_and_observable() -> None:
    docs: list[dict] = []
    for path in sorted(K8S_DIR.glob("*.yaml")):
        docs.extend(load_yaml_docs(path))
    docs.extend(load_yaml_docs(PLATFORM_DIR / "docs" / "deployment.yaml"))

    kinds = [doc["kind"] for doc in docs]
    assert "Secret" not in kinds
    assert kinds.count("Namespace") == 2
    namespaces = {
        doc["metadata"]["name"] for doc in docs if doc["kind"] == "Namespace"
    }
    assert namespaces == {"learnflow", "docs"}

    for doc in docs:
        if doc["kind"] == "PersistentVolumeClaim":
            assert doc["metadata"]["namespace"] == "learnflow"
            assert doc["spec"]["accessModes"] == ["ReadWriteOnce"]
            continue
        if doc["kind"] not in {"Deployment", "Service"}:
            continue
        namespace = doc["metadata"]["namespace"]
        assert namespace in namespaces, doc["metadata"]["name"]

    seen: set[tuple[str, str]] = set()
    for doc in docs:
        if doc["kind"] != "Deployment":
            continue
        name = doc["metadata"]["name"]
        namespace = doc["metadata"]["namespace"]
        expected = EXPECTED_DEPLOYMENTS.get((namespace, name))
        if expected is not None:
            seen.add((namespace, name))
        pod_spec = doc["spec"]["template"]["spec"]
        pod_security = pod_spec["securityContext"]
        assert pod_security["runAsNonRoot"] is True, name
        assert pod_security["seccompProfile"]["type"] == "RuntimeDefault", name
        container = pod_spec["containers"][0]
        if expected is not None:
            assert container["name"] == expected[0]
            assert container["ports"][0]["containerPort"] == expected[1]
        container_security = container["securityContext"]
        assert container_security["allowPrivilegeEscalation"] is False, name
        assert "ALL" in container_security["capabilities"]["drop"], name
        resources = container["resources"]
        assert resources["requests"]["cpu"] and resources["requests"]["memory"], name
        assert resources["limits"]["cpu"] and resources["limits"]["memory"], name
        assert "livenessProbe" in container and "readinessProbe" in container, name
        for env_entry in container.get("env", []):
            if env_entry["name"] == "POSTGRES_PASSWORD":
                assert "value" not in env_entry, "literal database password found"
                assert env_entry["valueFrom"]["secretKeyRef"] == {
                    "name": "learnflow-secrets",
                    "key": "POSTGRES_PASSWORD",
                }
                break
        else:
            if name == "concepts-agent":
                pytest.fail("concepts-agent must reference the database password Secret")

    assert seen == set(EXPECTED_DEPLOYMENTS)


def test_services_and_cross_component_contracts() -> None:
    docs: list[dict] = []
    for path in sorted(K8S_DIR.glob("*.yaml")):
        docs.extend(load_yaml_docs(path))

    services = {
        (doc["metadata"]["namespace"], doc["metadata"]["name"]): doc
        for doc in docs
        if doc["kind"] == "Service"
    }
    assert services[("learnflow", "kafka")]["spec"]["ports"][0]["port"] == 9092
    assert services[("learnflow", "postgres")]["spec"]["ports"][0]["port"] == 5432
    assert services[("learnflow", "frontend")]["spec"]["ports"][0]["targetPort"] == "http"
    assert services[("learnflow", "triage-agent")]["spec"]["ports"][0]["port"] == 8000
    assert services[("learnflow", "concepts-agent")]["spec"]["ports"][0]["port"] == 8001
    assert services[("learnflow", "code-review-agent")]["spec"]["ports"][0]["port"] == 8002
    assert services[("learnflow", "debug-agent")]["spec"]["ports"][0]["port"] == 8003

    deployments = {
        (doc["metadata"]["namespace"], doc["metadata"]["name"]): doc
        for doc in docs
        if doc["kind"] == "Deployment"
    }

    def env_map(name: str) -> dict[str, object]:
        container = deployments[("learnflow", name)]["spec"]["template"]["spec"]["containers"][0]
        return {item["name"]: item.get("value") for item in container["env"]}

    kafka_env = env_map("kafka")
    assert kafka_env["KAFKA_ADVERTISED_LISTENERS"] == "PLAINTEXT://kafka:9092"
    assert kafka_env["KAFKA_PROCESS_ROLES"] == "broker,controller"
    assert kafka_env["KAFKA_LOG_DIRS"] == "/var/lib/kafka/data"
    assert env_map("triage-agent")["KAFKA_BOOTSTRAP_SERVERS"] == "kafka:9092"
    assert env_map("triage-agent")["KAFKA_TOPIC"] == "learning.events"
    assert env_map("code-review-agent")["KAFKA_TOPIC"] == "code.submissions"
    assert env_map("debug-agent")["KAFKA_TOPIC"] == "struggle.alerts"
    assert env_map("concepts-agent")["POSTGRES_HOST"] == "postgres"
    assert env_map("concepts-agent")["POSTGRES_SERVICE_PORT"] == "5432"
    assert env_map("frontend")["TRIAGE_AGENT_URL"] == "http://triage-agent:8000"
    assert env_map("frontend")["CONCEPTS_AGENT_URL"] == "http://concepts-agent:8001"
    assert all(not key.startswith("NEXT_PUBLIC_") for key in env_map("frontend"))

    for name in ("kafka", "postgres"):
        volumes = deployments[("learnflow", name)]["spec"]["template"]["spec"]["volumes"]
        assert volumes and volumes[0]["persistentVolumeClaim"]["claimName"] == f"{name}-data"


def test_dockerfiles_are_clean() -> None:
    dockerfiles = [
        PLATFORM_DIR / "triage-agent" / "Dockerfile",
        PLATFORM_DIR / "concepts-agent" / "Dockerfile",
        PLATFORM_DIR / "code-review-agent" / "Dockerfile",
        PLATFORM_DIR / "debug-agent" / "Dockerfile",
        PLATFORM_DIR / "frontend" / "Dockerfile",
        PLATFORM_DIR / "docs" / "Dockerfile",
    ]
    for path in dockerfiles:
        content = path.read_text(encoding="utf-8")
        assert "2>/dev/null" not in content, path
        assert "|| true" not in content, path
        assert content.endswith("\n"), path
    frontend = (PLATFORM_DIR / "frontend" / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY package.json package-lock.json ./" in frontend
    assert "RUN npm ci --no-audit --no-fund" in frontend
    docs = (PLATFORM_DIR / "docs" / "Dockerfile").read_text(encoding="utf-8")
    assert "nginxinc/nginx-unprivileged" in docs


def test_frontend_uses_server_side_proxy_not_cluster_dns() -> None:
    frontend_src = PLATFORM_DIR / "frontend" / "src"
    page = (frontend_src / "app" / "page.tsx").read_text(encoding="utf-8")
    route = (frontend_src / "app" / "api" / "learning-path" / "route.ts").read_text(encoding="utf-8")

    assert "triage-agent:8000" not in page
    assert "concepts-agent:8001" not in page
    assert "NEXT_PUBLIC_" not in page
    assert "http://" not in page
    assert "/api/learning-path" in page
    assert "process.env.TRIAGE_AGENT_URL" in route
    assert "process.env.CONCEPTS_AGENT_URL" in route
    assert "secret" not in route.lower()
    assert "password" not in route.lower()

    all_frontend_source = "\n".join(
        path.read_text(encoding="utf-8")
        for path in frontend_src.rglob("*")
        if path.suffix in {".ts", ".tsx", ".css"}
    )
    assert "PGPASSWORD" not in all_frontend_source
    assert "POSTGRES_PASSWORD" not in all_frontend_source
