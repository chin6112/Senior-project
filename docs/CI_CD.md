# Phase 5: GitHub Actions CI/CD Guide

## 📊 Overview

Phase 5 adds **enterprise-grade CI/CD pipelines** using GitHub Actions:

### ✅ What's Included

1. **Automated Testing Pipeline (tests.yml)**
   - Tests on Python 3.11 & 3.12
   - Linting (flake8)
   - Type checking (pylint)
   - Code quality (radon)
   - Security scanning (bandit, safety)

2. **Code Coverage Pipeline (coverage.yml)**
   - Pytest with coverage tracking
   - Codecov integration
   - PR comments with coverage stats
   - HTML coverage reports

3. **Deployment Pipeline (deploy.yml)**
   - Docker image building
   - Container vulnerability scanning (Trivy)
   - Performance benchmarking
   - Documentation validation

4. **Scheduled Checks (schedule.yml)**
   - Daily dependency audits
   - Health checks
   - Security vulnerability scanning
   - Disk usage monitoring

---

## 🚀 Setup

### 1. GitHub Actions are Ready

GitHub Actions are automatically enabled for public repositories. No additional setup needed!

### 2. Configure Secrets (Optional)

For deployment, add these secrets in GitHub Settings → Secrets:

```bash
# Settings → Secrets and variables → Actions → New repository secret

DOCKER_USERNAME=your_docker_username
DOCKER_PASSWORD=your_docker_password
CODECOV_TOKEN=your_codecov_token
```

### 3. Enable Branch Protection

1. Go to Settings → Branches
2. Add rule for `main` branch
3. Require status checks to pass:
   - CI - Tests & Linting
   - Code Coverage Report
4. Dismiss stale PR approvals on new commits

---

## 📋 Workflow Files

### 1. tests.yml - Main CI Pipeline

**Triggers:** Push to main/develop, Pull requests

**Jobs:**
- **test** (matrix: Python 3.11, 3.12)
  - Lint with flake8
  - Type check with pylint
  - Run pytest
  - Generate coverage
  - Upload to Codecov
  - Run evaluation script
  
- **security**
  - Bandit security scan
  - Dependency vulnerability check
  
- **code-quality**
  - Code complexity (radon)
  - Import sorting (isort)

**Artifacts:**
- Coverage reports (htmlcov/)
- Security reports (bandit-report.json)
- Evaluation results (evaluation_results.csv)

### 2. coverage.yml - Coverage Pipeline

**Triggers:** Push to main/develop, Pull requests

**Jobs:**
- **coverage**
  - Run tests with coverage
  - Upload to Codecov
  - Add PR comments with stats
  - Generate HTML report

**Features:**
- Minimum green: 85% coverage
- Minimum orange: 70% coverage
- Automatic PR comments

### 3. deploy.yml - Deployment Pipeline

**Triggers:** Push to main, Tags (v*)

**Jobs:**
- **build-docker**
  - Build Docker image
  - Scan with Trivy (vulnerabilities)
  - Cache layers for speed
  
- **performance-test**
  - Benchmark validation
  - Measure throughput
  
- **documentation**
  - Verify required docs exist
  - Generate stats

### 4. schedule.yml - Scheduled Checks

**Triggers:** Daily at 2 AM UTC, Manual workflow dispatch

**Jobs:**
- **dependency-check**
  - Audit for outdated packages
  - Security vulnerability scan
  
- **health-check**
  - Verify all modules import
  - System diagnostics
  
- **disk-usage**
  - Monitor repo size
  - Alert on large files

---

## 📊 Viewing Results

### 1. Run Status

Go to **Actions** tab to see:
- All workflow runs
- Success/failure status
- Logs for each job
- Execution duration

### 2. Coverage Report

After run completes:
1. Click on "Code Coverage Report" workflow
2. Download "coverage-report" artifact
3. Extract and open `htmlcov/index.html`

### 3. Security Findings

1. Click "CI - Tests & Linting" workflow
2. Download "security-reports" artifact
3. View `bandit-report.json`

### 4. Codecov Dashboard

1. Go to [codecov.io](https://codecov.io)
2. Connect GitHub account
3. Find your repository
4. View coverage trends and reports

---

## 🔧 Customization

### Add More Python Versions

Edit `.github/workflows/tests.yml`:

```yaml
strategy:
  matrix:
    python-version: ["3.11", "3.12", "3.13"]  # Add 3.13
```

### Adjust Coverage Thresholds

Edit `.github/workflows/coverage.yml`:

```yaml
- name: Comment coverage on PR
  with:
    MINIMUM_GREEN: 90   # Changed from 85
    MINIMUM_ORANGE: 75  # Changed from 70
```

### Skip CI for Specific Commits

Add to commit message:

```bash
git commit -m "Quick fix [skip ci]"
```

### Manual Workflow Dispatch

Manually run workflows from GitHub Actions tab:

```
1. Go to Actions tab
2. Select workflow
3. Click "Run workflow"
4. Choose branch
5. Click "Run workflow"
```

---

## 📈 Performance Optimization

### 1. Cache Dependencies

Workflows automatically cache `pip` packages:

```yaml
cache: pip  # Automatic pip caching
```

### 2. Skip Redundant Checks

- Coverage only runs on main/develop
- Deployment only runs on tags
- Schedule runs off-peak (2 AM UTC)

### 3. Parallel Jobs

Jobs run in parallel by default:
- test, security, code-quality run simultaneously
- Saves 10+ minutes per workflow run

### 4. Fast Failure

Workflows fail fast on:
- Python syntax errors (flake8 E9, F63, F7, F82)
- Tests that fail (pytest)

---

## 🐛 Troubleshooting

### "No tests found"

**Solution:** Create `tests/` directory:

```bash
mkdir -p tests/
# Add test files here
```

### "Codecov upload failed"

**Solution:** Codecov doesn't require token for public repos. It's OK to fail.

### "Docker login failed"

**Solution:** Add Docker secrets to GitHub:
1. Settings → Secrets
2. Add `DOCKER_USERNAME` and `DOCKER_PASSWORD`
3. Only needed if pushing to Docker Hub

### "Coverage comment missing on PR"

**Solution:** Needs GITHUB_TOKEN (provided automatically). Check permissions.

### Workflow never runs

**Solution:** Check:
- Branch name matches trigger (`main`, `develop`)
- Push has actual commits (not empty)
- Workflow file has valid YAML

---

## 🎯 Recommended Branch Strategy

```
main (production)
  ├─ Always passes all checks
  ├─ Protected branch
  └─ Tagged releases

develop (development)
  ├─ Integration branch
  ├─ All PRs merged here
  └─ Less strict requirements

feature/name (feature branch)
  ├─ Created from develop
  ├─ PR to develop
  └─ All checks must pass
```

---

## 📚 Integration Examples

### Local Pre-commit Hook

```bash
#!/bin/bash
# .git/hooks/pre-commit

echo "Running local tests..."
pytest tests/ -q || exit 1

echo "Checking code quality..."
flake8 dq/ scripts/ app.py --max-line-length=127 || exit 1

echo "All checks passed!"
```

### IDE Integration

**VS Code:**
1. Install "Python" extension
2. Install "Pylance" extension
3. Enable linting in settings
4. Run tests with Test Explorer

**PyCharm:**
1. Settings → Tools → Python Integrated Tools
2. Enable pytest
3. Enable inspection on save
4. View coverage results in editor

---

## 🔐 Security Best Practices

### 1. Secrets Management

✓ Never commit secrets
✓ Use GitHub Secrets
✓ Rotate keys regularly
✓ Audit secret access

### 2. Dependency Management

✓ Pin dependency versions
✓ Run security audits daily
✓ Update regularly
✓ Check for vulnerabilities

### 3. Code Review

✓ Require PR reviews
✓ Require all checks pass
✓ Dismiss stale approvals
✓ Enforce branch protection

### 4. Access Control

✓ Limit admin access
✓ Use branch protection
✓ Require signed commits
✓ Audit workflow permissions

---

## 📊 Metrics to Track

| Metric | Target | Tool |
|--------|--------|------|
| Test Coverage | ≥85% | Codecov |
| Code Quality | A | Radon |
| Security Scan | 0 critical | Bandit |
| Build Time | <5 min | GitHub Actions |
| Uptime | ≥99.9% | GitHub Status |

---

## 🎓 Next Steps

1. ✅ Workflows created and committed
2. ✅ GitHub Actions automatically enabled
3. ✅ Configure optional secrets (Docker, Codecov)
4. ✅ Create `tests/` directory with test files
5. ✅ Monitor workflow runs in Actions tab
6. ✅ Set up branch protection
7. ✅ Add pre-commit hooks locally
8. ✅ Continue to Phase 6 (PostgreSQL)

---

## 📞 Support

- **GitHub Actions Docs**: https://docs.github.com/en/actions
- **Codecov**: https://codecov.io
- **Bandit**: https://bandit.readthedocs.io
- **Pytest**: https://docs.pytest.org
