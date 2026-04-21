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
