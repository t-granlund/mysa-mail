# Mysa Mail Web Workspace - Deployment Guide

This guide covers deploying the Mysa Mail Web Workspace frontend application.

## 📋 Prerequisites

- **Node.js** >= 18.0.0
- **npm** >= 9.0.0
- **Backend API** running and accessible (FastAPI backend)
- **Azure AD App Registration** configured with proper redirect URIs

## 🔧 Environment Setup

### 1. Create Production Environment File

Copy `.env.production` and fill in your production values:

```bash
cp .env.production .env.production.local
```

**Required variables:**

| Variable                 | Description                                     | Example                                |
| ------------------------ | ----------------------------------------------- | -------------------------------------- |
| `PUBLIC_AZURE_CLIENT_ID` | Azure AD App Client ID                          | `12345678-1234-1234-1234-123456789abc` |
| `PUBLIC_AZURE_TENANT_ID` | Azure AD Tenant ID                              | `common` or your tenant ID             |
| `PUBLIC_REDIRECT_URI`    | OAuth redirect URI (must match Azure AD config) | `https://your-domain.com`              |
| `PUBLIC_API_URL`         | Backend API base URL                            | `https://api.your-domain.com`          |

### 2. Azure AD Configuration

1. Go to [Azure Portal](https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps)
2. Find your app registration (or create one)
3. Add your production redirect URI under **Authentication** > **Web**
4. Ensure these API permissions are granted:
   - `Microsoft Graph` → `User.Read`
   - `Microsoft Graph` → `Mail.Read`
   - `Microsoft Graph` → `Mail.ReadWrite`

## 🏗️ Build Commands

### Development Build

```bash
npm run dev
```

### Production Build

```bash
# Standard build (uses adapter-auto)
npm run build

# Node.js build (for Docker/self-hosted)
NODE_ENV=production npm run build
```

### Preview Production Build

```bash
npm run preview
```

### Type Check

```bash
npm run check
```

## 🚀 Deployment Options

### Option 1: Docker (Recommended for Self-Hosting)

#### Build the Docker Image

```bash
docker build -t mysa-mail-web .
```

#### Run the Container

```bash
docker run -d \
  --name mysa-mail-web \
  -p 3000:3000 \
  -e PUBLIC_AZURE_CLIENT_ID=your-client-id \
  -e PUBLIC_AZURE_TENANT_ID=your-tenant-id \
  -e PUBLIC_REDIRECT_URI=https://your-domain.com \
  -e PUBLIC_API_URL=https://api.your-domain.com \
  -e ORIGIN=https://your-domain.com \
  mysa-mail-web
```

#### Docker Compose Example

```yaml
version: '3.8'
services:
  web:
    build: .
    ports:
      - '3000:3000'
    environment:
      - PUBLIC_AZURE_CLIENT_ID=${PUBLIC_AZURE_CLIENT_ID}
      - PUBLIC_AZURE_TENANT_ID=${PUBLIC_AZURE_TENANT_ID}
      - PUBLIC_REDIRECT_URI=${PUBLIC_REDIRECT_URI}
      - PUBLIC_API_URL=${PUBLIC_API_URL}
      - ORIGIN=${PUBLIC_REDIRECT_URI}
    restart: unless-stopped
```

---

### Option 2: Vercel (Recommended for Managed Hosting)

1. **Connect Repository**
   - Go to [vercel.com](https://vercel.com)
   - Import your GitHub/GitLab repository

2. **Configure Build Settings**
   - Framework: SvelteKit
   - Build Command: `npm run build`
   - Output Directory: `.svelte-kit` (auto-detected)

3. **Set Environment Variables**
   - Add all `PUBLIC_*` variables in Vercel dashboard
   - Settings → Environment Variables

4. **Deploy**
   - Push to main branch or trigger manual deployment

---

### Option 3: Netlify

1. **Connect Repository**
   - Go to [netlify.com](https://netlify.com)
   - Import your repository

2. **Configure Build Settings**
   - Build command: `npm run build`
   - Publish directory: `build`

3. **Install SvelteKit Adapter**

   ```bash
   npm install @sveltejs/adapter-netlify
   ```

   Update `svelte.config.js` to use `adapter-netlify`.

4. **Set Environment Variables**
   - Site settings → Build & deploy → Environment

---

### Option 4: Node.js Server (PM2)

1. **Build for Production**

   ```bash
   NODE_ENV=production npm run build
   ```

2. **Install PM2**

   ```bash
   npm install -g pm2
   ```

3. **Start with PM2**

   ```bash
   pm2 start build/index.js --name mysa-mail-web
   ```

4. **Configure Nginx Reverse Proxy**

   ```nginx
   server {
       listen 80;
       server_name your-domain.com;

       location / {
           proxy_pass http://localhost:3000;
           proxy_http_version 1.1;
           proxy_set_header Upgrade $http_upgrade;
           proxy_set_header Connection 'upgrade';
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
           proxy_cache_bypass $http_upgrade;
       }
   }
   ```

---

## 🖥️ Backend Deployment Notes

The frontend requires the FastAPI backend to be running. Deploy the backend separately:

### Backend Location

```
../backend/  (relative to web directory)
```

### Backend Requirements

- Python 3.10+
- FastAPI
- Microsoft Graph API access (same Azure AD app or separate)

### CORS Configuration

Ensure the backend allows requests from your frontend domain:

```python
# In backend/main.py or similar
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://your-domain.com",
        "http://localhost:5173",  # for local dev
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 🔒 Security Checklist

- [ ] SSL/TLS certificates configured (HTTPS required for OAuth)
- [ ] Azure AD redirect URIs match exactly
- [ ] API URL uses HTTPS in production
- [ ] CORS properly configured on backend
- [ ] Environment variables not committed to git
- [ ] `.env.production.local` in `.gitignore`

---

## 🔍 Troubleshooting

### OAuth Redirect Issues

- Ensure `PUBLIC_REDIRECT_URI` exactly matches the URI configured in Azure AD
- Check browser console for MSAL errors
- Verify the app is registered as a "Single-page application" in Azure AD

### API Connection Issues

- Verify `PUBLIC_API_URL` is correct and accessible
- Check CORS settings on the backend
- Ensure backend is running and healthy

### Build Failures

- Clear node_modules and reinstall: `rm -rf node_modules && npm install`
- Clear SvelteKit cache: `rm -rf .svelte-kit`
- Check Node.js version: `node --version` (must be >= 18)

### Docker Issues

- Ensure `ORIGIN` environment variable is set (required for CSRF protection)
- Check container logs: `docker logs mysa-mail-web`
- Verify port mapping is correct

---

## 📊 Health Check

The app doesn't have a dedicated health endpoint, but you can verify:

1. **Frontend**: Visit `https://your-domain.com` - should show login page
2. **Backend**: Visit `https://api.your-domain.com/docs` - should show API docs

---

## 📚 Additional Resources

- [SvelteKit Deployment Docs](https://kit.svelte.dev/docs/adapters)
- [Azure AD SPA Authentication](https://docs.microsoft.com/azure/active-directory/develop/quickstart-register-app)
- [MSAL.js Documentation](https://github.com/AzureAD/microsoft-authentication-library-for-js)

---

_Happy deploying! 🚀_
