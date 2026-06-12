# Gmail API Integration Patterns (2026)

## Overview
The Gmail API provides comprehensive access to Gmail mailbox data including threads, messages, labels, drafts, and settings. This document covers integration patterns for web email clients.

## API Endpoints

### Service: gmail.googleapis.com
- **Base URL**: `https://gmail.googleapis.com`
- **Discovery Document**: `https://gmail.googleapis.com/$discovery/rest?version=v1`

## Core Resources

### 1. Users Profile
```
GET /gmail/v1/users/{userId}/profile
```
**Key Capabilities**:
- Get current user's Gmail profile
- Retrieve email address, messagesTotal, threadsTotal
- Check historyId for sync state

### 2. Messages
```
GET /gmail/v1/users/{userId}/messages
GET /gmail/v1/users/{userId}/messages/{id}
POST /gmail/v1/users/{userId}/messages/send
DELETE /gmail/v1/users/{userId}/messages/{id}
```
**Key Capabilities**:
- List messages with query filtering
- Get full message content with attachments
- Send messages (including with attachments)
- Batch delete/modify operations
- Move to trash/untrash

**Message Format**:
```json
{
  "id": "message_id",
  "threadId": "thread_id",
  "labelIds": ["INBOX", "UNREAD"],
  "snippet": "Message preview...",
  "historyId": "12345",
  "internalDate": "1234567890000",
  "payload": {
    "partId": "",
    "mimeType": "text/html",
    "filename": "",
    "headers": [...],
    "body": { "data": "base64content" }
  }
}
```

### 3. Threads
```
GET /gmail/v1/users/{userId}/threads
GET /gmail/v1/users/{userId}/threads/{id}
POST /gmail/v1/users/{userId}/threads/{id}/modify
```
**Key Capabilities**:
- List threads in mailbox
- Get thread with all messages
- Modify labels on entire thread
- Trash/untrash entire threads

### 4. Labels
```
GET /gmail/v1/users/{userId}/labels
POST /gmail/v1/users/{userId}/labels
PATCH /gmail/v1/users/{userId}/labels/{id}
DELETE /gmail/v1/users/{userId}/labels/{id}
```
**Standard Labels**:
- `INBOX`, `SENT`, `DRAFT`, `TRASH`, `SPAM`
- `STARRED`, `UNREAD`, `IMPORTANT`
- `CATEGORY_PERSONAL`, `CATEGORY_SOCIAL`, etc.

### 5. Drafts
```
GET /gmail/v1/users/{userId}/drafts
POST /gmail/v1/users/{userId}/drafts
PUT /gmail/v1/users/{userId}/drafts/{id}
POST /gmail/v1/users/{userId}/drafts/send
```
**Key Capabilities**:
- Create, update, delete drafts
- Send existing drafts
- Auto-save functionality

### 6. History (Incremental Sync)
```
GET /gmail/v1/users/{userId}/history
```
**Key Capabilities**:
- Get all changes since specified historyId
- Efficient incremental synchronization
- Track message additions, deletions, label changes

### 7. Attachments
```
GET /gmail/v1/users/{userId}/messages/{messageId}/attachments/{id}
```
**Key Capabilities**:
- Retrieve attachment data (base64 encoded)
- Supports all attachment types
- Size limits apply

### 8. Push Notifications (Watch)
```
POST /gmail/v1/users/{userId}/watch
POST /gmail/v1/users/{userId}/stop
```
**Key Capabilities**:
- Set up Pub/Sub push notifications
- Real-time sync triggers
- Must renew watch every 7 days

## Security Features

### Client-Side Encryption (CSE)
- Create/manage CSE identities
- Upload S/MIME keypairs
- Enable/disable encryption
- Keypair management (create, enable, disable, obliterate)

### Delegates
- Add email delegates
- Manage delegate access
- List existing delegates

## Sync Patterns

### 1. Initial Full Sync
```
1. Get profile to check message count
2. List messages in batches (maxResults: 100)
3. Fetch full message content for each
4. Store in local database
5. Record historyId
```

### 2. Incremental Sync
```
1. Call history.list with startHistoryId
2. Process history records:
   - messagesAdded: new messages
   - messagesDeleted: removed messages
   - labelsAdded/Removed: label changes
3. Update local database
4. Update stored historyId
```

### 3. Real-Time Notifications
```
1. Set up Pub/Sub topic
2. Call users.watch with topic name
3. Handle push notifications via webhook
4. Trigger incremental sync on notification
5. Renew watch before expiration (7 days)
```

## Rate Limits (2026)

### Per-Method Limits
- `get`: 2000 requests per 100 seconds per user
- `list`: 500 requests per 100 seconds per user
- `send`: 100 requests per 100 seconds per user
- `batchModify`: 100 requests per 100 seconds per user

### Best Practices
- Use batch operations when possible
- Implement exponential backoff
- Cache results appropriately
- Use incremental sync over full sync

## Integration with AI Features

### Message Analysis
```python
# Fetch message content
def get_message(service, user_id, msg_id):
    message = service.users().messages().get(
        userId=user_id, 
        id=msg_id,
        format='full'
    ).execute()
    return message

# Extract text for AI processing
def extract_text_from_message(message):
    payload = message['payload']
    return decode_base64_text(payload)

# Send to Gemini for summarization
# Use 1M token context for thread analysis
```

### Smart Actions
- Auto-labeling based on content analysis
- Priority scoring with AI
- Draft suggestions from thread context
- Attachment summarization

## Source
- **URL**: https://developers.google.com/gmail/api/reference/rest
- **Authority**: Tier 1 (Official Google Documentation)
- **Last Updated**: 2026-04-15 UTC
