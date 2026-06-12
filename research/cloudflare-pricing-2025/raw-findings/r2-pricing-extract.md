# R2 Pricing - Raw Extract

**Source:** https://developers.cloudflare.com/r2/pricing/  
**Date Accessed:** April 21, 2026  
**Page Last Updated:** April 21, 2026

---

## Overview

R2 charges based on the total volume of data stored, along with two classes of operations on that data:

1. **Class A operations** which are more expensive and tend to mutate state.
2. **Class B operations** which tend to read existing state.

For the Infrequent Access storage class, data retrieval fees apply. There are no charges for egress bandwidth for any storage class.

All included usage is on a monthly basis.

---

## R2 Pricing Table

| | Standard Storage | Infrequent Access Storage |
|---|---|---|
| **Storage** | $0.015 / GB-month | $0.01 / GB-month |
| **Class A Operations** | $4.50 / million requests | $9.00 / million requests |
| **Class B Operations** | $0.36 / million requests | $0.90 / million requests |
| **Data Retrieval (processing)** | None | $0.01 / GB |
| **Egress (data transfer to Internet)** | Free | Free |

---

## Free Tier

You can use the following amount of storage and operations each month for free:

| Component | Free Allowance |
|-----------|----------------|
| **Storage** | 10 GB-month / month |
| **Class A Operations** | 1 million requests / month |
| **Class B Operations** | 10 million requests / month |
| **Egress (data transfer to Internet)** | Free |

> Warning: The free tier only applies to Standard storage, and does not apply to Infrequent Access storage.

---

## Class A Operations

ListBuckets, PutBucket, ListObjects, PutObject, CopyObject, CompleteMultipartUpload, CreateMultipartUpload, LifecycleStorageTierTransition, ListMultipartUploads, UploadPart, UploadPartCopy, ListParts, PutBucketEncryption, PutBucketCors, PutBucketLifecycleConfiguration

---

## Class B Operations

HeadBucket, HeadObject, GetObject, UsageSummary, GetBucketEncryption, GetBucketLocation, GetBucketCors, GetBucketLifecycleConfiguration

---

## Free Operations

DeleteObject, DeleteBucket, AbortMultipartUpload

---

## Storage Usage

Storage is billed using gigabyte-month (GB-month) as the billing metric. A GB-month is calculated by averaging the peak storage per day over a billing period (30 days).

Examples:
- Storing 1 GB constantly for 30 days = 1 GB-month
- Storing 3 GB constantly for 30 days = 3 GB-month
- Storing 1 GB for 5 days, then 3 GB for 25 days = 2.66 GB-month

---

## Minimum Storage Duration

For objects stored in Infrequent Access storage, you will be charged for the object for the minimum storage duration even if the object was deleted, moved, or replaced before the specified duration.

| Storage Class | Minimum Storage Duration |
|--------------|--------------------------|
| Standard storage | None |
| Infrequent Access storage | 30 days |

---

## R2 Data Catalog Pricing

R2 Data Catalog is in public beta. Currently, outside of standard R2 storage and operations, you will not be billed for your use of R2 Data Catalog.

---

## Data Migration Pricing

### Super Slurper
- Free to use
- Charged only for Class A operations to your R2 bucket
- Objects < 100MiB uploaded in single Class A operation

### Sippy
- Free to use
- Charged only for operations Sippy makes to your R2 bucket
- Objects < 200MiB uploaded in single Class A operation

---

## Billing Unit Rounding

Cloudflare rounds up your usage to the next billing unit:
- 1,000,001 operations = billed for 2 million
- 1.1 GB-month = billed for 2 GB-month
- 1.1 GB data retrieval = billed for 2 GB
