# 🌿 Mysa Mail - Deployment Guide

> Find your calm in the chaos.

This guide walks you through deploying Mysa Mail from scratch, including GitHub repository setup, Azure AD configuration, and Vercel deployment with CI/CD automation.

## 📋 Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Step 1: GitHub Repository Setup](#step-1-github-repository-setup)
- [Step 2: Azure AD Configuration](#step-2-azure-ad-configuration)
- [Step 3: Vercel Deployment](#step-3-vercel-deployment)
- [Step 4: CI/CD Configuration](#step-4-cicd-configuration)
- [Environment Variables Reference](#environment-variables-reference)
- [Branch Strategy](#branch-strategy)
- [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Tools

| Tool | Purpose | Installation |
|------|---------|-------------|
| **Git** | Version control | [git-scm.com](https://git-scm.com/) |
| **Node.js 20+** | Frontend build | [nodejs.org](https://nodejs.org/) |
| **Python 3.11+** | Backend runtime | [python.org](https://python.org/) |
| **GitHub CLI** | Repo management | `brew install gh` |
| **Azure CLI** | Azure AD setup | `brew install azure-cli` |
| **Vercel CLI** | Deployment | `npm i -g vercel` |
| **jq** | JSON parsing | `brew install jq` |

### Required Accounts

- **GitHub** account with repository creation permissions
- **Azure** subscription with Azure AD admin access (for app registrations)
- **Vercel** account (free tier works!)

---

## Quick Start

If you're in a hurry, run these scripts in order:

```bash
# 1. Make scripts executable
chmod +x scripts/setup_*.sh

# 2. Set up GitHub repository
./scripts/setup_github.sh

# 3. Configure Azure AD apps
./scripts/setup_azure.sh

# 4. Deploy to Vercel
./scripts/setup_vercel.sh
```

---

## Step 1: GitHub Repository Setup

### Automated Setup

```bash
./scripts/setup_github.sh
```

This script will:
- ✅ Create a private GitHub repository
- ✅ Set up `main` (production) and `dev` (development) branches
- ✅ Configure branch protection rules
- ✅ Push initial code
- ✅ Update `.gitignore` with comprehensive patterns

### Manual Setup (Alternative)

1. **Create Repository**
   ```bash
   gh repo create mysa-mail --private --source=. --push
   ```

2. **Create Dev Branch**
   ```bash
   git checkout -b dev
   git push -u origin dev
   git checkout main
   ```

3. **Configure Branch Protection**
   - Go to Settings → Branches
   - Add rule for `main` branch
   - Enable "Require pull request reviews"
   - Enable "Require status checks to pass"

---

## Step 2: Azure AD Configuration

### Automated Setup

```bash
./scripts/setup_azure.sh
```

This script will:
- ✅ Create **Development** app registration (localhost)
- ✅ Create **Production** app registration (Vercel domain)
- ✅ Configure Microsoft Graph API permissions
- ✅ Generate `.env.local` with your credentials

### Manual Setup (Alternative)

1. **Log in to Azure Portal**
   - Navigate to [Azure Portal](https://portal.azure.com)
   - Go to **Azure Active Directory** → **App registrations**

2. **Create Development App**
   - Click "New registration"
   - Name: `Mysa Mail (Development)`
   - Supported account types: Single tenant
   - Redirect URI: `http://localhost:5173`

3. **Create Production App**
   - Click "New registration"
   - Name: `Mysa Mail (Production)`
   - Supported account types: Single tenant
   - Redirect URI: `https://mysa-mail.vercel.app`

4. **Configure API Permissions** (for both apps)
   - Go to API permissions → Add permission
   - Microsoft Graph → Delegated permissions
   - Add:
     - `User.Read`
     - `Mail.Read`
     - `Mail.ReadWrite`
     - `Mail.Send`
   - Grant admin consent (if you have permissions)

5. **Enable ID Tokens**
   - Go to Authentication
   - Under "Implicit grant and hybrid flows"
   - Check "ID tokens"

### Azure AD Values to Save

| Value | Where to Find | Used In |
|-------|--------------|--------|
| **Tenant ID** | Azure AD Overview | All environments |
| **Dev Client ID** | Dev app Overview | `.env.local` |
| **Prod Client ID** | Prod app Overview | Vercel env vars |

---

## Step 3: Vercel Deployment

### Automated Setup

```bash
./scripts/setup_vercel.sh
```

This script will:
- ✅ Install Vercel CLI if needed
- ✅ Link project to Vercel
- ✅ Guide you through environment variable setup
- ✅ Deploy to preview and production

### Manual Setup (Alternative)

1. **Install Vercel CLI**
   ```bash
   npm i -g vercel
   ```

2. **Link Project**
   ```bash
   cd web
   vercel link
   ```

3. **Configure Environment Variables**
   
   In Vercel Dashboard → Settings → Environment Variables:

   **Production Environment:**
   | Variable | Value |
   |----------|-------|
   | `PUBLIC_AZURE_CLIENT_ID` | Your production app client ID |
   | `PUBLIC_AZURE_TENANT_ID` | Your Azure tenant ID |
   | `PUBLIC_REDIRECT_URI` | `https://mysa-mail.vercel.app` |
   | `PUBLIC_API_URL` | Your API URL |

   **Preview Environment:**
   | Variable | Value |
   |----------|-------|
   | `PUBLIC_AZURE_CLIENT_ID` | Your dev app client ID |
   | `PUBLIC_AZURE_TENANT_ID` | Your Azure tenant ID |
   | `PUBLIC_REDIRECT_URI` | Your preview URL |
   | `PUBLIC_API_URL` | Your dev API URL |

4. **Deploy**
   ```bash
   vercel          # Preview deployment
   vercel --prod   # Production deployment
   ```

---

## Step 4: CI/CD Configuration

### GitHub Secrets

Add these secrets to your GitHub repository:

**Settings → Secrets and variables → Actions → New repository secret**

| Secret | How to Get It |
|--------|---------------|
| `VERCEL_TOKEN` | [vercel.com/account/tokens](https://vercel.com/account/tokens) → Create token |
| `VERCEL_ORG_ID` | Found in `web/.vercel/project.json` after linking |
| `VERCEL_PROJECT_ID` | Found in `web/.vercel/project.json` after linking |

### Getting Vercel IDs

After running `vercel link`, check:

```bash
cat web/.vercel/project.json
```

Output:
```json
{
  "orgId": "team_xxxxxxxxxxxx",
  "projectId": "prj_xxxxxxxxxxxx"
}
```

### Workflow Triggers

The CI/CD pipeline (`.github/workflows/deploy.yml`) triggers on:

| Event | Action |
|-------|--------|
| Push to `main` | Deploy to **production** |
| Push to `dev` | Deploy to **preview** |
| Pull Request to `main` or `dev` | Run tests + deploy preview |

---

## Environment Variables Reference

### Frontend (SvelteKit)

| Variable | Description | Dev Value | Prod Value |
|----------|-------------|-----------|------------|
| `PUBLIC_AZURE_CLIENT_ID` | Azure AD app ID | Dev app ID | Prod app ID |
| `PUBLIC_AZURE_TENANT_ID` | Azure tenant | Your tenant ID | Your tenant ID |
| `PUBLIC_REDIRECT_URI` | OAuth callback | `http://localhost:5173` | `https://mysa-mail.vercel.app` |
| `PUBLIC_API_URL` | Backend API | `http://localhost:8000` | Your API URL |

### Backend (Python/FastAPI)

| Variable | Description |
|----------|-------------|
| `AZURE_CLIENT_ID` | Same as frontend |
| `AZURE_TENANT_ID` | Same as frontend |
| `DATABASE_URL` | SQLite or PostgreSQL URL |
| `DEBUG` | Enable debug mode |

---

## Branch Strategy

```
main (production)
  │
  ├── Deployed to: mysa-mail.vercel.app
  ├── Protected: Requires PR + review
  └── Stable, tested code only

dev (development)
  │
  ├── Deployed to: mysa-mail-dev.vercel.app (preview)
  ├── Integration branch
  └── Feature branches merge here first

feature/* (local)
  │
  ├── Create from: dev
  ├── Merge to: dev (via PR)
  └── Gets preview deployment per PR
```

### Workflow Example

```bash
# Start a new feature
git checkout dev
git pull
git checkout -b feature/add-dark-mode

# Work on your feature...
git add .
git commit -m "feat: add dark mode toggle"
git push -u origin feature/add-dark-mode

# Create PR to dev → automatic preview deployment
# After review, merge to dev

# When ready for production:
# Create PR from dev to main → merge → production deployment
```

---

## Troubleshooting

### OAuth Redirect Issues

**Problem:** "Redirect URI mismatch" error

**Solution:**
1. Check that `PUBLIC_REDIRECT_URI` exactly matches Azure AD registration
2. Include trailing slash consistency (either both have it or both don't)
3. Verify HTTPS vs HTTP (prod must be HTTPS)

### Vercel Deployment Fails

**Problem:** Build fails with missing environment variables

**Solution:**
1. Check all `PUBLIC_*` variables are set in Vercel dashboard
2. Verify they're set for the correct environment (Production vs Preview)
3. Redeploy after adding variables

### GitHub Actions Fails

**Problem:** "VERCEL_TOKEN" not found

**Solution:**
1. Go to repo Settings → Secrets → Actions
2. Add `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`
3. Verify secret names match exactly (case-sensitive)

### Azure AD Consent Issues

**Problem:** "AADSTS65001: User hasn't consented"

**Solution:**
1. Ask Azure AD admin to grant admin consent
2. Or add `prompt=consent` to auth URL for user consent
3. Check API permissions are correctly configured

### Local Development Issues

**Problem:** App won't connect to Azure AD locally

**Solution:**
1. Verify `.env.local` exists in `web/` directory
2. Check `PUBLIC_REDIRECT_URI=http://localhost:5173`
3. Ensure dev app registration has localhost redirect URI
4. Restart dev server: `npm run dev`

---

## Useful Commands

```bash
# View Vercel deployment logs
vercel logs

# Check deployment status
vercel ls

# View environment variables
vercel env ls

# Pull production env vars locally
vercel env pull .env.local

# Rollback to previous deployment
vercel rollback

# View GitHub workflow runs
gh run list

# View specific workflow run
gh run view <run-id>
```

---

## Security Checklist

- [ ] All `PUBLIC_*` environment variables are non-sensitive (client IDs, redirect URIs)
- [ ] No secrets committed to git (check `.gitignore`)
- [ ] Branch protection enabled on `main`
- [ ] GitHub secrets properly configured
- [ ] Azure AD apps use appropriate sign-in audience
- [ ] HTTPS enforced in production
- [ ] API permissions follow principle of least privilege

---

## Support

If you run into issues:

1. Check the [Troubleshooting](#troubleshooting) section
2. Review logs: `vercel logs` or GitHub Actions logs
3. Verify all environment variables are set correctly
4. Ensure Azure AD app registrations are configured properly

---

🌿 *Find your calm in the chaos. Happy deploying!*
