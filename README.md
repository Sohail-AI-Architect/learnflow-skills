# skills-library

A library of reusable skills for AI agents (Claude Code and Goose) to autonomously deploy and manage cloud-native infrastructure.

## Overview

This repository contains skills that follow the **MCP Code Execution Pattern** (Minimal Context Printing). Each skill is designed to teach agents how to perform complex infrastructure tasks without consuming excessive context tokens.

## What is the MCP Code Execution Pattern?

The MCP Code Execution Pattern is a technique where:
- Skills use local scripts (Bash, Python, etc.) to perform the heavy lifting of infrastructure deployment and management.
- These scripts return only minimal output (e.g., success/failure messages) to the agent, saving valuable context tokens.
- The agent's context is preserved for higher-level reasoning and decision-making, while the scripts handle the complex, token-intensive operations.

## Skill Structure

Each skill in `.claude/skills/` contains:
- `SKILL.md`: Instructions for the agent on when and how to use the skill, including the allowed tools.
- `REFERENCE.md`: Deep documentation about the technology or process the skill automates.
- `scripts/`: Executable scripts that perform the actual work (e.g., deployment, verification) and follow the MCP pattern by returning minimal output.

## Available Skills

- `agents-md-gen`: Generates AGENTS.md files for projects.
- `kafka-k8s-setup`: Deploys Apache Kafka on Kubernetes via Helm.
- `postgres-k8s-setup`: Deploys PostgreSQL on Kubernetes via Helm.
- `fastapi-dapr-agent`: Deploys a FastAPI agent with Dapr for service invocation and state management.
- `mcp-code-execution`: Demonstrates the MCP Code Execution Pattern itself.
- `nextjs-k8s-deploy`: Deploys a Next.js application to Kubernetes.
- `docusaurus-deploy`: Deploys a Docusaurus documentation site.

## Usage

Agents can invoke these skills to perform complex infrastructure tasks without consuming excessive context tokens.
Each skill is self-contained and provides the necessary scripts and documentation for the agent to succeed.

## Contributing

Feel free to add more skills that follow the MCP Code Execution Pattern.

## License

MIT