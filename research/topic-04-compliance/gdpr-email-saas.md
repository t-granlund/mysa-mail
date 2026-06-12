# GDPR Requirements for Email SaaS

## Overview
The General Data Protection Regulation (GDPR) applies to all email SaaS providers processing EU user data. This document outlines key requirements for Mysa Mail.

## Data Controller vs Processor

### Mysa Mail Position
**Likely a Data Controller** for:
- User account data
- Email content processing for AI features
- User preferences and settings

**Data Processor** when:
- Using Google Cloud for AI processing
- Using Cloudflare for hosting
- Integrating with Gmail API

## Key GDPR Requirements

### 1. Lawful Basis for Processing (Article 6)
Must identify legal basis for processing email data:

**Options for Email SaaS**:
- **Consent**: Explicit user consent for AI processing
- **Contract**: Necessary for service delivery
- **Legitimate Interests**: Must balance against user rights

**Recommendation**: Implement granular consent for:
- Basic email sync (contract basis)
- AI features (consent basis)
- Analytics (legitimate interests with opt-out)

### 2. Data Minimization (Article 5)
**Requirements**:
- Only collect necessary data
- Limit AI processing to required content
- Delete temporary processing data
- Anonymize analytics data

**Implementation**:
- Allow users to disable specific AI features
- Process attachments only when needed
- Clear data retention policies
- Regular data audits

### 3. Right to Access (Article 15)
**Requirements**:
- Users can request copy of all personal data
- Must provide within 30 days
- Machine-readable format preferred

**Implementation**:
- Export feature for all user data
- Include email metadata, AI insights, settings
- JSON/CSV export options
- API endpoint for automated access

### 4. Right to Erasure/Deletion (Article 17)
**Requirements**:
- "Right to be forgotten"
- Delete all personal data upon request
- 30-day response time
- Cascade deletions to processors

**Implementation**:
```python
# Deletion workflow
async def delete_user_data(user_id: str):
    # 1. Delete from primary database
    await db.users.delete(user_id)
    
    # 2. Delete from AI context cache
    await gemini.clear_user_context(user_id)
    
    # 3. Delete from search indexes
    await search.delete_user_index(user_id)
    
    # 4. Delete from Cloudflare KV
    await kv.delete(f"user:{user_id}:*")
    
    # 5. Delete from R2 attachments
    await r2.delete_prefix(f"attachments/{user_id}/")
    
    # 6. Log deletion for audit
    await audit.log_deletion(user_id, timestamp)
```

### 5. Data Portability (Article 20)
**Requirements**:
- Export data in structured, commonly used format
- JSON, CSV acceptable
- Include all data provided by user and generated about user

**Implementation**:
- MBOX export for emails
- JSON export for AI insights and settings
- One-click export from settings

### 6. Data Protection by Design (Article 25)
**Requirements**:
- Privacy considerations from design phase
- Default privacy settings
- Minimal data collection

**Implementation**:
- Privacy-first default settings
- Granular permission controls
- Clear data usage explanations

## Technical Measures

### Encryption
**At Rest**:
- D1 database encryption (handled by Cloudflare)
- R2 object encryption (AES-256)
- KV encryption (automatic)

**In Transit**:
- TLS 1.3 for all connections
- End-to-end encryption for WebSocket

### Pseudonymization
- Use user IDs instead of email addresses in analytics
- Hash identifiers in logs
- Separate PII from usage data

### Access Controls
- Role-based access (admin, user)
- API key rotation
- Audit logging for all data access

## Data Processing Agreement (DPA)

### Required with Processors
Must have DPAs with:
1. **Google Cloud** (Gemini API, Gmail API)
2. **Cloudflare** (Workers, D1, KV, R2)
3. **Any other third-party services**

### DPA Contents
- Data processing instructions
- Security measures
- Sub-processor list
- Data breach notification procedures
- Audit rights

## Data Breach Notification (Article 33-34)

### Timeline
- **72 hours**: Notify supervisory authority
- **Without undue delay**: Notify affected users

### Breach Response Plan
```
1. Detect and assess breach
2. Contain breach
3. Document breach details
4. Notify authority within 72h
5. Notify affected users
6. Implement remediation
7. Review and update measures
```

## Data Residency

### EU Data Residency Options
- **Google Cloud**: EU regions available
- **Cloudflare**: EU data centers
- **Implication**: Can guarantee EU data processing

### Cross-Border Transfers
- Standard Contractual Clauses (SCCs) with Google
- Cloudflare Data Processing Addendum
- Adequacy decisions for approved countries

## User Rights Implementation

### Self-Service Features
1. **Access**: "Download my data" button
2. **Rectification**: Edit profile, correct AI insights
3. **Erasure**: "Delete my account" with confirmation
4. **Portability**: Export in multiple formats
5. **Objection**: Opt-out of AI processing, analytics

### UI Elements Required
- Privacy settings page
- Consent management
- Data usage dashboard
- Export/download buttons
- Deletion confirmation flows

## Compliance Checklist

### Pre-Launch
- [ ] Privacy policy drafted
- [ ] Cookie consent implemented
- [ ] DPA signed with all processors
- [ ] Security measures documented
- [ ] Data retention policy defined
- [ ] User rights features built
- [ ] Breach response plan created
- [ ] Privacy impact assessment completed

### Ongoing
- [ ] Regular data audits
- [ ] Processor compliance reviews
- [ ] Security updates
- [ ] User request handling procedures
- [ ] Staff training on GDPR

## Penalties
**Non-compliance fines**:
- Up to €20 million or 4% of global annual turnover (whichever is higher)
- Lower tier: Up to €10 million or 2% for lesser violations

## Sources
- GDPR Text: gdpr-info.eu
- Google Cloud GDPR: cloud.google.com/privacy/gdpr
- Cloudflare DPA: cloudflare.com/trust-hub

## Related Documents
- `data-residency-options.md`: Cloud region specifics
- `byoc-architecture.md`: Bring Your Own Cloud patterns
- `encryption-requirements.md`: Technical implementation
