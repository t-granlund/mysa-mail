# Railway.app Pricing Data - April 2025

**Source:** https://railway.app/pricing  
**Last Retrieved:** April 21, 2025  
**Credibility:** Tier 1 (Official Documentation)

## Pricing Model: Usage-Based (Pay for what you use, by the second)

## Workspace Plans (Monthly Minimums)

| Plan | Monthly Minimum | Included Credits | Key Features |
|------|-----------------|------------------|--------------|
| **Free** | $1/month (after trial) | $5 one-time trial credit | Up to 1 vCPU / 0.5 GB RAM per service, 0.5 GB volume, community support |
| Hobby | $5/month | $5/month usage credit | Up to 48 vCPU / 48 GB RAM per service, up to 5 replicas, 5 GB storage |
| Pro | $20/month | $20/month usage credit | Up to 1,000 vCPU / 1 TB RAM per service, up to 42 replicas, 1 TB storage |
| Enterprise | Custom | Custom | Up to 2,400 vCPU / 2.4 TB RAM per service, HIPAA, dedicated VMs |

## Usage-Based Resource Pricing

| Resource | Price |
|------------|-------|
| **Memory** | $0.00000386 per GB / sec |
| **CPU** | $0.00000772 per vCPU / sec |
| **Volumes** | $0.00000006 per GB / sec |
| **Egress** | $0.05 per GB |
| **Object Storage** | $0.015 per GB-month |

## FastAPI Cost Estimates (24/7 operation, ~2,628,000 seconds/month)

### Small App (0.5 vCPU, 512 MB RAM)
- CPU: 0.5 × $0.00000772 × 2,628,000 = **~$10.14/month**
- Memory: 0.5 × $0.00000386 × 2,628,000 = **~$5.07/month**
- **Total: ~$15.21/month** (plus egress)

### Medium App (1 vCPU, 1 GB RAM)
- CPU: 1 × $0.00000772 × 2,628,000 = **~$20.29/month**
- Memory: 1 × $0.00000386 × 2,628,000 = **~$10.14/month**
- **Total: ~$30.43/month** (plus egress)

### Hobby Plan Breakdown
- Monthly minimum: $5
- Includes: $5 usage credit
- After $5 usage: pay per-second pricing above

## Free Trial Details
- **$5 one-time credit** for new users
- 30-day expiration on trial credits
- Credit card NOT required for trial
- Upgrade carries over remaining balance

## Resource Limits per Plan

| Resource | Free | Hobby | Pro | Enterprise |
|----------|------|-------|-----|------------|
| Projects | 1 (after trial) | 50 | 100 | Unlimited |
| Services/project | 3 (after trial) | 50 | 100 | Unlimited |
| Max vCPU/service | 1 | 48 | 1,000 | 2,400 |
| Max RAM/service | 0.5 GB | 48 GB | 1 TB | 2.4 TB |
| Replicas/service | 1 | Up to 5 | Up to 42 | Up to 50 |
| Volume storage | 0.5 GB | 5 GB | 1 TB | 5 TB |
| Ephemeral disk | 1 GB | 100 GB | 100 GB | 100 GB |

## Key Features for FastAPI
- Native Docker support
- GitHub repo deployment
- Custom domains (2 on Hobby, unlimited on Pro+)
- Private networking
- Horizontal autoscaling
- Preview environments
- Built-in databases (PostgreSQL, MySQL, Redis, MongoDB)
- Config as code (TOML/JSON)
- One-click rollbacks
- Log retention (3 days Hobby, 30 days Pro, 90 days Enterprise)
- Webhooks

## Database Pricing
Built-in databases available with same usage-based pricing model:
- PostgreSQL
- MySQL
- Redis
- MongoDB

## Cost Comparison Notes
- Railway's usage-based model can be ~40% cheaper than traditional fixed-instance pricing
- Auto-scaling means you only pay for actual usage
- No cold starts - services are always running when deployed
- Hobby plan: $5/month minimum makes it budget-friendly for small projects
- Pro plan: $20/month minimum with higher resource limits

## Free Tier Suitability for FastAPI
✅ **Good for:** Development, testing, small apps
⚠️ **Limitations:** After $5 trial credit, minimum $1/month; limited to 1 vCPU/0.5GB RAM
