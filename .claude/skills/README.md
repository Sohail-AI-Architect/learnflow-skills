# Skills Library for Hackathon III: Reusable Intelligence

A collection of reusable Claude Code skills following the **MCP Code Execution Pattern** for token efficiency.

## Philosophy: MCP Code Execution Pattern

- **Minimal SKILL.md** (~100-250 words): High-level instructions only
- **Heavy lifting in scripts**: Bash/Python scripts handle all complex operations
- **Concise outputs**: Scripts return only "✓ Success" or "✗ Failure: reason"
- **Token efficiency**: Saves context by delegating execution to external scripts

## Available Skills

### Infrastructure & Databases

#### kafka-k8s-setup
Deploy Apache Kafka on Kubernetes via Helm with Bitnami chart.
- **Scripts**: `deploy.sh`, `verify.py`
- **Output**: `✓ Kafka deployed` / `✗ Deployment failed: X/Y pods running`

#### postgres-k8s-setup
Deploy PostgreSQL on Kubernetes via Helm with Bitnami chart.
- **Scripts**: `deploy.sh`, `verify.py`
- **Output**: `✓ PostgreSQL deployed successfully` / `✗ Deployment failed: X/Y pods running`

### Application Services

#### fastapi-dapr-agent
Generate a FastAPI microservice with Dapr sidecar integration for distributed applications.
- **Scripts**: `generate.sh`, `verify.py`
- **Output**: `✓ FastAPI Dapr agent generated successfully` / `✗ Generation failed: missing X files`
- **Features**: Pub/sub, service invocation, state management patterns

### Frontend & Documentation

#### nextjs-k8s-deploy
Deploy Next.js frontend with Monaco Editor to Kubernetes.
- **Scripts**: `generate.sh`, `verify.py`
- **Output**: `✓ Next.js frontend deployed` / `✗ Frontend deployment failed: X/Y pods running`
- **Features**: Monaco Editor integration, Docker containerization, K8s manifests

#### docusaurus-deploy
Deploy Docusaurus documentation site to Kubernetes.
- **Scripts**: `generate.sh`, `verify.py`
- **Output**: `✓ Docusaurus docs deployed` / `✗ Docs deployment failed: X/Y pods running`
- **Features**: Sample docs structure, nginx serving, K8s deployment

## Usage

Each skill is invoked via Claude Code's skill system:

```bash
# Example: Deploy Kafka
/kafka-k8s-setup

# Example: Generate FastAPI service
/fastapi-dapr-agent ./my-service
```

## Skill Structure

```
.claude/skills/<skill-name>/
├── SKILL.md              # Minimal documentation (~100-250 words)
└── scripts/
    ├── deploy.sh         # or generate.sh (main execution script)
    └── verify.py         # Verification script
```

## Token Efficiency Stats

- **Total skills**: 5
- **Total SKILL.md words**: 1,043 (~209 words/skill avg)
- **Pattern**: All scripts return minimal output to preserve context tokens

## Development

All skills follow these conventions:
1. Scripts use `set -euo pipefail` for safety
2. Error messages go to stderr with `error_exit()` function
3. Success messages are single-line with ✓ prefix
4. Failure messages include minimal diagnostic info
5. All scripts are executable (`chmod +x`)

## License

MIT License - Built for Hackathon III: Reusable Intelligence
