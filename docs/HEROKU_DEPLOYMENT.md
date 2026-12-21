# Heroku Deployment Guide

## Prerequisites

1. **Heroku Account**
   - Sign up at https://www.heroku.com
   - Free tier available (with limitations)

2. **Heroku CLI**
   - Download: https://devcenter.heroku.com/articles/heroku-cli
   
   ```bash
   # Windows (via Scoop)
   scoop install heroku
   
   # Windows (via npm)
   npm install -g heroku
   
   # macOS
   brew tap heroku/brew && brew install heroku
   
   # Linux
   curl https://cli-assets.heroku.com/install.sh | sh
   ```

3. **Git Repository**
   - Already setup ✓

---

## Setup

### 1. Login to Heroku

```bash
heroku login
# Opens browser for authentication
# Or: heroku login -i (interactive mode)
```

### 2. Create Heroku App

```bash
# Create app with specific name
heroku create senior-dq-app

# Or let Heroku auto-generate name
heroku create

# View app URL
heroku info
```

### 3. Configure Environment Variables

```bash
# Gmail alerts
heroku config:set GMAIL_PASSWORD=your-app-password

# Slack alerts
heroku config:set SLACK_WEBHOOK_URL=https://hooks.slack.com/...

# Discord alerts
heroku config:set DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...

# Verify settings
heroku config
```

### 4. Add Build Packs

For Python + Node (Streamlit needs node for some packages):

```bash
heroku buildpacks:add heroku/python
heroku buildpacks:add heroku/nodejs
```

---

## Deployment Methods

### Method 1: Git Push (Recommended)

```bash
# Add Heroku remote
heroku git:remote -a senior-dq-app

# Push to deploy
git push heroku main

# View logs
heroku logs --tail
```

### Method 2: Container Registry

```bash
# Login to Heroku Container Registry
heroku container:login

# Build and push
heroku container:push web -a senior-dq-app

# Release
heroku container:release web -a senior-dq-app

# View logs
heroku logs --tail -a senior-dq-app
```

### Method 3: GitHub Integration

1. Connect GitHub repo to Heroku
   - Heroku Dashboard → App → Deploy
   - Connect to GitHub
   - Enable auto-deploy

2. Push to GitHub
   ```bash
   git push origin main
   ```

3. Heroku auto-deploys

---

## Procfile Configuration

The `Procfile` defines dyno types:

```
web: streamlit run app.py --server.port $PORT --server.address 0.0.0.0
api: uvicorn app:app --host 0.0.0.0 --port $PORT
```

**Dyno Types:**
- `web`: Receives HTTP traffic
- `worker`: Background jobs
- `release`: One-time tasks

Scale dynos:
```bash
# Scale web dyno (1 dyno = minimum free tier)
heroku ps:scale web=1

# Scale API workers
heroku ps:scale api=1

# View running dynos
heroku ps
```

---

## Streamlit Configuration

Create `.streamlit/config.toml`:

```toml
[client]
showErrorDetails = false

[server]
headless = true
port = $PORT
enableXsrfProtection = true

[browser]
gatherUsageStats = false

[logger]
level = "warning"
```

---

## Database Setup

### SQLite (Current - File-based)
```bash
# Data persists in Heroku ephemeral filesystem (lost on dyno restart)
# NOT RECOMMENDED for production
```

### PostgreSQL (Recommended)

```bash
# Add PostgreSQL add-on
heroku addons:create heroku-postgresql:hobby-dev -a senior-dq-app

# Get database URL
heroku config:get DATABASE_URL

# Update connection string in code
DATABASE_URL=postgres://user:pass@host:port/dbname
```

Update Python code:
```python
import os
from sqlalchemy import create_engine

database_url = os.getenv('DATABASE_URL', 'sqlite:///./dq_history.db')

# If PostgreSQL, convert psycopg2
if database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql://')

engine = create_engine(database_url)
```

---

## Monitoring & Logs

### View Logs
```bash
# Real-time logs
heroku logs --tail

# Last 100 lines
heroku logs -n 100

# Filter by dyno type
heroku logs --dyno=web
heroku logs --dyno=api

# Search logs
heroku logs | grep "error"
```

### Metrics
```bash
# View dyno metrics
heroku ps

# View Dyno Hours used
heroku account:megafaq

# View addon status
heroku addons
```

### Alerts

Setup alerts in Heroku Dashboard:
1. Settings → Monitoring
2. Add alert conditions
3. Set notification channels

---

## Troubleshooting

### App Won't Start

```bash
# Check logs
heroku logs --tail

# Common issues:
# 1. Missing dependencies: Check requirements.txt
# 2. Port not configured: Ensure $PORT is used
# 3. Environment variables: Run heroku config
```

### Out of Memory

```bash
# Upgrade dyno type
heroku ps:type Eco -a senior-dq-app

# Or disable heavy features
# - Disable anomaly detection caching
# - Use streaming instead of loading full data
```

### Database Connection Issues

```bash
# Check database URL
heroku config:get DATABASE_URL

# Test connection
heroku run python -c "import psycopg2; psycopg2.connect(os.getenv('DATABASE_URL'))"

# View database logs
heroku logs --dyno=postgres
```

### Slow Deployment

```bash
# Check build logs
heroku logs --source=app --tail

# Skip cache rebuild
git commit --allow-empty -m "Rebuild" && git push heroku main

# Or rebuild with no cache
heroku builds:cancel && heroku builds:create
```

---

## Performance Tips

1. **Optimize Streamlit**
   ```python
   @st.cache_data
   def load_data():
       return pd.read_csv('data.csv')
   ```

2. **Use Gunicorn for FastAPI**
   ```
   # Procfile
   api: gunicorn app:app --workers 4 --worker-class uvicorn.workers.UvicornWorker
   ```

3. **Enable Dyno Restart**
   ```bash
   heroku dynos:restart
   ```

4. **Use Content Delivery Network (CDN)**
   - Cloudflare (free tier available)
   - CloudFront

---

## Scaling Strategy

### Development
```
Free Plan:
- 1 web dyno (550 hours/month included)
- 1 worker dyno
- PostgreSQL hobby-dev (5MB limit)
```

### Production
```
Eco/Hobby Plan:
- 2-3 web dynos ($7/month each)
- PostgreSQL standard-0 ($50/month)
- Papertrail logs add-on ($9/month)
- Uptimerobot monitoring (free)
```

Scaling commands:
```bash
# Vertical scaling (upgrade dyno type)
heroku ps:type Hobby -a senior-dq-app

# Horizontal scaling (add more dynos)
heroku ps:scale web=3
```

---

## Custom Domain

```bash
# Add domain
heroku domains:add www.yourdomain.com

# Configure DNS (varies by registrar)
# CNAME: www.yourdomain.com -> your-app.herokuapp.com
# Or A record -> Heroku's IP

# Update app to use custom domain
heroku apps:rename --app senior-dq-app
```

---

## Continuous Deployment

### GitHub Actions Auto-Deploy

Create `.github/workflows/heroku-deploy.yml`:

```yaml
name: Deploy to Heroku

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
      with:
        fetch-depth: 0
    
    - name: Deploy to Heroku
      uses: akhileshns/heroku-deploy@v3.12.12
      with:
        heroku_api_key: ${{ secrets.HEROKU_API_KEY }}
        heroku_app_name: "senior-dq-app"
        heroku_email: "your-email@example.com"
        healthcheck: "https://senior-dq-app.herokuapp.com/health"
        delay: 5
        rollbackonhealthcheckfailed: true
```

### Setup

1. Get Heroku API key
   ```bash
   heroku auth:token
   ```

2. Add to GitHub Secrets
   ```
   Settings → Secrets → New secret
   Name: HEROKU_API_KEY
   Value: (paste token)
   ```

3. Push to GitHub
   ```bash
   git push origin main
   # Automatically deploys to Heroku!
   ```

---

## Cleanup

### Remove from Heroku

```bash
# Delete app
heroku apps:destroy --app senior-dq-app

# Remove add-ons
heroku addons:destroy heroku-postgresql -a senior-dq-app

# Log out
heroku logout
```

### Useful Commands

```bash
# List all apps
heroku apps

# Rename app
heroku apps:rename newname

# Transfer to another account
heroku transfer:convey newowner@domain.com

# View app info
heroku info

# Open app in browser
heroku open
```

---

## Free Tier Limitations

⚠️ **Important:** Heroku discontinued free tier (Nov 2022)

Pricing:
- **Eco**: $5/month (1-2 apps)
- **Hobby**: $7/month per dyno
- **Standard**: $25-50/month per dyno

Alternatives (Free):
- Railway: https://railway.app
- Render: https://render.com
- PythonAnywhere: https://www.pythonanywhere.com
- Replit: https://replit.com

---

## Resources

- [Heroku Python Support](https://devcenter.heroku.com/articles/python-support)
- [Procfile Documentation](https://devcenter.heroku.com/articles/procfile)
- [Environment Variables](https://devcenter.heroku.com/articles/config-vars)
- [PostgreSQL on Heroku](https://devcenter.heroku.com/articles/heroku-postgresql)
- [Buildpacks](https://devcenter.heroku.com/articles/buildpacks)
