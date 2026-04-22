# Fly.io Pricing Data - April 2025

**Source:** https://fly.io/docs/about/pricing/  
**Last Retrieved:** April 21, 2025  
**Credibility:** Tier 1 (Official Documentation)

## Pricing Model: Pay-as-You-Go (No Monthly Plans)

Fly.io charges based on actual usage - **no monthly subscription fees**. You pay for what you provision, pro-rated by the second.

## Compute Pricing (Shared CPU Machines - US East)

### Starter Configurations (Best for FastAPI)

| Configuration | vCPU | RAM | Price/Month (24/7) |
|---------------|------|-----|-------------------|
| **shared-cpu-1x (256MB)** | 1 shared | 256 MB | **$2.02** |
| shared-cpu-1x (512MB) | 1 shared | 512 MB | $3.32 |
| shared-cpu-1x (1GB) | 1 shared | 1 GB | $5.92 |
| shared-cpu-1x (2GB) | 1 shared | 2 GB | $11.11 |
| shared-cpu-2x (512MB) | 2 shared | 512 MB | $4.04 |
| shared-cpu-2x (1GB) | 2 shared | 1 GB | $6.64 |
| shared-cpu-2x (2GB) | 2 shared | 2 GB | $11.83 |
| shared-cpu-2x (4GB) | 2 shared | 4 GB | $22.22 |
| shared-cpu-4x (1GB) | 4 shared | 1 GB | $8.08 |
| shared-cpu-4x (2GB) | 4 shared | 2 GB | $13.27 |
| shared-cpu-4x (4GB) | 4 shared | 4 GB | $23.66 |
| shared-cpu-4x (8GB) | 4 shared | 8 GB | $44.44 |

### Performance CPU Machines (Dedicated)

| Configuration | CPU | RAM | Price/Month (24/7) |
|---------------|-----|-----|-------------------|
| performance-1x (2GB) | 1 performance | 2 GB | $32.19 |
| performance-1x (4GB) | 1 performance | 4 GB | $42.58 |
| performance-2x (4GB) | 2 performance | 4 GB | $64.39 |
| performance-2x (8GB) | 2 performance | 8 GB | $85.17 |
| performance-4x (8GB) | 4 performance | 8 GB | $128.77 |

## Additional Resource Costs

| Resource | Price |
|----------|-------|
| **Volumes (Persistent Storage)** | $0.15/GB per month |
| **Volume Snapshots** | $0.08/GB per month (first 10GB free) |
| **Egress (North America/Europe)** | $0.02/GB |
| **Egress (Asia Pacific/Oceania/South America)** | $0.04/GB |
| **Egress (Africa/India)** | $0.12/GB |
| **Dedicated IPv4** | $2/month |
| **SSL Certificates** | First 10 free, then $0.10/mo |
| **Static Egress IP** | ~$3.60/month |

## Machine Reservation Blocks (Save 40%)

Pay upfront for 40% discount on compute:

| Block Type | Upfront Cost | Monthly Value |
|------------|--------------|---------------|
| Shared Machines | $36/year | $5/month |
| Shared Machines | $360/year | $50/month |
| Performance Machines | $144/year | $20/month |
| Performance Machines | $1,440/year | $200/month |

## Database Pricing

### Managed Postgres
- Pricing based on selected plan + storage
- Refer to Fly.io dashboard for current pricing

### Unmanaged Fly Postgres (Self-managed)
- Single node dev cluster: ~$2/month
- Three-node production cluster: $82-164/month

## Stopped Machines
- **$0.15 per GB per month** for rootfs only
- No CPU/RAM charges when stopped

## Key Features for FastAPI
- Native Docker support
- Multiple regions (20+ global regions)
- Private networking
- Horizontal autoscaling
- HTTP/2 and HTTP/3 support
- WebSockets support
- Custom domains
- Automatic TLS certificates
- Built-in CI/CD via GitHub integration
- PostgreSQL, Redis, Tigris Object Storage extensions

## Free Allowances (Legacy Plans Only)
- Up to 3 shared-cpu-1x 256mb VMs
- 3GB persistent volume storage
- 100 GB egress (North America/Europe)
- 30 GB egress (other regions)

**Note:** New customers do NOT receive free allowances. Must provide credit card.

## FastAPI Cost Examples (24/7 Operation)

### Tiny App (256MB RAM, 1 shared CPU)
- Compute: **$2.02/month**
- 1GB Volume: $0.15/month
- **Total: ~$2.17/month**

### Small App (1GB RAM, 1 shared CPU)
- Compute: **$5.92/month**
- 5GB Volume: $0.75/month
- **Total: ~$6.67/month**

### Medium App (2GB RAM, 2 shared CPU)
- Compute: **$11.83/month**
- 10GB Volume: $1.50/month
- **Total: ~$13.33/month**

### Production App (4GB RAM, 2 performance CPU)
- Compute: **$64.39/month**
- 20GB Volume: $3.00/month
- Dedicated IPv4: $2/month
- **Total: ~$69.39/month**

## Cost Comparison Notes
- Cheapest option for small apps (as low as $2/month)
- No cold starts (always-running by default)
- Can scale to zero to save costs (auto-stop/auto-start)
- Region-specific pricing varies (US East shown above)
