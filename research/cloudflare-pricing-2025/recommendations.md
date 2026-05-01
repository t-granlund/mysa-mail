# Cloudflare Pricing 2025 - Project Recommendations

## For Mysa Mail Application

### Current Tech Stack
- **Backend:** FastAPI (Python)
- **Frontend:** SvelteKit
- **Database:** Likely PostgreSQL/SQLite (inferred from codebase)
- **Providers:** Gmail, Microsoft, Apple (OAuth-based)

---

## Recommended Cloudflare Stack

### Option 1: Full Cloudflare Stack (Best Cost Efficiency)

| Component | Service | Plan | Est. Cost |
|-----------|---------|------|-----------|
| Frontend | Pages | Free | $0 |
| API | Workers (Python) | Paid | $5-15/mo |
| Database | D1 | Paid | $5-10/mo |
| File Storage | R2 | Free tier + overages | $0-5/mo |
| **Total** | | | **$10-30/mo** |

### Option 2: Hybrid Stack (Easier Migration)

| Component | Service | Notes |
|-----------|---------|-------|
| Frontend | Pages | Deploy SvelteKit static + SSR |
| API | Keep existing VPS | Or migrate gradually to Workers |
| Database | D1 for new features | Keep existing DB for migration period |
| File Storage | R2 | Immediate benefit for attachments |

---

## Prioritized Action Items

### Immediate (Free Tier Viable)

1. **Set up Cloudflare Pages for Frontend**
   - Cost: FREE (500 builds/month, 20K files)
   - Action: Configure SvelteKit static adapter, connect GitHub repo
   - Limit: Build timeout 20 minutes

2. **Create R2 Bucket for Attachments**
   - Cost: FREE (up to 10GB storage)
   - Action: Create bucket, configure S3-compatible API
   - Benefit: No egress fees vs AWS S3

3. **Prototype D1 Database**
   - Cost: FREE (5GB, 5M rows read/day)
   - Action: Create test database, evaluate SQLite compatibility
   - Consider: Drizzle ORM for type-safe queries

### Short-term (Requires Paid Plan)

4. **Migrate to Workers Paid Plan**
   - Trigger: When >100K requests/day
   - Cost: $5/month minimum
   - Includes: 10M requests, 30M CPU-ms, D1 quota

5. **Evaluate Python Workers**
   - Status: Currently in Beta
   - Consideration: FastAPI may need adaptation
   - Alternative: Keep FastAPI on VPS, use Workers for specific functions

### Medium-term (Scale Considerations)

6. **Optimize D1 Usage**
   - Strategy: Index frequently queried columns
   - Benefit: Reduce "rows read" count significantly
   - Cost Impact: Lower overage charges

7. **Implement R2 Infrequent Access**
   - Use case: Old email attachments
   - Cost: $0.01/GB vs $0.015/GB
   - Trade-off: $0.01/GB retrieval fee

---

## Cost Scenarios

### Scenario A: Small Personal Use
- Users: 1-10
- Emails: <10K/month
- Attachments: <5GB

| Service | Tier | Cost |
|---------|------|------|
| Workers | Free | $0 |
| D1 | Free | $0 |
| R2 | Free | $0 |
| Pages | Free | $0 |
| **Total** | | **$0/month** |

### Scenario B: Small Team (10-50 users)
- Users: 50
- Emails: 100K/month
- Attachments: 50GB

| Service | Usage | Cost |
|---------|-------|------|
| Workers | 5M requests | $5 base |
| D1 | 1B rows read, 5M written | $5 base + $1 |
| R2 | 50GB, 100K Class A, 10M Class B | $0.60 + $3.60 |
| Pages | 500 builds | $0 (included) |
| **Total** | | **~$10/month** |

### Scenario C: Growing Product (500+ users)
- Users: 500
- Emails: 1M/month
- Attachments: 200GB

| Service | Usage | Cost |
|---------|-------|------|
| Workers | 50M requests, 20M CPU-ms | $5 + $12 + $0.40 |
| D1 | 10B rows read, 20M written, 20GB | $5 + $10 + $11.25 |
| R2 | 200GB, 500K Class A, 100M Class B | $3 + $2.25 + $36 |
| Pages | 1,000 builds | $0 (included) |
| **Total** | | **~$85/month** |

---

## Key Decision Factors

### Use Cloudflare If:
- ✅ Cost sensitivity (free tier generous)
- ✅ Global distribution needed (edge network)
- ✅ S3-compatible storage needed (R2)
- ✅ SQL database acceptable (D1 = SQLite)
- ✅ Team familiar with modern JS/TS tooling

### Consider Alternatives If:
- ❌ Complex relational queries needed (D1 limitations)
- ❌ Python-only backend required (Workers Python in beta)
- ❌ Specific database features needed (PostgreSQL extensions)

---

## Migration Path

### Phase 1: Frontend (Week 1)
```
1. Configure SvelteKit for static export
2. Set up Cloudflare Pages project
3. Connect GitHub repository
4. Verify build process (< 20 min timeout)
5. Configure custom domain
```

### Phase 2: File Storage (Week 2)
```
1. Create R2 bucket
2. Implement S3-compatible upload
3. Migrate existing attachments
4. Update email attachment URLs
```

### Phase 3: Database Evaluation (Week 3-4)
```
1. Create D1 database
2. Design schema for email metadata
3. Test with subset of data
4. Evaluate query performance
5. Decision: Full migration or hybrid
```

### Phase 4: API Migration (If applicable)
```
1. Identify stateless API endpoints
2. Port to Workers (TypeScript or Python)
3. Implement service bindings
4. Gradual traffic migration
5. Monitor costs and performance
```

---

## Monitoring Recommendations

Set up alerts for:

| Metric | Free Tier Limit | Alert Threshold |
|--------|-----------------|-----------------|
| Workers Requests | 100K/day | 80K/day |
| D1 Rows Read | 5M/day | 4M/day |
| D1 Rows Written | 100K/day | 80K/day |
| D1 Storage | 5GB | 4GB |
| R2 Storage | 10GB | 8GB |
| R2 Class A | 1M/month | 800K |
| R2 Class B | 10M/month | 8M |
| Pages Builds | 500/month | 400 |

---

## Final Recommendation

**Start with the free tier immediately for Pages + R2.** These provide immediate value with zero risk:

- **Pages:** Deploy SvelteKit frontend (free, better than Vercel for attachments due to R2 integration)
- **R2:** Store email attachments (free 10GB, no egress fees)

**Evaluate D1** within 2 weeks to determine if SQLite meets your relational needs. If yes, migrate incrementally. If not, continue with existing database.

**Keep FastAPI on VPS initially.** Migrate API endpoints to Workers only if Python Workers reach GA and FastAPI runs well, or if cost savings justify the effort.

**Expected Monthly Cost:** $0-10 for small scale, $30-50 for medium scale.
