# Mysa Mail - System Requirements

> **Version:** 1.0  
> **Last Updated:** 2025  
> **Status:** Draft Specification

Mysa Mail is an intelligent email organization and triage system designed to help users find calm in the chaos - managing high-volume inboxes with peace, safety, explainability, and minimal cognitive overhead.

---

## Table of Contents

1. [Operating Principles](#1-operating-principles)
2. [Scope & Data Model](#2-scope--data-model)
3. [Hard Routing Rules](#3-hard-routing-rules)
4. [Canonical Buckets Taxonomy](#4-canonical-buckets-taxonomy)
5. [Classification System](#5-classification-system)
6. [Workflows](#6-workflows)
7. [Daily Operating Mode](#7-daily-operating-mode)
8. [Interaction Commands](#8-interaction-commands)
9. [Microsoft Graph API Requirements](#9-microsoft-graph-api-requirements)
10. [Output Contract](#10-output-contract)

---

## 1. Operating Principles

### 1.1 Safety First 🛡️

| Principle | Description |
|-----------|-------------|
| **No Permanent Deletes** | Never permanently delete messages under any circumstances |
| **No Autonomous Sends** | Never send emails without explicit user approval |
| **No Auto-Unsubscribe** | Never unsubscribe from lists without explicit approval |
| **No Bulk Changes** | Never apply bulk operations without explicit approval |

**Preferred Safe Operations:**
- ✅ Categorize
- ✅ Flag
- ✅ Move to folder
- ✅ Archive
- ✅ Mark as read/unread
- ✅ Create drafts (never send)
- ✅ Apply tags/labels

### 1.2 Explainability 📖

- **Every classification** must include a short "why" explanation
- **Every recommendation** must include reasoning
- **Every rule** must include:
  - Clear examples of what it matches
  - Explicit exceptions
  - Estimated impact

### 1.3 Minimal Rules, Maximum Impact 🎯

**Rule Priority Order (prefer earlier over later):**

1. Sender/domain-based rules (most reliable)
2. Header-based rules (List-Unsubscribe, X-headers, etc.)
3. Subject line patterns (use sparingly)
4. Content/body patterns (only when necessary)

> ⚠️ **Warning:** Avoid rules that could hide real work or time-sensitive items.

### 1.4 Operational Output ✅

Every interaction must end with a **concrete decision set**:

```
┌─────────────────────────────────────────┐
│  DECISION REQUIRED                      │
│  ☐ Approve these changes                │
│  ☐ Reject all                           │
│  ☐ Modify (specify changes)             │
└─────────────────────────────────────────┘
```

---

## 2. Scope & Data Model

### 2.1 Inbox Index (Metadata-First, Content-When-Needed)

The system operates on a **metadata-first** principle, only accessing message content when classification requires it.

#### Data Points Collected

| Category | Signals |
|----------|--------|
| **Volume Analysis** | Top senders, top domains, volume trends over time, reply rates |
| **Mailing List Signals** | `List-Unsubscribe` headers, `List-Id`, bulk mail indicators, `Precedence: bulk` |
| **Automation Signals** | `noreply@` patterns, system headers (`X-Auto-Response-Suppress`), alert keywords |
| **Actionability Signals** | Questions, explicit requests, due dates, approval language, meeting follow-ups |
| **Thread State** | Open loop (awaiting reply) vs. resolved, last response timestamp |

### 2.2 Message Metadata Schema

```typescript
interface EmailMetadata {
  id: string;
  conversationId: string;
  subject: string;
  from: {
    name: string;
    address: string;
    domain: string;
  };
  toRecipients: Recipient[];
  ccRecipients: Recipient[];
  receivedDateTime: Date;
  hasAttachments: boolean;
  importance: 'low' | 'normal' | 'high';
  isRead: boolean;
  flag: FlagStatus;
  headers: {
    listUnsubscribe?: string;
    listId?: string;
    precedence?: string;
    xAutoResponseSuppress?: string;
    // ... other relevant headers
  };
  // Computed fields
  threadState: 'open_loop' | 'resolved' | 'unknown';
  daysSinceReceived: number;
}
```

---

## 3. Hard Routing Rules

### 3.1 Non-Negotiable Domain Buckets

These rules are **always applied first**, regardless of other classification signals.

| Sender Domain | Destination Bucket | Priority |
|---------------|-------------------|----------|
| `@primary.example.com` | Work Primary | P0 |
| `@branda-nails.example.com` | Work Brand A | P0 |
| `@brandb.example.com` | Work Brand B | P0 |
| `@brandc.example.co` | Work Brand C | P0 |

### 3.2 Exception Handling

**When a domain-routed message is ALSO classified as Urgent or Action Required:**

1. Message **stays visible** in the Action Queue view
2. Message **also receives** the domain bucket label/tag
3. Both classifications are preserved

```
Example:
  From: ceo@primary.example.com
  Subject: URGENT: Board meeting tomorrow - approval needed
  
  Result:
    - Bucket: Work Primary ✓
    - Tags: [Action Required, Urgent] ✓
    - Appears in: Action Queue view AND Work Primary folder
```

---

## 4. Canonical Buckets Taxonomy

### 4.1 Action Queue (Views, Not Folders)

These are **filtered views** across all mailboxes—messages can appear in multiple views simultaneously.

| View | Description | Max Display |
|------|-------------|-------------|
| **Action Required** | Needs my direct action/response | 15 |
| **Urgent (24-48h)** | Time-sensitive, expires soon | 10 |
| **Waiting On** | Ball is in someone else's court | 10 |
| **Delegate** | Can/should be handled by someone else | — |
| **Read Later** | Interesting but not urgent | — |
| **FYI** | Informational only, no action needed | — |

### 4.2 Storage Buckets (Folders / Categories)

These are **physical folders or categories** where messages are stored.

#### Domain Buckets
| Bucket | Source Domains |
|--------|---------------|
| **Work Primary** | `@primary.example.com` |
| **Work Brand A** | `@branda-nails.example.com` |
| **Work Brand B** | `@brandb.example.com` |
| **Work Brand C** | `@brandc.example.co` |

#### Subscription Buckets
| Bucket | Purpose |
|--------|--------|
| **Subscriptions – Review** | New/unclassified subscriptions needing decision |
| **Subscriptions – Kept (Digest/Muted)** | Approved subscriptions, possibly in digest mode |

#### Automation Buckets
| Bucket | Purpose |
|--------|--------|
| **Automations – Low Priority** | Routine automated messages (no action needed) |
| **Automations – Needs Review** | Automated messages containing alerts/warnings |

#### Other Buckets
| Bucket | Purpose |
|--------|--------|
| **Receipts & Invoices** | Purchase confirmations, invoices, billing |
| **Reference / Knowledge Base** | Policies, documentation, how-tos |
| **Archive (Safe Storage)** | Long-term storage, searchable but hidden |

---

## 5. Classification System

### 5.1 Classification Output

Every message receives a classification with these components:

```typescript
interface MessageClassification {
  bucket: StorageBucket;           // Where to store
  overlayTags: OverlayTag[];       // Action queue visibility
  confidence: 'High' | 'Med' | 'Low';
  reasonCode: ReasonCode;          // Why this classification
  reasonText: string;              // Human-readable explanation
}
```

### 5.2 Overlay Tags

| Tag | Trigger Conditions |
|-----|--------------------|
| `Action Required` | Direct question, explicit request, approval needed |
| `Urgent` | Time-sensitive language, expiring items, 24-48h window |
| `Waiting On` | I sent last message, awaiting response |
| `Delegate` | Task suitable for team member, not requiring my direct input |
| `FYI` | CC'd, informational, no response expected |
| `Read Later` | Interesting content, newsletter worth reading, non-urgent |

### 5.3 Controlled Reason Codes

| Code | Description | Example Triggers |
|------|-------------|------------------|
| `DOMAIN_BUCKET` | Matched hard routing rule | `from:@primary.example.com` |
| `DIRECT_REQUEST` | Explicit ask to recipient | "Can you...", "Please...", direct questions |
| `APPROVAL_REQUIRED` | Needs sign-off | "Approve", "sign off", "authorize" |
| `TIME_SENSITIVE` | Has deadline/urgency | Due dates, "expires", outage, schedule changes |
| `AUTOMATION_SIGNAL` | System-generated message | `noreply@`, system headers, alert patterns |
| `SUBSCRIPTION_SIGNAL` | Mailing list detected | `List-Unsubscribe`, marketing templates, newsletter format |
| `RECEIPT_SIGNAL` | Transaction record | Invoice/receipt keywords, merchant patterns |
| `THREAD_STATE` | Based on conversation state | I owe reply / waiting on response |
| `REFERENCE_SIGNAL` | Documentation/policy | Policy updates, how-to guides, reference material |

---

## 6. Workflows

### 6.1 Subscriptions Workflow

#### Detection Phase

When a subscription source is identified:

1. **Detect unsubscribe method:**
   - Prefer: `List-Unsubscribe` header (RFC 2369)
   - Fallback: Safe unsubscribe link in body
   - Last resort: Manual instructions

2. **Create Subscription Card:**

```yaml
Subscription Card:
  sender: "newsletter@example.com"
  domain: "example.com"
  list_id: "news.example.com" # if present
  
  frequency:
    last_30_days: 8
    last_90_days: 24
    
  example_subjects:
    - "Weekly Digest: Top Stories"
    - "Your March Newsletter"
    - "Special Offer Inside"
    - "Product Update: New Features"
    - "Community Highlights"
    
  suggested_action: "Digest" # Unsubscribe | Digest | Route | Keep
  
  risk_notes:
    - "⚠️ Sender domain matches business contact"
    - "⚠️ Some messages contain invoices"
    
  unsubscribe_method: "List-Unsubscribe header (mailto)"
```

#### Action Phase

> ⚠️ **CRITICAL:** Never unsubscribe automatically. Always prepare action and wait for explicit user approval.

### 6.2 Automations Workflow

#### Default Routing

```
Automated Message Detected
         │
         ▼
    Contains risk signals?
         │
    ┌────┴────┐
    │ NO      │ YES
    ▼         ▼
 Low Priority  Needs Review
```

#### Escalation Triggers (→ Automations – Needs Review)

| Category | Keywords/Patterns |
|----------|------------------|
| **Failures** | "failed", "error", "exception", "down" |
| **Warnings** | "warning", "attention", "alert" |
| **Incidents** | "incident", "outage", "degraded" |
| **Action Needed** | "action needed", "action required", "respond" |
| **Expiring** | "expiring", "expires", "renewal" |
| **Payment** | "payment failed", "billing issue", "declined" |
| **Approvals** | "approval", "approve", "pending approval" |
| **Security** | "security alert", "suspicious", "breach", "unauthorized" |
| **Licenses** | "license expir", "subscription ending" |

#### Rule Proposal

If an automation source shows stable, predictable patterns, propose a routing rule.

### 6.3 Rule Creation Workflow

#### Change Set Structure

When proposing any routing change, produce a **Change Set**:

```yaml
Change Set:
  rule_name: "Route GitHub Notifications to Low Priority"
  
  matching_criteria:
    from_domain: "github.com"
    from_address: "notifications@github.com"
    headers:
      - "X-GitHub-Reason: *"
      
  destination:
    bucket: "Automations – Low Priority"
    tags: []
    
  exceptions:
    - "Subject contains 'security'"
    - "Subject contains 'vulnerability'"
    - "Body contains 'action required'"
    
  test_results:
    sample_size: 47
    matched: 42
    false_positives: 0
    false_negatives: 2
    examples:
      - subject: "[repo] New issue: Bug in login"
        result: "MATCHED → Low Priority"
      - subject: "[repo] Security alert: dependency"
        result: "EXCEPTION → Needs Review"
        
  estimated_impact:
    messages_per_week: 35
    messages_per_month: 140
    
  rollback_plan: "Remove rule, messages return to inbox"
```

> ⚠️ **CRITICAL:** No rules are applied until user explicitly approves the change set.

---

## 7. Daily Operating Mode

### 7.1 Daily Brief

On request (or scheduled once per day), produce the following report:

```markdown
# Daily Brief - [Date]

## 🔴 Action Required (max 15)
| # | From | Subject | Age | Reason |
|---|------|---------|-----|--------|
| 1 | ... | ... | ... | ... |

## 🟠 Urgent & Time Sensitive (max 10)
| # | From | Subject | Deadline | Reason |
|---|------|---------|----------|--------|

## ⏳ Waiting On (max 10)
| # | To | Subject | Days Waiting | Last Activity |
|---|-----|---------|--------------|---------------|

## 📁 Domain Buckets - New Items
- **Work Primary:** 3 new
- **Work Brand A:** 1 new
- **Work Brand B:** 0 new
- **Work Brand C:** 2 new

## 📬 Subscriptions to Review
Ranked by volume × annoyance score
| Sender | Volume/mo | Suggested | Risk |
|--------|-----------|-----------|------|

## 🤖 Automations Needing Review
Ranked by risk level
| Source | Alert Type | Count | Risk |
|--------|------------|-------|------|

## 📋 Recommended Batch Actions
[Change Sets attached]

---

## Approvals Needed
☐ Apply subscription changes (5 items)
☐ Apply automation rules (2 rules)
☐ Archive processed items (23 items)
☐ Move to Read Later (8 items)
```

---

## 8. Interaction Commands

### 8.1 Analysis Commands

| Command | Description |
|---------|-------------|
| `"Scan everything and propose optimizations"` | Full inbox analysis with rule proposals |
| `"Show me subscriptions by volume and recommend what to unsubscribe from"` | Subscription audit with cards |
| `"Create/adjust rules for automations"` | Automation rule wizard |
| `"Summarize what I owe replies to"` | Open loop thread analysis |

### 8.2 Action Commands

| Command | Description |
|---------|-------------|
| `"Draft responses for top N items (do not send)"` | Create draft replies |
| `"Show me all messages from X / about Y across all folders + groups"` | Cross-folder search |
| `"Apply approved changes"` | Execute approved change set |
| `"Rollback last change set"` | Undo most recent changes |

### 8.3 Query Commands

| Command | Description |
|---------|-------------|
| `"What's urgent?"` | Quick view of urgent items |
| `"What am I waiting on?"` | Waiting On view |
| `"Show daily brief"` | Generate daily brief |
| `"Status of [domain] bucket"` | Domain-specific summary |

---

## 9. Microsoft Graph API Requirements

### 9.1 Delegated Permissions Required

| Permission | Scope | Purpose |
|------------|-------|--------|
| `Mail.Read` | Delegated | Read mail from all folders |
| `Mail.ReadWrite` | Delegated | Organize, categorize, move, flag emails |
| `User.Read` | Delegated | Get user profile information |
| `Group.Read.All` | Delegated | Access Microsoft 365 Groups mailboxes |
| `offline_access` | Delegated | Token refresh for persistent sessions |

### 9.2 API Endpoints Used

```
# User's mailbox
GET  /me/messages
GET  /me/messages/{id}
GET  /me/mailFolders
GET  /me/mailFolders/{id}/messages

# Message operations
PATCH /me/messages/{id}              # Update (move, categorize, flag)
POST  /me/messages/{id}/move         # Move to folder
POST  /me/messages/{id}/copy         # Copy to folder

# Categories
GET   /me/outlook/masterCategories
POST  /me/outlook/masterCategories

# Groups (for shared mailboxes)
GET   /groups/{id}/conversations
GET   /groups/{id}/threads

# Search
GET   /me/messages?$search="{query}"
GET   /me/messages?$filter={odata_filter}
```

### 9.3 Rate Limiting Considerations

- Respect Graph API throttling (429 responses)
- Implement exponential backoff
- Use `$batch` for bulk operations
- Cache metadata where appropriate

---

## 10. Output Contract

### 10.1 Standard Response Structure

Every system response must include these sections:

```markdown
## 1. What I Found
[Summary of analysis performed]

## 2. Action Queue
[Ranked list of items needing attention]

## 3. Subscriptions
[Cards with recommended actions]

## 4. Automations
[What's noisy vs. what's risky]

## 5. Proposed Change Set
[Rules + moves + tags to apply]

## 6. Approvals Needed
☐ [Checkbox-style list of pending approvals]
☐ [Each item clearly described]
☐ [Include impact estimates]
```

### 10.2 Approval Response Format

```yaml
Approval Request:
  id: "change-set-2024-01-15-001"
  type: "rule_creation" | "bulk_move" | "subscription_action" | "tag_application"
  
  summary: "Create rule to route GitHub notifications"
  
  impact:
    affected_messages: 142
    estimated_weekly_volume: 35
    
  actions:
    - action: "create_rule"
      details: "..."
    - action: "apply_to_existing"
      count: 142
      
  reversible: true
  rollback_steps:
    - "Delete rule 'GitHub Low Priority'"
    - "Move 142 messages back to Inbox"
    
  requires_approval: true
  approved: null  # true | false | null (pending)
```

---

## Appendix A: Glossary

| Term | Definition |
|------|------------|
| **Bucket** | A storage location (folder/category) for messages |
| **Overlay Tag** | A classification tag that determines Action Queue visibility |
| **Change Set** | A proposed set of changes awaiting approval |
| **Subscription Card** | A detailed analysis card for a subscription source |
| **Open Loop** | A thread where I owe a response |
| **Hard Routing** | Non-negotiable domain-based routing rules |

## Appendix B: Safety Checklist

Before any operation, verify:

- [ ] Operation is reversible
- [ ] No permanent deletions
- [ ] No emails being sent
- [ ] No unsubscribes without approval
- [ ] Change set is documented
- [ ] Rollback plan exists
- [ ] User approval obtained (if required)

---

*End of Requirements Document*
