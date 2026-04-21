#!/bin/bash
# Run this AFTER signing in via browser to verify auth is working

echo "============================================="
echo "  MYSA MAIL - POST-AUTH VERIFICATION"
echo "============================================="
echo ""

# Get token from browser (Tyler will need to paste this)
echo "📋 INSTRUCTIONS:"
echo "1. Open browser DevTools (F12)"
echo "2. Go to Application tab > Session Storage"
echo "3. Find the msal.*.idtoken or accessToken key"
echo "4. Copy the token value"
echo ""
read -p "Paste your access token here: " TOKEN

if [ -z "$TOKEN" ]; then
    echo "❌ No token provided"
    exit 1
fi

echo ""
echo "Testing API endpoints with your token..."
echo ""

echo "=== /api/v1/brief/today ==="
curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8001/api/v1/brief/today | python3 -c "
import json, sys
try:
    data = json.load(sys.stdin)
    if 'detail' in data:
        print(f'❌ Error: {data[\"detail\"]}')
    else:
        print(f'✅ Success!')
        print(f'   Date: {data.get(\"date\", \"N/A\")}')
        print(f'   Urgent: {len(data.get(\"urgent\", []))} messages')
        print(f'   Action Required: {len(data.get(\"actionRequired\", []))} messages')
        print(f'   Total Unread: {data.get(\"totalUnread\", 0)}')
except:
    print('❌ Failed to parse response')
"

echo ""
echo "=== /api/v1/brief/buckets ==="
curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8001/api/v1/brief/buckets | python3 -c "
import json, sys
try:
    data = json.load(sys.stdin)
    if 'detail' in data:
        print(f'❌ Error: {data[\"detail\"]}')
    elif isinstance(data, list):
        print(f'✅ Success! {len(data)} buckets found:')
        for b in data[:5]:
            print(f'   - {b.get(\"bucket\", \"?\")}: {b.get(\"totalCount\", 0)} total, {b.get(\"unreadCount\", 0)} unread')
except:
    print('❌ Failed to parse response')
"

echo ""
echo "=== /api/v1/brief/urgent ==="
curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8001/api/v1/brief/urgent | python3 -c "
import json, sys
try:
    data = json.load(sys.stdin)
    if 'detail' in data:
        print(f'❌ Error: {data[\"detail\"]}')
    elif isinstance(data, list):
        print(f'✅ Success! {len(data)} urgent messages')
        for m in data[:3]:
            print(f'   - {m.get(\"subject\", \"No subject\")[:50]}...')
except:
    print('❌ Failed to parse response')
"

echo ""
echo "============================================="
echo "  VERIFICATION COMPLETE"
echo "============================================="
