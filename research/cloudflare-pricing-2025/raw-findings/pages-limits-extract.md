# Pages Limits - Raw Extract

**Source:** https://developers.cloudflare.com/pages/platform/limits/  
**Date Accessed:** April 21, 2026  
**Page Last Updated:** April 21, 2026

---

## Builds

Each time you push new code to your Git repository, Pages will build and deploy your site. Build limits depend on your plan:

| | Free | Pro | Business |
|---|---|---|---|
| **Builds** | 1 build at a time | 5 concurrent builds | 20 concurrent builds |
| **Builds per month** | 500 | 5,000 | 20,000 |

- Builds will timeout after 20 minutes
- Concurrent builds are counted per account

---

## Custom Domains

Based on your Cloudflare plan type, a Pages project is limited to a specific number of custom domains. This limit is on a per-project basis.

| Free | Pro | Business | Enterprise |
|---|---|---|---|
| 100 | 250 | 500 | 500¹ |

---

## Files

Pages uploads each file on your site to Cloudflare's globally distributed network to deliver a low latency experience to every user that visits your site.

- **Free plan:** 20,000 files per site
- **Paid plans:** 100,000 files per site (set `PAGES_WRANGLER_MAJOR_VERSION=4` in project settings)

---

## File Size

The maximum file size for a single Cloudflare Pages site asset is 25 MiB.

> Larger Files: To serve larger files, consider uploading them to R2 and utilizing the public bucket feature.

---

## Functions

Requests to Pages Functions count towards your quota for Workers plans, including requests from your Function to KV or Durable Object bindings.

Pages supports the Standard usage model.

---

## Headers

- A `_headers` file can have a maximum of 100 header rules
- An individual header in a `_headers` file can have a maximum of 2,000 characters

---

## Preview Deployments

You can have an unlimited number of preview deployments active on your project at a time.

---

## Redirects

A `_redirects` file can have a maximum of:
- 2,000 static redirects
- 100 dynamic redirects
- Combined total: 2,100 redirects

---

## Projects

Cloudflare Pages has a soft limit of 100 projects within your account in order to prevent abuse.

---

## Summary Table

| Limit | Free | Pro | Business |
|-------|------|-----|----------|
| Concurrent builds | 1 | 5 | 20 |
| Builds/month | 500 | 5,000 | 20,000 |
| Build timeout | 20 min | 20 min | 20 min |
| Files per site | 20,000 | 100,000 | 100,000 |
| Max file size | 25 MiB | 25 MiB | 25 MiB |
| Custom domains | 100 | 250 | 500 |
| Preview deployments | Unlimited | Unlimited | Unlimited |
| Redirects | 2,100 | 2,100 | 2,100 |
| Projects/account | 100 (soft) | 100 (soft) | 100 (soft) |
