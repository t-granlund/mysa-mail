#!/usr/bin/env python3
"""Quick auth flow script that properly caches tokens."""
from pathlib import Path
import msal
import os
import sys

# Load env from project root
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / '.env')

cache_path = Path.home() / '.mysa_mail' / 'token_cache.json'
cache_path.parent.mkdir(parents=True, exist_ok=True)

cache = msal.SerializableTokenCache()
if cache_path.exists():
    cache.deserialize(cache_path.read_text())

app = msal.PublicClientApplication(
    client_id=os.getenv('AZURE_CLIENT_ID'),
    authority=f"https://login.microsoftonline.com/{os.getenv('AZURE_TENANT_ID')}",
    token_cache=cache
)

accounts = app.get_accounts()
if accounts:
    result = app.acquire_token_silent(
        scopes=['Mail.Read', 'Mail.ReadWrite', 'User.Read'],
        account=accounts[0]
    )
    if result and 'access_token' in result:
        print('✅ Already authenticated!')
        print(f"Account: {accounts[0].get('username')}")
        sys.exit(0)

print('Need new authentication. Starting device code flow...')
sys.stdout.flush()

flow = app.initiate_device_flow(scopes=['Mail.Read', 'Mail.ReadWrite', 'User.Read'])
if 'error' in flow:
    print(f"❌ Error: {flow}")
    sys.exit(1)

print(f"\n{'='*60}")
print(flow.get('message'))
print(f"{'='*60}\n")
sys.stdout.flush()

print('Waiting for you to authenticate in browser...')
sys.stdout.flush()

result = app.acquire_token_by_device_flow(flow)
if 'access_token' in result:
    cache_path.write_text(cache.serialize())
    cache_path.chmod(0o600)
    print('\n✅ Authentication successful! Token cached.')
    print(f'Token saved to: {cache_path}')
else:
    print(f"❌ Failed: {result.get('error_description', result)}")
