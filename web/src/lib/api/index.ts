// API Layer for Mysa Mail
// Re-exports for convenient imports

// Original API client
export { api, ApiError } from './client';
export type { RequestOptions } from './client';

// Direct endpoint exports (non-cached)
export * from './endpoints';

// Cached API exports (prefer these for most use cases)
export * as cachedApi from './cachedApi';

// Cache control utilities
export { invalidateAll, invalidateCategory, forceRefresh } from './cachedApi';

// Retry-enabled API client
export { retryApi, withRetry } from './retry';
export type { RetryOptions } from './retry';
