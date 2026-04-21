// In-Memory Cache with TTL for Mysa Mail

interface CacheEntry<T> {
	value: T;
	expiresAt: number;
	createdAt: number;
}

interface CacheOptions {
	/** Default TTL in milliseconds */
	defaultTtl?: number;
	/** Maximum number of entries */
	maxSize?: number;
	/** Callback when entry expires */
	onExpire?: (key: string, value: unknown) => void;
}

/**
 * Simple in-memory cache with TTL support.
 * Perfect for caching API responses to reduce server load.
 */
export class Cache<T = unknown> {
	private entries: Map<string, CacheEntry<T>> = new Map();
	private defaultTtl: number;
	private maxSize: number;
	private onExpire?: (key: string, value: unknown) => void;
	private cleanupInterval: ReturnType<typeof setInterval> | null = null;

	constructor(options: CacheOptions = {}) {
		this.defaultTtl = options.defaultTtl ?? 60_000; // 1 minute default
		this.maxSize = options.maxSize ?? 1000;
		this.onExpire = options.onExpire;

		// Run cleanup every minute
		if (typeof window !== 'undefined') {
			this.cleanupInterval = setInterval(() => this.cleanup(), 60_000);
		}
	}

	/**
	 * Get a value from the cache.
	 * Returns undefined if not found or expired.
	 */
	get(key: string): T | undefined {
		const entry = this.entries.get(key);

		if (!entry) {
			return undefined;
		}

		if (Date.now() > entry.expiresAt) {
			this.delete(key);
			return undefined;
		}

		return entry.value;
	}

	/**
	 * Set a value in the cache with optional TTL.
	 * @param key Cache key
	 * @param value Value to cache
	 * @param ttl Time-to-live in milliseconds (uses default if not provided)
	 */
	set(key: string, value: T, ttl?: number): void {
		// Enforce max size with LRU-like eviction
		if (this.entries.size >= this.maxSize && !this.entries.has(key)) {
			this.evictOldest();
		}

		const now = Date.now();
		this.entries.set(key, {
			value,
			expiresAt: now + (ttl ?? this.defaultTtl),
			createdAt: now
		});
	}

	/**
	 * Check if a key exists and is not expired.
	 */
	has(key: string): boolean {
		return this.get(key) !== undefined;
	}

	/**
	 * Delete a specific key from the cache.
	 */
	delete(key: string): boolean {
		const entry = this.entries.get(key);
		if (entry && this.onExpire) {
			this.onExpire(key, entry.value);
		}
		return this.entries.delete(key);
	}

	/**
	 * Invalidate cache entries matching a pattern.
	 * @param pattern String pattern to match (supports * wildcard at end)
	 */
	invalidate(pattern: string): number {
		let count = 0;

		if (pattern.endsWith('*')) {
			// Prefix match
			const prefix = pattern.slice(0, -1);
			for (const key of this.entries.keys()) {
				if (key.startsWith(prefix)) {
					this.delete(key);
					count++;
				}
			}
		} else {
			// Exact match
			if (this.delete(pattern)) {
				count++;
			}
		}

		return count;
	}

	/**
	 * Clear all entries from the cache.
	 */
	clear(): void {
		if (this.onExpire) {
			for (const [key, entry] of this.entries) {
				this.onExpire(key, entry.value);
			}
		}
		this.entries.clear();
	}

	/**
	 * Get the number of entries in the cache.
	 */
	get size(): number {
		return this.entries.size;
	}

	/**
	 * Get all keys in the cache.
	 */
	keys(): string[] {
		return Array.from(this.entries.keys());
	}

	/**
	 * Get cache entry metadata (for debugging).
	 */
	getMeta(key: string): { expiresAt: number; createdAt: number; ttlRemaining: number } | undefined {
		const entry = this.entries.get(key);
		if (!entry) return undefined;

		return {
			expiresAt: entry.expiresAt,
			createdAt: entry.createdAt,
			ttlRemaining: Math.max(0, entry.expiresAt - Date.now())
		};
	}

	/**
	 * Get or set a value using a factory function.
	 * Useful for lazy initialization.
	 */
	async getOrSet(key: string, factory: () => T | Promise<T>, ttl?: number): Promise<T> {
		const existing = this.get(key);
		if (existing !== undefined) {
			return existing;
		}

		const value = await factory();
		this.set(key, value, ttl);
		return value;
	}

	/**
	 * Synchronous version of getOrSet.
	 */
	getOrSetSync(key: string, factory: () => T, ttl?: number): T {
		const existing = this.get(key);
		if (existing !== undefined) {
			return existing;
		}

		const value = factory();
		this.set(key, value, ttl);
		return value;
	}

	/**
	 * Remove expired entries.
	 */
	private cleanup(): void {
		const now = Date.now();
		for (const [key, entry] of this.entries) {
			if (now > entry.expiresAt) {
				this.delete(key);
			}
		}
	}

	/**
	 * Evict the oldest entry.
	 */
	private evictOldest(): void {
		let oldestKey: string | null = null;
		let oldestTime = Infinity;

		for (const [key, entry] of this.entries) {
			if (entry.createdAt < oldestTime) {
				oldestTime = entry.createdAt;
				oldestKey = key;
			}
		}

		if (oldestKey) {
			this.delete(oldestKey);
		}
	}

	/**
	 * Stop the cleanup interval (call when destroying).
	 */
	destroy(): void {
		if (this.cleanupInterval) {
			clearInterval(this.cleanupInterval);
			this.cleanupInterval = null;
		}
		this.clear();
	}
}

// Global cache instances for different data types
export const apiCache = new Cache<unknown>({
	defaultTtl: 30_000, // 30 seconds default for API responses
	maxSize: 500
});

/**
 * Cleanup function for the global API cache.
 * Call this during app teardown to clear the interval and prevent memory leaks.
 */
export function destroyApiCache(): void {
	apiCache.destroy();
}

// Cache key generators for consistent key naming
export const cacheKeys = {
	buckets: () => 'buckets:list',
	bucket: (id: string) => `buckets:${id}`,
	bucketMessages: (id: string, page: number) => `buckets:${id}:messages:${page}`,
	dailyBrief: () => 'brief:daily',
	rules: () => 'rules:list',
	rule: (id: string) => `rules:${id}`,
	message: (id: string) => `messages:${id}`,
	thread: (id: string) => `threads:${id}`,
	groups: () => 'groups:list',
	group: (id: string) => `groups:${id}`,
	search: (query: string, filters: string) => `search:${query}:${filters}`,
	subscriptions: () => 'subscriptions:list'
};

// TTL constants in milliseconds
export const cacheTTL = {
	buckets: 30_000,      // 30 seconds
	dailyBrief: 60_000,   // 1 minute
	rules: 300_000,       // 5 minutes
	messages: 120_000,    // 2 minutes
	groups: 60_000,       // 1 minute
	search: 30_000,       // 30 seconds
	subscriptions: 300_000 // 5 minutes
};

/**
 * Higher-order function to wrap an async function with caching.
 */
export function withCache<TArgs extends unknown[], TResult>(
	cacheKeyFn: (...args: TArgs) => string,
	fn: (...args: TArgs) => Promise<TResult>,
	ttl: number
): (...args: TArgs) => Promise<TResult> {
	return async (...args: TArgs): Promise<TResult> => {
		const key = cacheKeyFn(...args);
		return apiCache.getOrSet(key, () => fn(...args), ttl) as Promise<TResult>;
	};
}
