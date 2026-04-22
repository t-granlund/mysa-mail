# Cloudflare Storage Patterns for Email Clients

## Overview
Cloudflare offers three storage solutions for different email data types: KV for caching, D1 for structured data, and R2 for object storage.

## KV (Key-Value) - Fast Edge Caching

### Use Cases for Email
1. **Session Management**
   ```
   Key: session:{token}
   Value: {userId, expires, permissions}
   TTL: 24 hours
   ```

2. **Search Results Cache**
   ```
   Key: search:{userId}:{query_hash}
   Value: {messageIds, timestamp}
   TTL: 5 minutes
   ```

3. **User Preferences**
   ```
   Key: prefs:{userId}
   Value: {theme, density, notifications}
   TTL: No expiration
   ```

4. **Rate Limiting**
   ```
   Key: rate:{userId}:{action}
   Value: {count, window_start}
   TTL: 1 hour
   ```

### Best Practices
- Use consistent key naming with prefixes
- Set appropriate TTLs
- Cache invalidation strategy
- Handle KV eventual consistency

### Pricing
- Free: 100k reads/day, 1k writes/day
- Paid: 10M reads included

## D1 (SQLite) - Structured Data

### Schema for Email Metadata
```sql
-- Users table
CREATE TABLE users (
  id TEXT PRIMARY KEY,
  email TEXT UNIQUE NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  last_sync DATETIME
);

-- Messages table
CREATE TABLE messages (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  thread_id TEXT,
  gmail_id TEXT UNIQUE,
  subject TEXT,
  from_email TEXT,
  received_at DATETIME,
  snippet TEXT,
  labels TEXT, -- JSON array
  has_attachments BOOLEAN DEFAULT FALSE,
  FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Threads table
CREATE TABLE threads (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  gmail_thread_id TEXT UNIQUE,
  subject TEXT,
  last_message_at DATETIME,
  message_count INTEGER DEFAULT 0
);

-- Search index (FTS)
CREATE VIRTUAL TABLE message_search USING fts5(
  subject,
  snippet,
  content='messages',
  content_rowid='id'
);
```

### Query Patterns
```sql
-- Get inbox with pagination
SELECT * FROM messages 
WHERE user_id = ? AND labels LIKE '%INBOX%'
ORDER BY received_at DESC
LIMIT ? OFFSET ?;

-- Search messages
SELECT m.* FROM messages m
JOIN message_search ms ON m.id = ms.rowid
WHERE ms MATCH ? AND m.user_id = ?
ORDER BY m.received_at DESC;

-- Get thread with messages
SELECT * FROM messages 
WHERE thread_id = ?
ORDER BY received_at ASC;
```

### Pricing
- Free: 5M rows read/day, 100k writes/day
- Paid: 25B rows/month, 50M writes/month

## R2 (Object Storage) - Attachments & Exports

### Use Cases
1. **Email Attachments**
   ```
   Path: attachments/{userId}/{messageId}/{filename}
   Metadata: content-type, size, original-name
   ```

2. **User Data Exports** (GDPR)
   ```
   Path: exports/{userId}/{timestamp}/mbox-export.zip
   ```

3. **Temporary Files**
   ```
   Path: temp/{userId}/{uuid}
   Auto-delete after 24 hours
   ```

### Upload Pattern
```typescript
// From Cloudflare Worker
const uploadAttachment = async (
  userId: string,
  messageId: string,
  file: File
) => {
  const key = `attachments/${userId}/${messageId}/${file.name}`;
  
  await env.R2_BUCKET.put(key, file.stream(), {
    metadata: {
      contentType: file.type,
      size: file.size,
      uploadedAt: new Date().toISOString()
    }
  });
  
  return key;
};
```

### Pricing
- Storage: $0.015/GB
- **Egress: FREE** (major advantage over AWS S3)
- Class B operations: $0.0045 per 10k

## Integration Pattern: Email Data Flow

```
New Email Arrives
       │
       ▼
┌──────────────┐
│ Durable Obj  │── WebSocket push to clients
└──────┬───────┘
       │
       ▼
┌──────────────┐    ┌──────────────┐
│ D1 (Metadata) │───▶│ KV (Cache)   │
│ - Message     │    │ - Search idx │
│ - Thread      │    │ - User prefs │
│ - Labels      │    │ - Session    │
└──────────────┘    └──────────────┘
       │
       ▼ (if attachments)
┌──────────────┐
│ R2 (Files)   │
│ - Attachments│
│ - Images     │
└──────────────┘
```

## Performance Guidelines

### KV
- **Reads**: < 50ms globally
- **Writes**: May take seconds to propagate
- **Use for**: Read-heavy, eventually consistent data

### D1
- **Queries**: ~50-200ms at edge
- **Writes**: ACID transactions
- **Use for**: Structured data requiring consistency

### R2
- **Uploads**: Direct to storage
- **Downloads**: Through Cloudflare CDN
- **Use for**: Large files, archival data

## Migration from Existing Storage

### From Local/PostgreSQL to D1
```bash
# 1. Export existing data
pg_dump --data-only > export.sql

# 2. Transform to SQLite compatible
# 3. Import to D1
wrangler d1 execute DB --file=./import.sql
```

### From S3 to R2
```bash
# Use rclone for bulk migration
rclone copy s3:bucket r2:bucket
```

## Security Considerations

### KV
- Keys can be guessed → use unguessable tokens
- No encryption at rest (user data only)
- Use short TTLs for sensitive data

### D1
- Encrypted at rest by Cloudflare
- Use parameterized queries (SQL injection prevention)
- Row-level security via application logic

### R2
- Encrypted at rest (AES-256)
- Signed URLs for temporary access
- CORS policies for browser access

## Source
- **URL**: https://developers.cloudflare.com/
- **Authority**: Tier 1 (Official Documentation)
- **Last Updated**: 2025
