# D1 Pricing - Raw Extract

**Source:** https://developers.cloudflare.com/d1/platform/pricing/  
**Date Accessed:** April 21, 2026  
**Page Last Updated:** April 21, 2026

---

## Billing Model

D1 bills based on:

- **Usage:** Queries you run against D1 will count as rows read, rows written, or both (for transactions or batches).
- **Scale-to-zero:** You are not billed for hours or capacity units. If you are not running queries against your database, you are not billed for compute.
- **Storage:** You are only billed for storage above the included limits of your plan.

---

## Billing Metrics

| | Workers Free | Workers Paid |
|---|---|---|
| **Rows read** | 5 million / day | First 25 billion / month included + $0.001 / million rows |
| **Rows written** | 100,000 / day | First 50 million / month included + $1.00 / million rows |
| **Storage (per GB stored)** | 5 GB (total) | First 5 GB included + $0.75 / GB-mo |

---

## Key Definitions

### Rows Read
Rows read measure how many rows a query reads (scans), regardless of the size of each row. For example, if you have a table with 5000 rows and run a `SELECT * FROM table` as a full table scan, this would count as 5,000 rows read.

A query that filters on an unindexed column may return fewer rows to your Worker, but is still required to read (scan) more rows to determine which subset to return.

### Rows Written
Rows written measure how many rows were written to D1 database. Write operations include INSERT, UPDATE, and DELETE. Each of these operations contribute towards rows written.

A query that INSERT 10 rows into a users table would count as 10 rows written.

### DDL Operations
DDL operations (CREATE, ALTER, DROP) may contribute to a mix of read rows and write rows.

### Row Size
Row size or the number of columns in a row does not impact how rows are counted. A row that is 1 KB and a row that is 100 KB both count as one row.

### Indexes
Defining indexes on your table(s) reduces the number of rows read by a query when filtering on that indexed field.

Indexes will add an additional written row when writes include the indexed column, as there are two rows written: one to the table itself, and one to the index.

### Storage
Storage is based on gigabytes stored per month, and is based on the sum of all databases in your account. Tables and indexes both count towards storage consumed.

---

## Limit Reset Timing

- Free limits reset daily at 00:00 UTC
- Monthly included limits reset based on your monthly subscription renewal date

---

## Important Notes

- There are no data transfer (egress) or throughput (bandwidth) charges for data accessed from D1.
- Read replication does not charge extra for read replicas. You incur the same usage billing based on rows_read and rows_written by your queries.

---

## Frequently Asked Questions

### Will D1 always have a Free plan?
Yes, the Workers Free plan will always include the ability to prototype and experiment with D1 for free.

### What happens if I exceed the daily limits on the Free plan?
When your account hits the daily read and/or write limits, you will not be able to run queries against D1. D1 API will return errors indicating that your daily limits have been exceeded.

Upgrading to the Workers Paid plan will remove these limits, typically within minutes.

### Does D1 charge for data transfer / egress?
No.

### Does D1 charge additional for additional compute?
D1 itself does not charge for additional compute. Workers querying D1 and computing results (e.g., serializing results into JSON) are billed per Workers pricing, in addition to your D1 specific usage.

### Does a freshly created database contribute to storage?
Yes, although minimal. An empty database consumes approximately 12 KB of storage.
