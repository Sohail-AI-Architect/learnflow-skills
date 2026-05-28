# AGENTS.md

This repository contains a library of reusable, cross-compatible skills for AI agents like Claude Code, Goose, and Codebuff.
Each skill is designed to teach agents how to autonomously deploy and manage cloud-native infrastructure using the MCP Code Execution Pattern.

## MCP Code Execution Pattern

Skills in this library follow the MCP (Minimal Context Printing) Code Execution Pattern:
- Skills use local scripts (Bash, Python, etc.) to perform the heavy lifting of infrastructure deployment and management.
- These scripts return only minimal output (e.g., success/failure messages) to the agent, saving valuable context tokens.
- The agent's context is preserved for higher-level reasoning and decision-making, while the scripts handle the complex, token-intensive operations.

## Skill Structure

Each skill in `.claude/skills/` contains:
- `SKILL.md`: Instructions for the agent on when and how to use the skill, including the allowed tools.
- `scripts/`: Executable scripts that perform the actual work (e.g., deployment, generation, verification) and follow the MCP pattern by returning minimal output.

## Available Skills

| Skill | Type | Description |
|-------|------|-------------|
| `kafka-k8s-setup` | Deploy | Deploy Apache Kafka on Kubernetes via Helm |
| `postgres-k8s-setup` | Deploy | Deploy PostgreSQL on Kubernetes via Helm |
| `fastapi-dapr-agent` | Generate | Generate FastAPI microservice with Dapr sidecar integration |
| `nextjs-k8s-deploy` | Generate | Deploy Next.js frontend with Monaco Editor to Kubernetes |
| `docusaurus-deploy` | Generate | Deploy Docusaurus documentation site to Kubernetes |

## Usage

Agents can invoke these skills to perform complex infrastructure tasks without consuming excessive context tokens.
Each skill is self-contained and provides the necessary scripts and documentation for the agent to succeed.

### Quick Start

```bash
# Deploy Kafka
bash .claude/skills/kafka-k8s-setup/scripts/deploy.sh
python .claude/skills/kafka-k8s-setup/scripts/verify.py

# Deploy PostgreSQL
bash .claude/skills/postgres-k8s-setup/scripts/deploy.sh
python .claude/skills/postgres-k8s-setup/scripts/verify.py

# Generate FastAPI + Dapr agent
bash .claude/skills/fastapi-dapr-agent/scripts/generate.sh my-agent ./output
python .claude/skills/fastapi-dapr-agent/scripts/verify.py ./output

# Generate Next.js frontend
bash .claude/skills/nextjs-k8s-deploy/scripts/generate.sh my-frontend ./output
python .claude/skills/nextjs-k8s-deploy/scripts/verify.py

# Generate Docusaurus docs
bash .claude/skills/docusaurus-deploy/scripts/generate.sh my-docs ./output
python .claude/skills/docusaurus-deploy/scripts/verify.py
```
