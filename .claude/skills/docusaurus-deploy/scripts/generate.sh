#!/bin/bash
set -euo pipefail

# Function to print error messages
error_exit() {
    echo "✗ Generation failed: $1" >&2
    exit 1
}

# Get target directory from argument or use default
TARGET_DIR="${1:-./docusaurus-site}"

# Create project structure
echo "Creating Docusaurus site structure in $TARGET_DIR..."
mkdir -p "$TARGET_DIR"/{docs,src/pages,static,k8s}

# Create package.json
cat > "$TARGET_DIR/package.json" << 'EOF'
{
  "name": "docusaurus-site",
  "version": "1.0.0",
  "private": true,
  "scripts": {
    "docusaurus": "docusaurus",
    "start": "docusaurus start",
    "build": "docusaurus build",
    "serve": "docusaurus serve"
  },
  "dependencies": {
    "@docusaurus/core": "3.5.0",
    "@docusaurus/preset-classic": "3.5.0",
    "react": "18.3.0",
    "react-dom": "18.3.0"
  }
}
EOF

# Create docusaurus.config.js
cat > "$TARGET_DIR/docusaurus.config.js" << 'EOF'
module.exports = {
  title: 'Documentation Site',
  tagline: 'Built with Docusaurus',
  url: 'https://your-domain.com',
  baseUrl: '/',
  onBrokenLinks: 'warn',
  onBrokenMarkdownLinks: 'warn',
  favicon: 'img/favicon.ico',
  organizationName: 'your-org',
  projectName: 'docusaurus-site',
  presets: [
    [
      '@docusaurus/preset-classic',
      {
        docs: {
          sidebarPath: require.resolve('./sidebars.js'),
        },
        theme: {
          customCss: require.resolve('./src/css/custom.css'),
        },
      },
    ],
  ],
  themeConfig: {
    navbar: {
      title: 'Docs',
      items: [
        {
          type: 'doc',
          docId: 'intro',
          position: 'left',
          label: 'Documentation',
        },
      ],
    },
  },
};
EOF

# Create sidebars.js
cat > "$TARGET_DIR/sidebars.js" << 'EOF'
module.exports = {
  tutorialSidebar: [
    'intro',
    'getting-started',
  ],
};
EOF

# Create sample docs
cat > "$TARGET_DIR/docs/intro.md" << 'EOF'
---
sidebar_position: 1
---

# Introduction

Welcome to the documentation site.

## Getting Started

Get started by exploring the documentation sections.
EOF

cat > "$TARGET_DIR/docs/getting-started.md" << 'EOF'
---
sidebar_position: 2
---

# Getting Started

This guide will help you get started with the project.

## Installation

```bash
npm install
```

## Usage

```bash
npm start
```
EOF

# Create index page
mkdir -p "$TARGET_DIR/src/pages"
cat > "$TARGET_DIR/src/pages/index.js" << 'EOF'
import React from 'react';
import Layout from '@theme/Layout';

export default function Home() {
  return (
    <Layout title="Home" description="Documentation Site">
      <main style={{ padding: '2rem', textAlign: 'center' }}>
        <h1>Welcome to Documentation Site</h1>
        <p>Built with Docusaurus</p>
        <a href="/docs/intro" style={{
          padding: '10px 20px',
          background: '#007bff',
          color: 'white',
          textDecoration: 'none',
          borderRadius: '5px'
        }}>
          Get Started
        </a>
      </main>
    </Layout>
  );
}
EOF

# Create custom CSS
mkdir -p "$TARGET_DIR/src/css"
cat > "$TARGET_DIR/src/css/custom.css" << 'EOF'
:root {
  --ifm-color-primary: #007bff;
}
EOF

# Create Dockerfile
cat > "$TARGET_DIR/Dockerfile" << 'EOF'
FROM node:20-alpine AS builder

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginx:alpine

COPY --from=builder /app/build /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
EOF

# Create Kubernetes deployment
cat > "$TARGET_DIR/k8s/deployment.yaml" << 'EOF'
apiVersion: v1
kind: Namespace
metadata:
  name: docs
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: docusaurus-site
  namespace: docs
  labels:
    app: docusaurus-site
spec:
  replicas: 1
  selector:
    matchLabels:
      app: docusaurus-site
  template:
    metadata:
      labels:
        app: docusaurus-site
    spec:
      containers:
      - name: docusaurus
        image: docusaurus-site:latest
        ports:
        - containerPort: 80
---
apiVersion: v1
kind: Service
metadata:
  name: docusaurus-site
  namespace: docs
spec:
  selector:
    app: docusaurus-site
  ports:
  - port: 80
    targetPort: 80
  type: ClusterIP
EOF

# Create README
cat > "$TARGET_DIR/README.md" << 'EOF'
# Docusaurus Documentation Site

A Docusaurus-based documentation site for Kubernetes deployment.

## Local Development

```bash
npm install
npm start
```

## Docker Build

```bash
docker build -t docusaurus-site:latest .
```

## Kubernetes Deployment

```bash
kubectl apply -f k8s/deployment.yaml
```
EOF

echo "✓ Docusaurus site generated"
exit 0
