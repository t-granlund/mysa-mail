// Prefetch Utilities for Mysa Mail
// Preload data and routes for instant perceived performance

import { apiCache, cacheKeys, cacheTTL } from './cache';

type PrefetchFn = () => Promise<unknown>;

interface PrefetchTask {
	id: string;
	fn: PrefetchFn;
	priority: 'high' | 'medium' | 'low';
	status: 'pending' | 'loading' | 'done' | 'error';
}

/**
 * Prefetch manager for intelligent data and route prefetching.
 * Uses requestIdleCallback for non-blocking prefetch operations.
 */
export class PrefetchManager {
	private queue: PrefetchTask[] = [];
	private processing = false;
	private hoverTimeouts: Map<string, ReturnType<typeof setTimeout>> = new Map();
	private prefetchedUrls: Set<string> = new Set();

	constructor() {
		// Bind methods for use as event handlers
		this.handleLinkHover = this.handleLinkHover.bind(this);
		this.handleLinkLeave = this.handleLinkLeave.bind(this);
	}

	/**
	 * Add a prefetch task to the queue.
	 */
	enqueue(id: string, fn: PrefetchFn, priority: 'high' | 'medium' | 'low' = 'medium'): void {
		// Don't add duplicates
		if (this.queue.some((task) => task.id === id)) {
			return;
		}

		this.queue.push({ id, fn, priority, status: 'pending' });
		this.sortQueue();
		this.processQueue();
	}

	/**
	 * Sort queue by priority.
	 */
	private sortQueue(): void {
		const priorityOrder = { high: 0, medium: 1, low: 2 };
		this.queue.sort((a, b) => priorityOrder[a.priority] - priorityOrder[b.priority]);
	}

	/**
	 * Process the queue using requestIdleCallback.
	 */
	private processQueue(): void {
		if (this.processing || this.queue.length === 0) {
			return;
		}

		this.processing = true;

		const process = async () => {
			const task = this.queue.find((t) => t.status === 'pending');

			if (!task) {
				this.processing = false;
				return;
			}

			task.status = 'loading';

			try {
				await task.fn();
				task.status = 'done';
			} catch (error) {
				task.status = 'error';
				console.warn(`Prefetch failed for ${task.id}:`, error);
			}

			// Continue processing
			if (this.queue.some((t) => t.status === 'pending')) {
				this.scheduleNext(process);
			} else {
				this.processing = false;
				// Clean up completed tasks
				this.queue = this.queue.filter((t) => t.status === 'pending');
			}
		};

		this.scheduleNext(process);
	}

	/**
	 * Schedule next task using requestIdleCallback or setTimeout fallback.
	 */
	private scheduleNext(fn: () => void): void {
		if (typeof requestIdleCallback !== 'undefined') {
			requestIdleCallback(() => fn(), { timeout: 2000 });
		} else {
			setTimeout(fn, 0);
		}
	}

	/**
	 * Prefetch a URL (for route prefetching).
	 */
	prefetchUrl(url: string): void {
		if (this.prefetchedUrls.has(url)) {
			return;
		}

		this.prefetchedUrls.add(url);

		// Use link prefetch if available
		if (typeof document !== 'undefined') {
			const link = document.createElement('link');
			link.rel = 'prefetch';
			link.href = url;
			document.head.appendChild(link);
		}
	}

	/**
	 * Handle link hover for prefetching.
	 */
	handleLinkHover(event: Event): void {
		const target = event.target as HTMLElement;
		const link = target.closest('a[href]') as HTMLAnchorElement | null;

		if (!link) return;

		const href = link.getAttribute('href');
		if (!href || href.startsWith('http') || href.startsWith('#')) {
			return;
		}

		// Delay prefetch slightly to avoid unnecessary requests on quick mouse movements
		const timeout = setTimeout(() => {
			this.prefetchUrl(href);
			this.hoverTimeouts.delete(href);
		}, 65);

		this.hoverTimeouts.set(href, timeout);
	}

	/**
	 * Handle link leave to cancel pending prefetch.
	 */
	handleLinkLeave(event: Event): void {
		const target = event.target as HTMLElement;
		const link = target.closest('a[href]') as HTMLAnchorElement | null;

		if (!link) return;

		const href = link.getAttribute('href');
		if (href && this.hoverTimeouts.has(href)) {
			clearTimeout(this.hoverTimeouts.get(href));
			this.hoverTimeouts.delete(href);
		}
	}

	/**
	 * Clear all pending tasks and timeouts.
	 */
	clear(): void {
		this.queue = [];
		this.processing = false;
		for (const timeout of this.hoverTimeouts.values()) {
			clearTimeout(timeout);
		}
		this.hoverTimeouts.clear();
	}
}

// Global prefetch manager
export const prefetchManager = typeof window !== 'undefined' ? new PrefetchManager() : null;

/**
 * Svelte action to enable link prefetching on a container.
 */
export function prefetchLinks(
	node: HTMLElement
): { destroy: () => void } {
	if (!prefetchManager) {
		return { destroy: () => {} };
	}

	node.addEventListener('mouseenter', prefetchManager.handleLinkHover, true);
	node.addEventListener('mouseleave', prefetchManager.handleLinkLeave, true);

	return {
		destroy() {
			node.removeEventListener('mouseenter', prefetchManager.handleLinkHover, true);
			node.removeEventListener('mouseleave', prefetchManager.handleLinkLeave, true);
		}
	};
}

/**
 * Prefetch data for a specific route.
 */
export function prefetchRouteData(route: string, fetcher: () => Promise<unknown>): void {
	prefetchManager?.enqueue(`route:${route}`, fetcher, 'medium');
}

/**
 * Prefetch next page of a paginated list.
 */
export function prefetchNextPage<T>(
	cacheKey: string,
	fetcher: () => Promise<T>,
	ttl: number = cacheTTL.messages
): void {
	if (apiCache.has(cacheKey)) {
		return;
	}

	prefetchManager?.enqueue(cacheKey, async () => {
		const data = await fetcher();
		apiCache.set(cacheKey, data, ttl);
	}, 'low');
}

/**
 * Prefetch message detail on hover.
 */
export function prefetchMessage(
	messageId: string,
	fetcher: () => Promise<unknown>
): void {
	const cacheKey = cacheKeys.message(messageId);

	if (apiCache.has(cacheKey)) {
		return;
	}

	prefetchManager?.enqueue(cacheKey, async () => {
		const data = await fetcher();
		apiCache.set(cacheKey, data, cacheTTL.messages);
	}, 'high');
}

/**
 * Decorator to prefetch on hover.
 * Usage with Svelte action pattern.
 */
export function prefetchOnHover(
	node: HTMLElement,
	options: { key: string; fetcher: () => Promise<unknown>; delay?: number }
): { destroy: () => void } {
	const { key, fetcher, delay = 100 } = options;
	let timeout: ReturnType<typeof setTimeout> | null = null;

	const handleMouseEnter = () => {
		timeout = setTimeout(() => {
			if (!apiCache.has(key)) {
				prefetchManager?.enqueue(key, fetcher, 'high');
			}
		}, delay);
	};

	const handleMouseLeave = () => {
		if (timeout) {
			clearTimeout(timeout);
			timeout = null;
		}
	};

	node.addEventListener('mouseenter', handleMouseEnter);
	node.addEventListener('mouseleave', handleMouseLeave);

	return {
		destroy() {
			node.removeEventListener('mouseenter', handleMouseEnter);
			node.removeEventListener('mouseleave', handleMouseLeave);
			if (timeout) {
				clearTimeout(timeout);
			}
		}
	};
}
