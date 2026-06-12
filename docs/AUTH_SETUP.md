# Mysa Mail Auth Setup

This app supports two local modes:

1. **Demo Mode** — mock user + mock/sample data for UI/product review.
2. **Microsoft Mode** — real MSAL login against an Azure App Registration.

## Fastest Local Review Path

Open the app and click **Continue in Demo Mode** on `/login`, or open:

```txt
http://localhost:5173/launch?demo=true
```

Demo mode persists `localStorage.demo_mode=true`, so app routes keep working until you clear local storage or sign out.

## Real Microsoft Sign-In Requirements

The frontend uses MSAL.js and reads public config from `web/.env.local`:

```env
PUBLIC_AZURE_CLIENT_ID=...
PUBLIC_AZURE_TENANT_ID=...
PUBLIC_REDIRECT_URI=http://localhost:5173
PUBLIC_API_URL=http://localhost:8001
```

Azure App Registration must match the browser origin exactly. `localhost` and `127.0.0.1` are **not** the same redirect URI to Azure. Tiny detail, maximum pain. Very OAuth.

Recommended local URL:

```txt
http://localhost:5173
```

If you prefer `127.0.0.1`, add this redirect URI to Azure too:

```txt
http://127.0.0.1:5173
```

## Azure Portal Checklist

In Azure Portal → Microsoft Entra ID → App registrations → your app:

### Authentication

Add a **Single-page application (SPA)** platform with redirect URI:

```txt
http://localhost:5173
```

Optional additional local URI:

```txt
http://127.0.0.1:5173
```

For local SPA/MSAL auth, also ensure public client flows are allowed if using flows that require it.

### API Permissions

Add delegated Microsoft Graph permissions:

```txt
User.Read
Mail.Read
Mail.ReadWrite
offline_access
```

Grant admin consent if your tenant requires it.

## Backend Bridge Still Needed

Frontend MSAL can authenticate the browser and obtain a Graph access token. For the full product to use the Python backend against Graph consistently, we still need to finish the session/account bridge:

1. frontend obtains Microsoft access token via MSAL
2. frontend sends token/account metadata to backend account endpoint
3. backend stores or validates account/session state
4. API client sends app auth/session token on future requests
5. Graph-backed routes use backend account credentials or delegated token flow

Right now, demo mode is the reliable review path. Real MSAL login is wired on the frontend after `web/src/lib/auth/index.ts` was connected to `msal.ts`, but production-grade backend session handling is still a follow-up integration task.

## Common Failure Modes

### `Sign in was cancelled or failed`

Likely causes:

- popup blocked or closed
- Azure redirect URI mismatch
- client ID/tenant mismatch
- app registration missing SPA platform
- user/tenant consent missing

### Console says `No active account`

That means the app route is protected and no MSAL account or demo user is active. Either:

- sign in successfully with Microsoft, or
- use Demo Mode for review.

### Browser at `127.0.0.1:5173` while redirect URI says `localhost:5173`

Use:

```txt
http://localhost:5173
```

or register both URIs in Azure.
