# Render.com Pricing Data - April 2025

**Source:** https://render.com/pricing
**Last Retrieved:** April 21, 2025
**Credibility:** Tier 1 (Official Documentation)

## Workspace Plans (Monthly Platform Fees)

| Plan | Price/month | Key Features |
|------|-------------|--------------|
| Hobby | $0/user/month | 1 project with 2 environments, 100GB bandwidth, 500 build minutes, vertical scaling, email support |
| Professional | $19/user/month | Unlimited projects, 500GB bandwidth, horizontal autoscaling, preview environments, chat support |
| Organization | $29/user/month | Unlimited team, 1TB bandwidth, SOC 2, ISO 27001, HIPAA |
| Enterprise | Custom pricing | SAML SSO, dedicated support, SLA guarantees |

## Web Services (FastAPI Hosting) - Instance Pricing

| Instance Type | Monthly Cost | RAM | CPU |
|---------------|--------------|-----|-----|
| **Free** | $0/month | 512 MB | 0.1 |
| Starter | $7/month | 512 MB | 0.5 |
| Standard | $25/month | 2 GB | 1 |
| Pro | $85/month | 4 GB | 2 |
| Pro Plus | $175/month | 8 GB | 4 |
| Pro Max | $225/month | 16 GB | 4 |
| Pro Ultra | $450/month | 32 GB | 8 |
| Custom | Contact sales | Up to 512 GB | Up to 64 |

## Free Tier Details (Web Services)
- **Cost:** $0/month
- **Resources:** 512 MB RAM, 0.1 CPU
- **Limitations:** 
  - Web services spin down after 15 minutes of inactivity
  - Spin down may cause cold start delays
  - Limited to hobby/personal projects

## Starter Tier Details
- **Cost:** $7/month per instance
- **Resources:** 512 MB RAM, 0.5 CPU
- **Features:**
  - Always-on service (no spin-down)
  - SSH access available
  - Suitable for small production apps

## Additional Costs
- **Persistent Disks:** $0.25/GB per month
- **Bandwidth (overages):** $15 per 100 GB
- **Build pipeline minutes:** Included in workspace plan
- **Private links:** $30/month + $3/100GB bandwidth

## Database Pricing (PostgreSQL)
| Tier | Instance | Price | CPU | RAM | Connections |
|------|----------|-------|-----|-----|---------------|
| Free | Free | $0 (30-day limit) | 0.1 | 256 MB | 100 |
| Basic | Basic-256mb | $6/month | 0.1 | 256 MB | 100 |
| Basic | Basic-1gb | $19/month | 0.5 | 1 GB | 100 |
| Basic | Basic-4gb | $75/month | 2 | 4 GB | 100 |
| Pro | Pro-4gb | $55/month | 1 | 4 GB | 100 |
| Pro | Pro-8gb | $100/month | 2 | 8 GB | 200 |

## Key Features for FastAPI
- Python native support
- Docker container deployment
- HTTP/2 and HTTP/3 support
- WebSockets support
- Custom domains (up to 2 on Hobby, unlimited on paid plans)
- Automatic TLS certificates
- Zero-downtime deploys
- Health checks
- Log streams (7-30 days retention)
- REST API for automation

## Free Tier Suitability for FastAPI
✅ **Good for:** Development, testing, learning, very low-traffic personal projects
⚠️ **Limitations:** Cold starts after inactivity, limited compute power, 30-day limit on some services
