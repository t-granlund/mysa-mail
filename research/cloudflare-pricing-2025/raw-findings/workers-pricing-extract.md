# Workers Pricing - Raw Extract

**Source:** https://developers.cloudflare.com/workers/platform/pricing/  
**Date Accessed:** April 21, 2026  
**Page Last Updated:** March 20, 2026

---

## Overview

By default, users have access to the Workers Free plan. The Workers Free plan includes limited usage of Workers, Pages Functions, Workers KV and Hyperdrive.

The Workers Paid plan includes Workers, Pages Functions, Workers KV, Hyperdrive, and Durable Objects usage for a minimum charge of $5 USD per month for an account. The plan includes increased initial usage allotments, with clear charges for usage that exceeds the base plan. There are no additional charges for data transfer (egress) or throughput (bandwidth).

All included usage is on a monthly basis.

---

## Workers Pricing Table

| | Free | Standard (Paid) |
|---|---|---|
| **Requests** | 100,000 per day | 10 million included per month + $0.30 per additional million |
| **Duration** | No charge for duration | No charge or limit for duration |
| **CPU time** | 10 milliseconds of CPU time per invocation | 30 million CPU milliseconds included per month + $0.02 per additional million CPU milliseconds |
| **Max CPU** | 10ms | Max of 5 minutes of CPU time per invocation (default: 30 seconds). Max of 15 minutes for Cron Trigger or Queue Consumer invocation. |

---

## Key Footnotes

1. **Inbound requests** to your Worker. Cloudflare does not bill for subrequests you make from your Worker.
2. **WebSocket connections** made to a Worker are charged as a request, representing the initial Upgrade connection made to establish the WebSocket. WebSocket messages routed through a Worker do not count as requests.
3. **Requests to static assets** are free and unlimited.

---

## Example Pricing Calculations

### Example 1
A Worker that serves 15 million requests per month, and uses an average of 7 milliseconds (ms) of CPU time per request:

| Monthly Costs | Formula |
|--------------|---------|
| Subscription | $5.00 |
| Requests | (15,000,000 - 10,000,000 included) / 1,000,000 * $0.30 = $1.50 |
| CPU time | ((7ms * 15,000,000) - 30,000,000 included) / 1,000,000 * $0.02 = $1.50 |
| **Total** | **$8.00** |

### Example 4 (High Traffic)
A Worker that serves 100 million requests per month, using average of 7ms CPU time:

| Monthly Costs | Formula |
|--------------|---------|
| Subscription | $5.00 |
| Requests | (100,000,000 - 10,000,000 included) / 1,000,000 * $0.30 = $27.00 |
| CPU time | ((7ms * 100,000,000) - 30,000,000 included) / 1,000,000 * $0.02 = $13.40 |
| **Total** | **$45.40** |

---

## Other Workers Products

### Workers KV

| | Free Plan | Paid Plan |
|---|---|---|
| Keys read | 100,000 / day | 10 million/month + $0.50/million |
| Keys written | 1,000 / day | 1 million/month + $5.00/million |
| Keys deleted | 1,000 / day | 1 million/month + $5.00/million |
| List requests | 1,000 / day | 1 million/month + $5.00/million |
| Stored data | 1 GB | 1 GB + $0.50/GB-month |

### Queues

| | Workers Free | Workers Paid |
|---|---|---|
| Standard operations | 10,000 operations/day | 1,000,000 operations/month + $0.40/million |
| Message retention | 24 hours | 4 days default, configurable up to 14 days |

### Durable Objects

**Free plan:**
- Requests: 100,000 / day
- Duration: 313,000 GB-s / day

**Paid plan:**
- Requests: 1 million / month + $0.15/million
- Duration: 400,000 GB-s / month + $12.50/million GB-s

### Vectorize (Paid only)

- Total queried vector dimensions: First 50 million included + $0.01 per million
- Total stored vector dimensions: First 10 million + $0.05 per 100 million

---

## Fine Print

Workers Paid plan is separate from any other Cloudflare plan (Free, Professional, Business) you may have. If you are an Enterprise customer, reach out to your account team to confirm pricing details.

Only requests that hit a Worker will count against your limits and your bill. Since Cloudflare Workers runs before the Cloudflare cache, the caching of a request still incurs costs.
