/**
 * Cache Utility
 * 
 * Simple in-memory cache for API responses.
 */

interface CacheEntry<T> {
	data: T;
	timestamp: number;
	ttl: number;
}

const cache = new Map<string, CacheEntry<any>>();

/**
 * Get cached data if not expired
 */
export function getCached<T>(key: string): T | null {
	const entry = cache.get(key);
	if (!entry) return null;
	
	const now = Date.now();
	if (now - entry.timestamp > entry.ttl) {
		cache.delete(key);
		return null;
	}
	
	return entry.data;
}

/**
 * Set cache entry
 */
export function setCache<T>(key: string, data: T, ttlMs = 60000): void {
	cache.set(key, {
		data,
		timestamp: Date.now(),
		ttl: ttlMs
	});
}

/**
 * Clear cache entry
 */
export function clearCache(key?: string): void {
	if (key) {
		cache.delete(key);
	} else {
		cache.clear();
	}
}

/**
 * Destroy cache (cleanup)
 */
export function destroyApiCache(): void {
	cache.clear();
}

// ---------------------------------------------------------------------------
// Higher-level facade used by src/lib/api/cachedApi.ts
// ---------------------------------------------------------------------------

/** Object-style wrapper — thin shim over the free functions above. */
export const apiCache = {
	get<T>(key: string): T | undefined {
		const v = getCached<T>(key);
		return v === null ? undefined : v;
	},
	set<T>(key: string, data: T, ttlMs?: number): void {
		setCache(key, data, ttlMs);
	},
	delete(key: string): void {
		clearCache(key);
	},
	clear(key?: string): void {
		clearCache(key);
	},
	/** Drop every entry whose key starts with `prefix`. */
	invalidate(prefix: string): void {
		for (const k of cache.keys()) {
			if (k.startsWith(prefix)) cache.delete(k);
		}
	}
};

/** Canonical cache-key builders. Keep values stable — they live in the Map. */
export const cacheKeys = {
	dailyBrief: (): string => 'brief:daily',
	buckets: (): string => 'brief:buckets',
	message: (id: string): string => `message:${id}`,
	bucketMessages: (bucket: string, page = 1): string => `messages:bucket:${bucket}:${page}`,
	group: (id: string): string => `group:${id}`,
	rule: (id: string): string => `rule:${id}`,
	search: (query: string, suffix = ''): string => `search:${query}:${suffix}`
};

/** Default TTLs (ms). Tweak per-entity based on how stale is acceptable. */
export const cacheTTL = {
	dailyBrief: 60_000, // 1 min
	buckets: 60_000,
	messages: 30_000,
	groups: 120_000, // 2 min
	rules: 300_000, // 5 min (rarely change)
	subscriptions: 300_000,
	search: 15_000 // 15s (search is volatile)
};

/**
 * Cache decorator for async functions
 */
export function withCache<T extends (...args: any[]) => Promise<any>>(
	fn: T,
	keyFn: (...args: Parameters<T>) => string,
	ttlMs = 60000
): T {
	return (async (...args: Parameters<T>): Promise<ReturnType<T>> => {
		const key = keyFn(...args);
		const cached = getCached<ReturnType<T>>(key);
		
		if (cached) {
			return cached;
		}
		
		const result = await fn(...args);
		setCache(key, result, ttlMs);
		return result;
	}) as T;
}
