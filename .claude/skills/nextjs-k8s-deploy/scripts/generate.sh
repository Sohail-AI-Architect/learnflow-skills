#!/bin/bash
set -euo pipefail

# Function to print error messages
error_exit() {
    echo "✗ Generation failed: $1" >&2
    exit 1
}

# Get target directory from argument or use default
TARGET_DIR="${1:-./nextjs-frontend}"

# Create project structure
echo "Creating Next.js frontend structure in $TARGET_DIR..."
mkdir -p "$TARGET_DIR"/{app,public,k8s}

# Create package.json
cat > "$TARGET_DIR/package.json" << 'EOF'
{
  "name": "nextjs-frontend",
  "version": "1.0.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start"
  },
  "dependencies": {
    "next": "14.2.0",
    "react": "18.3.0",
    "react-dom": "18.3.0",
    "@monaco-editor/react": "4.6.0"
  }
}
EOF

# Create main page with Monaco Editor
cat > "$TARGET_DIR/app/page.tsx" << 'EOF'
'use client';

import dynamic from 'next/dynamic';

const MonacoEditor = dynamic(() => import('@monaco-editor/react'), {
  ssr: false,
});

export default function Home() {
  return (
    <main style={{ height: '100vh', padding: '20px' }}>
      <h1>Next.js Frontend with Monaco Editor</h1>
      <div style={{ height: '80vh', border: '1px solid #ccc' }}>
        <MonacoEditor
          height="100%"
          defaultLanguage="javascript"
          defaultValue="// Start coding here..."
          theme="vs-dark"
        />
      </div>
    </main>
  );
}
EOF

# Create layout
cat > "$TARGET_DIR/app/layout.tsx" << 'EOF'
export const metadata = {
  title: 'Next.js Frontend',
  description: 'Next.js app with Monaco Editor',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
EOF

# Create next.config.js
cat > "$TARGET_DIR/next.config.js" << 'EOF'
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
};

module.exports = nextConfig;
EOF

# Create Dockerfile
cat > "$TARGET_DIR/Dockerfile" << 'EOF'
FROM node:20-alpine AS builder

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM node:20-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production

COPY --from=builder /app/public ./public
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static

EXPOSE 3000

CMD ["node", "server.js"]
EOF

# Create Kubernetes deployment
cat > "$TARGET_DIR/k8s/deployment.yaml" << 'EOF'
apiVersion: v1
kind: Namespace
metadata:
  name: frontend
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nextjs-frontend
  namespace: frontend
  labels:
    app: nextjs-frontend
spec:
  replicas: 1
  selector:
    matchLabels:
      app: nextjs-frontend
  template:
    metadata:
      labels:
        app: nextjs-frontend
    spec:
      containers:
      - name: nextjs
        image: nextjs-frontend:latest
        ports:
        - containerPort: 3000
        env:
        - name: NODE_ENV
          value: "production"
---
apiVersion: v1
kind: Service
metadata:
  name: nextjs-frontend
  namespace: frontend
spec:
  selector:
    app: nextjs-frontend
  ports:
  - port: 80
    targetPort: 3000
  type: ClusterIP
EOF

# Create README
cat > "$TARGET_DIR/README.md" << 'EOF'
# Next.js Frontend with Monaco Editor

A Next.js application with Monaco Editor integration for Kubernetes deployment.

## Local Development

```bash
npm install
npm run dev
```

## Docker Build

```bash
docker build -t nextjs-frontend:latest .
```

## Kubernetes Deployment

```bash
kubectl apply -f k8s/deployment.yaml
```
EOF

echo "✓ Next.js frontend generated"
exit 0
