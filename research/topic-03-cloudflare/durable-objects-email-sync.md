# Cloudflare Durable Objects for Real-Time Email Sync

## Overview
Cloudflare Durable Objects provide a building block for stateful applications and distributed systems, ideal for real-time email synchronization in web email clients.

## What are Durable Objects?

Durable Objects enable stateful serverless applications by providing:
- **In-memory state persistence** across requests
- **Coordination among multiple clients** without external databases
- **Real-time collaboration** capabilities
- **SQLite-backed storage** (now available on Workers Free plan)

## Use Cases for Email Sync

### 1. Real-Time Email Notifications
```
User Client (WebSocket) <-> Durable Object <-> Email Provider API
                                      |
                                      v
                            Persistent State Store
```

- Maintain WebSocket connections to email providers
- Push real-time updates to multiple connected clients
- Handle connection state across devices

### 2. Collaborative Email Drafting
- Multiple users editing same draft simultaneously
- Real-time cursor position and selection sync
- Conflict resolution for concurrent edits

### 3. Email Thread Coordination
- Manage read/unread state across devices
- Synchronize folder operations (move, archive, delete)
- Coordinate search index updates

### 4. Rate Limiting & Throttling
- Global rate limit state across all workers
- Prevent duplicate sync operations
- Queue management for bulk operations

## Key Features for Email Applications

### In-Memory State
- Fast access to frequently used data
- Session management across requests
- Real-time counters and gauges

### SQLite Backend (New in 2025)
- **Free tier availability**: SQLite-backed Durable Objects on Workers Free plan
- Relational data storage for email metadata
- ACID transactions for email operations
- Query email indexes with SQL

### WebSocket Hibernation
- Support for long-lived WebSocket connections
- Hibernate when inactive, resume on new activity
- Cost-effective real-time sync

## Architecture Pattern: Email Sync Coordination

```
┌─────────────────┐
│   Web Client    │
│  (SvelteKit)    │
└────────┬────────┘
         │ WebSocket
         ▼
┌─────────────────┐     ┌─────────────────┐
│  Durable Object │────▶│  Email Provider │
│   (Coordinator) │     │    (IMAP/API)   │
└────────┬────────┘     └─────────────────┘
         │
         ▼
┌─────────────────┐
│   SQLite Store  │
│ (Sync State)    │
└─────────────────┘
```

## Pricing (2025)

### Workers Free Plan
- **Durable Objects**: Available with SQLite backend
- **WebSocket connections**: Included in free tier
- **Storage**: SQLite-backed storage included

### Workers Paid Plan
- **Minimum charge**: $5 USD per month
- **Includes**: Workers, Pages Functions, KV, Hyperdrive, Durable Objects
- **Storage billing**: Per-GB for SQLite storage
- **Request billing**: Per million requests

## Best Practices for Email Sync

### 1. Object ID Strategy
```javascript
// Use user ID + provider combo as namespace
const id = env.EMAIL_SYNC.idFromName(`${userId}:${provider}:${mailbox}`);
```

### 2. State Management
- Keep hot data in memory
- Persist to SQLite periodically
- Handle hibernation gracefully

### 3. Error Handling
- Implement retry logic for provider failures
- Queue failed operations
- Maintain sync state consistency

### 4. Scaling Considerations
- One Durable Object per user mailbox
- Horizontal scaling across namespaces
- Sharding for high-volume users

## Integration with SvelteKit

```typescript
// In SvelteKit server hook
export const handle: Handle = async ({ event, resolve }) => {
  const syncDO = event.platform.env.EMAIL_SYNC.get(
    event.platform.env.EMAIL_SYNC.idFromName(userId)
  );
  
  // Pass DO reference to routes
  event.locals.emailSync = syncDO;
  
  return resolve(event);
};
```

## Limitations & Considerations

1. **Cold start latency**: ~50-100ms for object activation
2. **Single-threaded**: Each DO processes requests sequentially
3. **Memory limits**: Check current Cloudflare limits
4. **Location**: Objects run in specific data centers

## Source
- **URL**: https://developers.cloudflare.com/durable-objects/
- **Authority**: Tier 1 (Official Cloudflare Documentation)
- **Last Updated**: 2025
