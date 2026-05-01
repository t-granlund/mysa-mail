# Cloudflare Pricing 2025 - Executive Summary

**Research Date:** April 21, 2026  
**Sources:** Official Cloudflare Documentation (developers.cloudflare.com)

---

## TL;DR - Key Pricing Numbers

| Service | Free Tier | Paid Tier | Cost Basis |
|---------|-----------|-----------|------------|
| **Workers** | 100K req/day, 10ms CPU | $5/mo + $0.30/million req + $0.02/million CPU-ms | Requests + CPU time |
| **D1** | 5M rows read/day, 100K writes/day, 5GB | $5/mo + $0.001/M rows read + $1.00/M rows written + $0.75/GB-mo | Rows + Storage |
| **R2** | 10GB, 1M Class A, 10M Class B ops | $0.015/GB + $4.50/M Class A + $0.36/M Class B | Storage + Operations |
| **Pages** | 500 builds/mo, 1 concurrent, 20K files | Uses Workers pricing for Functions | Build limits + Workers |

---

## Detailed Findings

### Workers (Serverless Compute)

**Free Tier:**
- 100,000 requests/day (resets daily at 00:00 UTC)
- 10 milliseconds of CPU time per invocation
- Static asset requests: unlimited

**Paid Tier (Standard):**
- Base cost: $5/month minimum
- Included: 10 million requests/month
- Additional: $0.30 per million requests
- CPU time included: 30 million CPU milliseconds/month
- Additional CPU: $0.02 per million CPU milliseconds
- Max CPU time: 5 minutes per invocation (default: 30 seconds), 15 minutes for Cron/Queue

**Notes:**
- WebSocket connections: charged as 1 request for initial upgrade; messages free
- Subrequests from Workers: not billed
- No egress/data transfer charges

---

### D1 (Serverless SQL Database)

**Free Tier (Daily limits - reset 00:00 UTC):**
- Rows read: 5 million/day
- Rows written: 100,000/day
- Storage: 5 GB total (across all databases)

**Paid Tier (Monthly - reset on subscription renewal):**
- Included in Workers Paid: 25 billion rows read/month + 50 million rows written/month + 5 GB storage
- Overage: $0.001 per million rows read
- Overage: $1.00 per million rows written
- Overage storage: $0.75 per GB-month

**Important:**
- No egress/data transfer charges
- Free tier limits are hard limits (queries fail when exceeded)

---

### R2 (Object Storage)

**Free Tier:**
- Storage: 10 GB-month/month (Standard storage only)
- Class A operations: 1 million/month
- Class B operations: 10 million/month
- Egress: Free

**Paid Pricing:**

| Component | Standard Storage | Infrequent Access |
|-----------|------------------|-------------------|
| Storage | $0.015/GB-month | $0.01/GB-month |
| Class A Ops | $4.50/million | $9.00/million |
| Class B Ops | $0.36/million | $0.90/million |
| Data Retrieval | None | $0.01/GB |
| Egress | Free | Free |

**Free Operations:** DeleteObject, DeleteBucket, AbortMultipartUpload

**Class A Operations:** ListBuckets, PutBucket, ListObjects, PutObject, CopyObject, CompleteMultipartUpload, CreateMultipartUpload, etc.

**Class B Operations:** HeadBucket, HeadObject, GetObject, UsageSummary, GetBucketEncryption, etc.

---

### Pages (Static Site Hosting)

**Free Tier:**
- Builds: 1 concurrent at a time
- Builds per month: 500
- Files: 20,000 per site
- File size: 25 MiB max per file
- Custom domains: 100 per project
- Build timeout: 20 minutes

**Paid Tiers:**

| Plan | Pro | Business | Enterprise |
|------|-----|----------|------------|
| Concurrent builds | 5 | 20 | - |
| Builds/month | 5,000 | 20,000 | - |
| Custom domains | 250 | 500 | 500¹ |
| Files | 100,000 | 100,000 | 100,000 |

**Functions:** Pages Functions billed as Workers (uses same quotas/pricing)

---

## Project Context: Mysa Mail

Given this is a FastAPI + SvelteKit email application, the most relevant Cloudflare services would be:

1. **Workers** - Could be used for API serverless functions (alternative to VPS)
2. **D1** - SQLite-based database suitable for email metadata, user preferences
3. **R2** - For storing email attachments, exports
4. **Pages** - For the SvelteKit frontend (static + SSR via Functions)

### Estimated Monthly Costs (Medium Usage)

| Service | Usage | Estimated Cost |
|---------|-------|----------------|
| Workers | 50M requests, 5M CPU-ms | ~$17/month |
| D1 | 10B rows read, 10M rows written, 10GB | ~$12/month |
| R2 | 50GB, 500K Class A, 50M Class B | ~$4/month |
| Pages | 1,000 builds | Free (under Workers) |
| **Total** | | **~$33/month** |

---

## Source Reliability

All data sourced from **Tier 1** sources:
- developers.cloudflare.com/workers/platform/pricing/
- developers.cloudflare.com/pages/platform/limits/
- developers.cloudflare.com/r2/pricing/
- developers.cloudflare.com/d1/platform/pricing/

Last updated: April 21, 2026 (per source documentation)
