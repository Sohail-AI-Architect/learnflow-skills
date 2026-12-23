"""Tests for the five skills: generators, verifiers, and deploy scripts."""

from __future__ import annotations

import json
import subprocess
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from fastapi.testclient import TestClient

from conftest import (
    SKILLS_DIR,
    load_module_from_path,
    run_bash,
    run_deploy_with_stubs,
    to_posix,
)

PLACEHOLDERS = ("__AGENT_NAME__", "__AGENT_PORT__", "__APP_NAME__", "__PORT__", "__SITE_NAME__")


def snapshot_text_files(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in root.rglob("*")
        if path.is_file()
    }


def assert_no_placeholders(files: dict[str, str]) -> None:
    for relative, content in files.items():
        for placeholder in PLACEHOLDERS:
            assert placeholder not in content, f"{placeholder} left in {relative}"


# ---------------------------------------------------------------------------
# Generators
# ---------------------------------------------------------------------------


def test_fastapi_dapr_agent_generator_creates_valid_scaffold(
    tmp_path: Path, bash: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = SKILLS_DIR / "fastapi-dapr-agent" / "scripts" / "generate.sh"
    result = run_bash(bash, [to_posix(script), "my-agent", "generated-agent", "8123"], cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    assert "OK: FastAPI Dapr agent generated" in result.stdout

    out = tmp_path / "generated-agent"
    expected = {"main.py", "requirements.txt", "Dockerfile", "deployment.yaml", "README.md"}
    assert expected.issubset({path.name for path in out.iterdir()})
    files = snapshot_text_files(out)
    assert_no_placeholders(files)

    main_source = files["main.py"]
    assert "AGENT_PORT" not in main_source
    assert 'os.getenv("PORT", "8123")' in main_source
    assert 'os.getenv("DAPR_APP_ID", "my-agent")' in main_source
    compile(main_source, "main.py", "exec")

    dockerfile = files["Dockerfile"]
    assert "2>/dev/null" not in dockerfile
    assert "|| true" not in dockerfile
    assert "EXPOSE 8123" in dockerfile
    assert '"--port", "8123"' in dockerfile

    docs = list(yaml.safe_load_all(files["deployment.yaml"]))
    assert len(docs) == 2
    service, deployment = docs
    assert service["spec"]["ports"][0]["port"] == 8123
    pod_spec = deployment["spec"]["template"]["spec"]
    annotations = deployment["spec"]["template"]["metadata"]["annotations"]
    assert annotations["dapr.io/app-id"] == "my-agent"
    assert annotations["dapr.io/app-port"] == "8123"
    container = pod_spec["containers"][0]
    assert container["ports"][0]["containerPort"] == 8123
    env_names = {item["name"]: item.get("value") for item in container["env"]}
    assert env_names["PORT"] == "8123"
    assert container["livenessProbe"]["httpGet"]["port"] == 8123

    monkeypatch.delenv("DAPR_APP_ID", raising=False)
    generated_main = load_module_from_path(out / "main.py", f"generated_agent_{uuid.uuid4().hex}")
    with TestClient(generated_main.app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json() == {"status": "healthy", "service": "my-agent"}

    verify = load_module_from_path(
        SKILLS_DIR / "fastapi-dapr-agent" / "scripts" / "verify.py",
        f"fastapi_verify_{uuid.uuid4().hex}",
    )
    original_argv = sys.argv
    try:
        sys.argv = ["verify.py", str(out)]
        assert verify.main() == 0
    finally:
        sys.argv = original_argv


@pytest.mark.parametrize(
    ("name", "port", "message"),
    [
        ("Bad_Name", "8000", "agent-name must be a lowercase DNS label"),
        ("good-name", "70000", "port must be an integer between 1 and 65535"),
        ("good-name", "not-a-port", "port must be an integer between 1 and 65535"),
    ],
)
def test_fastapi_generator_rejects_invalid_arguments(
    tmp_path: Path, bash: str, name: str, port: str, message: str
) -> None:
    script = SKILLS_DIR / "fastapi-dapr-agent" / "scripts" / "generate.sh"
    result = run_bash(bash, [to_posix(script), name, "generated-agent", port], cwd=tmp_path)
    assert result.returncode != 0
    assert "FAIL: Generation failed" in result.stderr
    assert message in result.stderr
    assert not (tmp_path / "generated-agent" / "main.py").exists()


def test_fastapi_verifier_reports_missing_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    verify = load_module_from_path(
        SKILLS_DIR / "fastapi-dapr-agent" / "scripts" / "verify.py",
        f"fastapi_verify_{uuid.uuid4().hex}",
    )
    original_argv = sys.argv
    try:
        sys.argv = ["verify.py", str(tmp_path / "missing")]
        assert verify.main() == 1
    finally:
        sys.argv = original_argv
    output = capsys.readouterr().out
    assert "FAIL: Generation failed: missing 5 files:" in output


def test_nextjs_generator_creates_valid_scaffold(tmp_path: Path, bash: str) -> None:
    script = SKILLS_DIR / "nextjs-k8s-deploy" / "scripts" / "generate.sh"
    result = run_bash(bash, [to_posix(script), "demo-web", "generated-frontend", "3100"], cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    assert "OK: Next.js frontend generated" in result.stdout

    out = tmp_path / "generated-frontend"
    files = snapshot_text_files(out)
    assert_no_placeholders(files)
    for relative in (
        "package.json",
        "next.config.js",
        "eslint.config.mjs",
        "tsconfig.json",
        "src/app/page.tsx",
        "src/app/layout.tsx",
        "src/app/globals.css",
        "Dockerfile",
        "k8s/deployment.yaml",
        "README.md",
    ):
        assert relative in files, relative

    package = json.loads(files["package.json"])
    assert package["name"] == "demo-web"
    assert package["scripts"]["lint"] == "eslint ."
    assert package["scripts"]["typecheck"] == "tsc --noEmit"
    assert package["dependencies"]["next"] == "16.5.3"
    assert package["dependencies"]["@monaco-editor/react"] == "4.7.0"
    assert package["devDependencies"]["eslint"] == "10.17.0"
    assert package["devDependencies"]["eslint-config-next"] == "16.5.3"

    dockerfile = files["Dockerfile"]
    assert "2>/dev/null" not in dockerfile
    assert "|| true" not in dockerfile
    assert "EXPOSE 3100" in dockerfile
    assert "PORT=3100" in dockerfile

    docs = list(yaml.safe_load_all(files["k8s/deployment.yaml"]))
    assert len(docs) == 3
    namespace, service, deployment = docs
    assert namespace["metadata"]["name"] == "frontend"
    assert service["metadata"]["namespace"] == "frontend"
    assert service["spec"]["ports"][0]["targetPort"] == 3100
    pod_spec = deployment["spec"]["template"]["spec"]
    container = pod_spec["containers"][0]
    assert container["ports"][0]["containerPort"] == 3100
    assert container["readinessProbe"]["httpGet"]["port"] == 3100
    env_names = {item["name"]: item.get("value") for item in container["env"]}
    assert env_names["PORT"] == "3100"


@pytest.mark.parametrize(
    ("name", "port", "message"),
    [
        ("Bad_App", "3000", "app-name must be a lowercase DNS label"),
        ("good-app", "0", "port must be an integer between 1 and 65535"),
    ],
)
def test_nextjs_generator_rejects_invalid_arguments(
    tmp_path: Path, bash: str, name: str, port: str, message: str
) -> None:
    script = SKILLS_DIR / "nextjs-k8s-deploy" / "scripts" / "generate.sh"
    result = run_bash(bash, [to_posix(script), name, "generated-frontend", port], cwd=tmp_path)
    assert result.returncode != 0
    assert message in result.stderr


def test_docusaurus_generator_creates_valid_scaffold(tmp_path: Path, bash: str) -> None:
    script = SKILLS_DIR / "docusaurus-deploy" / "scripts" / "generate.sh"
    result = run_bash(bash, [to_posix(script), "demo-docs", "generated-docs"], cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    assert "OK: Docusaurus site generated" in result.stdout

    out = tmp_path / "generated-docs"
    files = snapshot_text_files(out)
    assert_no_placeholders(files)
    for relative in (
        "package.json",
        "docusaurus.config.js",
        "sidebars.js",
        "src/css/custom.css",
        "src/pages/index.js",
        "docs/intro.md",
        "docs/api.md",
        "Dockerfile",
        "nginx.conf",
        "k8s/deployment.yaml",
        "README.md",
    ):
        assert relative in files, relative

    package = json.loads(files["package.json"])
    assert package["name"] == "demo-docs"
    assert package["dependencies"]["@docusaurus/core"] == "3.10.2"
    assert package["dependencies"]["@docusaurus/preset-classic"] == "3.10.2"
    assert package["dependencies"]["prism-react-renderer"] == "2.4.1"
    assert "title: 'demo-docs'" in files["docusaurus.config.js"]
    assert "markdown:" in files["docusaurus.config.js"]
    assert "onBrokenMarkdownLinks" in files["docusaurus.config.js"]
    assert "# demo-docs" in files["README.md"]

    dockerfile = files["Dockerfile"]
    assert "2>/dev/null" not in dockerfile
    assert "|| true" not in dockerfile
    assert "COPY package.json ./" in dockerfile
    assert "COPY --from=builder /app/build /usr/share/nginx/html" in dockerfile
    assert "COPY --from=builder /app/nginx.conf /etc/nginx/conf.d/default.conf" in dockerfile

    docs = list(yaml.safe_load_all(files["k8s/deployment.yaml"]))
    assert len(docs) == 3
    namespace, service, deployment = docs
    assert namespace["metadata"]["name"] == "docs"
    assert service["metadata"]["namespace"] == "docs"
    assert service["spec"]["type"] == "ClusterIP"
    assert deployment["spec"]["template"]["spec"]["containers"][0]["readinessProbe"]["httpGet"]["port"] == 80


def test_docusaurus_generator_rejects_invalid_name(tmp_path: Path, bash: str) -> None:
    script = SKILLS_DIR / "docusaurus-deploy" / "scripts" / "generate.sh"
    result = run_bash(bash, [to_posix(script), "Bad_Docs", "generated-docs"], cwd=tmp_path)
    assert result.returncode != 0
    assert "site-name must be a lowercase DNS label" in result.stderr


# ---------------------------------------------------------------------------
# Verifiers
# ---------------------------------------------------------------------------


def make_completed(stdout: str = "", returncode: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args=["kubectl"], returncode=returncode, stdout=stdout, stderr="")


def ready_pods(count: int) -> str:
    items = [
        {"status": {"phase": "Running", "containerStatuses": [{"ready": True}]}}
        for _ in range(count)
    ]
    return json.dumps({"items": items})


VERIFY_CASES = [
    ("kafka-k8s-setup", "kafka", "OK: Kafka deployed successfully", "FAIL: Deployment failed"),
    ("postgres-k8s-setup", "postgres", "OK: PostgreSQL deployed successfully", "FAIL: Deployment failed"),
    ("nextjs-k8s-deploy", "frontend", "OK: Next.js frontend deployed", "FAIL: Frontend deployment failed"),
    ("docusaurus-deploy", "docs", "OK: Docusaurus docs deployed", "FAIL: Docs deployment failed"),
]


def load_verifier(skill: str):
    path = SKILLS_DIR / skill / "scripts" / "verify.py"
    return load_module_from_path(path, f"{skill.replace('-', '_')}_verify_{uuid.uuid4().hex}")


@pytest.mark.parametrize(("skill", "namespace", "success_message", "_failure_prefix"), VERIFY_CASES)
def test_verifier_success_uses_kubectl_json(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    skill: str,
    namespace: str,
    success_message: str,
    _failure_prefix: str,
) -> None:
    verifier = load_verifier(skill)
    calls: list[list[str]] = []

    def fake_run(command, **kwargs):
        calls.append(list(command))
        return make_completed(ready_pods(2))

    monkeypatch.setattr(verifier.subprocess, "run", fake_run)
    monkeypatch.delenv("LEARNFLOW_VERIFY_NAMESPACE", raising=False)

    assert verifier.main() == 0
    assert calls == [["kubectl", "get", "pods", "-n", namespace, "-o", "json"]]
    assert success_message in capsys.readouterr().out


@pytest.mark.parametrize(("skill", "_namespace", "_success_message", "failure_prefix"), VERIFY_CASES)
def test_verifier_fails_for_unready_pods(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    skill: str,
    _namespace: str,
    _success_message: str,
    failure_prefix: str,
) -> None:
    verifier = load_verifier(skill)
    payload = {
        "items": [
            {"status": {"phase": "Running", "containerStatuses": [{"ready": True}]}},
            {"status": {"phase": "Running", "containerStatuses": [{"ready": False}]}},
            {"status": {"phase": "Pending"}},
        ]
    }

    monkeypatch.setattr(verifier.subprocess, "run", lambda *a, **k: make_completed(json.dumps(payload)))
    assert verifier.main() == 1
    output = capsys.readouterr().out
    assert f"{failure_prefix}: 1/3 pods running" in output


def test_verifier_counts_multiple_containers(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    verifier = load_verifier("kafka-k8s-setup")
    payload = {
        "items": [
            {
                "status": {
                    "phase": "Running",
                    "containerStatuses": [{"ready": True}, {"ready": False}],
                }
            }
        ]
    }
    monkeypatch.setattr(verifier.subprocess, "run", lambda *a, **k: make_completed(json.dumps(payload)))
    assert verifier.main() == 1
    assert "0/1 pods running" in capsys.readouterr().out


def test_verifier_rejects_empty_pod_list(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    verifier = load_verifier("postgres-k8s-setup")
    monkeypatch.setattr(verifier.subprocess, "run", lambda *a, **k: make_completed(json.dumps({"items": []})))
    assert verifier.main() == 1
    assert "0/0 pods running" in capsys.readouterr().out


def test_verifier_honors_namespace_override(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    verifier = load_verifier("docusaurus-deploy")
    calls: list[list[str]] = []

    def fake_run(command, **kwargs):
        calls.append(list(command))
        return make_completed(ready_pods(1))

    monkeypatch.setattr(verifier.subprocess, "run", fake_run)
    monkeypatch.setenv("LEARNFLOW_VERIFY_NAMESPACE", "custom-ns")
    assert verifier.main() == 0
    assert calls[0] == ["kubectl", "get", "pods", "-n", "custom-ns", "-o", "json"]
    capsys.readouterr()


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (FileNotFoundError("kubectl"), "FAIL: Verification error: kubectl not found"),
        (
            subprocess.CalledProcessError(2, ["kubectl"]),
            "FAIL: Verification error: kubectl exited with code 2",
        ),
        (ValueError("bad json"), "FAIL: Verification error: invalid kubectl JSON output"),
    ],
)
def test_verifier_handles_kubectl_errors(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    error: Exception,
    expected: str,
) -> None:
    verifier = load_verifier("nextjs-k8s-deploy")

    def fake_run(*args, **kwargs):
        if isinstance(error, ValueError):
            return make_completed("not json")
        raise error

    monkeypatch.setattr(verifier.subprocess, "run", fake_run)
    assert verifier.main() == 1
    assert expected in capsys.readouterr().out


# ---------------------------------------------------------------------------
# Deploy scripts
# ---------------------------------------------------------------------------


def test_kafka_deploy_runs_kraft_chart(tmp_path: Path, bash: str) -> None:
    script = SKILLS_DIR / "kafka-k8s-setup" / "scripts" / "deploy.sh"
    result = run_deploy_with_stubs(bash, script, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "OK: Kafka deployed successfully" in result.stdout

    calls = (tmp_path / "calls.log").read_text(encoding="utf-8")
    assert calls.startswith("helm upgrade --install kafka bitnami/kafka")
    assert "--namespace kafka" in calls
    assert "--create-namespace" in calls
    assert "--version 30.0.0" in calls
    assert "--set kraft.enabled=true" in calls
    assert "--set controller.replicaCount=1" in calls
    assert "--set broker.replicaCount=0" in calls
    assert "--set listeners.client.protocol=PLAINTEXT" in calls
    assert "--wait" in calls
    assert "--timeout 10m" in calls


def test_kafka_deploy_honors_overrides(tmp_path: Path, bash: str) -> None:
    script = SKILLS_DIR / "kafka-k8s-setup" / "scripts" / "deploy.sh"
    result = run_deploy_with_stubs(
        bash,
        script,
        tmp_path,
        env={"KAFKA_REPLICAS": "3", "KAFKA_CHART_VERSION": "30.0.0"},
    )
    assert result.returncode == 0, result.stderr
    calls = (tmp_path / "calls.log").read_text(encoding="utf-8")
    assert "--version 30.0.0" in calls
    assert "--set controller.replicaCount=3" in calls


def test_kafka_deploy_rejects_invalid_replicas(tmp_path: Path, bash: str) -> None:
    script = SKILLS_DIR / "kafka-k8s-setup" / "scripts" / "deploy.sh"
    result = run_deploy_with_stubs(bash, script, tmp_path, env={"KAFKA_REPLICAS": "zero"})
    assert result.returncode != 0
    assert "KAFKA_REPLICAS must be a positive integer" in result.stderr
    assert not (tmp_path / "calls.log").exists()


def test_kafka_deploy_reports_helm_failure(tmp_path: Path, bash: str) -> None:
    script = SKILLS_DIR / "kafka-k8s-setup" / "scripts" / "deploy.sh"
    result = run_deploy_with_stubs(bash, script, tmp_path, helm_fails=True)
    assert result.returncode != 0
    assert "FAIL: Deploy failed" in result.stderr


def test_postgres_deploy_requires_password(tmp_path: Path, bash: str) -> None:
    script = SKILLS_DIR / "postgres-k8s-setup" / "scripts" / "deploy.sh"
    result = run_deploy_with_stubs(bash, script, tmp_path)
    assert result.returncode != 0
    assert "POSTGRES_PASSWORD is required" in result.stderr
    assert not (tmp_path / "calls.log").exists()


def test_postgres_deploy_passes_password_without_printing_it(tmp_path: Path, bash: str) -> None:
    script = SKILLS_DIR / "postgres-k8s-setup" / "scripts" / "deploy.sh"
    dummy_password = "unit-test-placeholder-value"
    result = run_deploy_with_stubs(
        bash,
        script,
        tmp_path,
        env={"POSTGRES_PASSWORD": dummy_password},
    )
    assert result.returncode == 0, result.stderr
    assert "OK: PostgreSQL deployed successfully" in result.stdout
    assert dummy_password not in result.stdout
    assert dummy_password not in result.stderr

    calls = (tmp_path / "calls.log").read_text(encoding="utf-8")
    assert calls.startswith("helm upgrade --install postgres bitnami/postgresql")
    assert "--namespace postgres" in calls
    assert "--create-namespace" in calls
    assert "--version 18.12.34" in calls
    assert "--set-string auth.username=learnflow" in calls
    assert "--set-string auth.database=learnflow" in calls
    assert f"--set-string auth.password={dummy_password}" in calls
    assert f"--set-string auth.postgresPassword={dummy_password}" in calls
    assert "--wait" in calls
    assert "--timeout 10m" in calls


def test_postgres_deploy_honors_overrides(tmp_path: Path, bash: str) -> None:
    script = SKILLS_DIR / "postgres-k8s-setup" / "scripts" / "deploy.sh"
    result = run_deploy_with_stubs(
        bash,
        script,
        tmp_path,
        env={
            "POSTGRES_PASSWORD": "unit-test-placeholder-value",
            "POSTGRES_USER": "customuser",
            "POSTGRES_DB": "customdb",
            "POSTGRES_CHART_VERSION": "18.12.34",
        },
    )
    assert result.returncode == 0, result.stderr
    calls = (tmp_path / "calls.log").read_text(encoding="utf-8")
    assert "--set-string auth.username=customuser" in calls
    assert "--set-string auth.database=customdb" in calls


@pytest.mark.parametrize("script_name", ("deploy.sh",))
def test_deploy_help_does_not_require_environment(tmp_path: Path, bash: str, script_name: str) -> None:
    for skill in ("kafka-k8s-setup", "postgres-k8s-setup"):
        script = SKILLS_DIR / skill / "scripts" / script_name
        result = run_deploy_with_stubs(bash, script, tmp_path, args=["--help"])
        assert result.returncode == 0, result.stderr
        assert "Usage:" in result.stdout
    assert not (tmp_path / "calls.log").exists()
