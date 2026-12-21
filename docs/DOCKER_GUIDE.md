# Docker Development Guide

## Quick Start

### Prerequisites
- Docker Desktop installed (Windows, Mac) or Docker Engine (Linux)
- Docker Compose

### Build and Run

```bash
# Build images
docker-compose build

# Start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f streamlit
docker-compose logs -f api
```

### Access Services

| Service | URL | Purpose |
|---------|-----|---------|
| Streamlit Dashboard | http://localhost:8501 | Web UI |
| FastAPI REST API | http://localhost:8000 | API endpoints |
| API Docs | http://localhost:8000/docs | Swagger UI |
| SQLite Browser | http://localhost:8080 | Database viewer |

---

## Services in docker-compose.yml

### 1. Streamlit Service
```yaml
streamlit:
  - Runs Streamlit dashboard
  - Port: 8501
  - Volumes: config, data, database
  - Command: streamlit run app.py
```

### 2. FastAPI Service
```yaml
api:
  - Runs REST API server
  - Port: 8000
  - Volumes: config, data, database
  - Command: uvicorn api:app
```

### 3. SQLite Browser (Optional)
```yaml
sqlite-web:
  - Web interface for SQLite database
  - Port: 8080
  - Useful for debugging database
```

---

## Dockerfile Strategy

### Multi-Stage Build
```
Stage 1 (builder):
  - Install dependencies
  - Build wheels
  - Optimize for size

Stage 2 (final):
  - Copy only necessary packages
  - Smaller final image
  - Better security
```

### Image Size
- Base: ~115MB (python:3.11-slim)
- After dependencies: ~600MB
- Slim images are production-ready

---

## Development Workflow

### Local Development (Without Docker)
```bash
# Install dependencies
pip install -r requirements.txt

# Run Streamlit
streamlit run app.py

# Run API (separate terminal)
uvicorn api:app --reload
```

### Docker Development
```bash
# Build images
docker-compose build

# Run with hot reload
docker-compose up

# Changes auto-reload
# Edit code -> app reloads automatically
```

### Production Deployment
```bash
# Build with specific tag
docker build -t dq-app:1.0.0 .

# Run with environment variables
docker run -d \
  -p 8000:8000 \
  -p 8501:8501 \
  -e GMAIL_PASSWORD=${GMAIL_PASSWORD} \
  -e SLACK_WEBHOOK_URL=${SLACK_WEBHOOK_URL} \
  -v /data:/app/data \
  dq-app:1.0.0
```

---

## Environment Variables

Create `.env` file for local development:

```bash
# Gmail alerts
GMAIL_PASSWORD=your-app-password

# Slack alerts
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/URL

# Discord alerts
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR/URL

# API settings
API_HOST=0.0.0.0
API_PORT=8000
API_DEBUG=false

# Streamlit settings
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_ADDRESS=0.0.0.0
```

Pass to docker-compose:
```bash
docker-compose up --env-file .env
```

---

## Common Commands

### Build
```bash
# Build all services
docker-compose build

# Build specific service
docker-compose build streamlit

# Build without cache
docker-compose build --no-cache
```

### Run
```bash
# Start in background
docker-compose up -d

# Start with logs
docker-compose up

# Start specific service
docker-compose up streamlit
```

### Logs
```bash
# View all logs
docker-compose logs

# Follow logs
docker-compose logs -f

# Last 100 lines of specific service
docker-compose logs --tail=100 api

# Search logs
docker-compose logs | grep "error"
```

### Manage
```bash
# Stop all services
docker-compose stop

# Stop specific service
docker-compose stop streamlit

# Remove all containers
docker-compose down

# Remove containers and volumes
docker-compose down -v

# Restart services
docker-compose restart

# View running processes
docker-compose top
```

### Debugging
```bash
# Access container shell
docker-compose exec streamlit /bin/bash
docker-compose exec api /bin/bash

# Run one-off command
docker-compose exec api python -c "import dq; print('OK')"

# View container stats
docker stats

# Check health
docker-compose ps
```

---

## Troubleshooting

### Port Already in Use
```bash
# Find process using port 8501
lsof -i :8501

# Kill process
kill -9 <PID>

# Or use different port
docker-compose up -p 8502:8501
```

### Container Exits Immediately
```bash
# Check logs
docker-compose logs streamlit

# Run with interactive terminal
docker-compose run --rm streamlit /bin/bash
```

### Database Issues
```bash
# Access database
docker-compose exec sqlite-web /bin/bash

# Check database integrity
sqlite3 dq_history.db ".tables"
```

### Volume Permissions
```bash
# Fix permissions (Linux)
sudo chown -R $USER:$USER ./data
sudo chmod -R 755 ./data
```

---

## Production Checklist

- [ ] Remove `--reload` from api command
- [ ] Set `STREAMLIT_LOGGER_LEVEL=warning`
- [ ] Enable SSL/TLS on port 443
- [ ] Use environment file with secrets
- [ ] Setup container logging (docker logs driver)
- [ ] Configure resource limits (memory, CPU)
- [ ] Setup health checks
- [ ] Use specific image tags (not `latest`)
- [ ] Enable automatic restart policy
- [ ] Setup monitoring (Prometheus, etc)

---

## Docker Hub Deployment

### Push to Docker Hub
```bash
# Login
docker login

# Tag image
docker tag dq-app:1.0.0 yourusername/dq-app:1.0.0

# Push
docker push yourusername/dq-app:1.0.0

# Pull on remote
docker pull yourusername/dq-app:1.0.0
docker run -d yourusername/dq-app:1.0.0
```

---

## Kubernetes Deployment (Optional)

```yaml
# k8s-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: dq-app
spec:
  replicas: 3
  selector:
    matchLabels:
      app: dq-app
  template:
    metadata:
      labels:
        app: dq-app
    spec:
      containers:
      - name: api
        image: yourusername/dq-app:1.0.0
        ports:
        - containerPort: 8000
        env:
        - name: GMAIL_PASSWORD
          valueFrom:
            secretKeyRef:
              name: dq-secrets
              key: gmail-password
      - name: streamlit
        image: yourusername/dq-app:1.0.0
        ports:
        - containerPort: 8501
        command: ["streamlit", "run", "app.py"]
```

Deploy:
```bash
kubectl apply -f k8s-deployment.yaml
```

---

## Resources

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Guide](https://docs.docker.com/compose/)
- [Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [Python in Docker](https://docs.docker.com/language/python/)
