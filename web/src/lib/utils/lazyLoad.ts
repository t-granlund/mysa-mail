// Lazy Loading Utilities using Intersection Observer
// For Mysa Mail performance optimization

export interface LazyLoadOptions {
	/** Root element for intersection observation */
	root?: Element | null;
	/** Margin around root */
	rootMargin?: string;
	/** Visibility threshold (0-1) */
	threshold?: number | number[];
	/** Only trigger once */
	once?: boolean;
}

type LazyLoadCallback = (entry: IntersectionObserverEntry) => void;

/**
 * Creates an Intersection Observer for lazy loading.
 * Returns a Svelte action-compatible function.
 */
export function createLazyObserver(
	onIntersect: LazyLoadCallback,
	options: LazyLoadOptions = {}
): IntersectionObserver | null {
	if (typeof window === 'undefined' || !('IntersectionObserver' in window)) {
		return null;
	}

	const { root = null, rootMargin = '50px', threshold = 0, once = true } = options;

	const observer = new IntersectionObserver(
		(entries) => {
			entries.forEach((entry) => {
				if (entry.isIntersecting) {
					onIntersect(entry);
					if (once) {
						observer.unobserve(entry.target);
					}
				}
			});
		},
		{ root, rootMargin, threshold }
	);

	return observer;
}

/**
 * Svelte action for lazy loading elements.
 * Usage: <div use:lazyLoad on:visible={() => load()}>
 */
export function lazyLoad(
	node: HTMLElement,
	options: LazyLoadOptions & { onVisible?: () => void } = {}
): { destroy: () => void } {
	const { onVisible, ...observerOptions } = options;

	const observer = createLazyObserver(
		(entry) => {
			node.dispatchEvent(new CustomEvent('visible', { detail: entry }));
			onVisible?.();
		},
		observerOptions
	);

	if (observer) {
		observer.observe(node);
	} else {
		// Fallback: trigger immediately if IntersectionObserver not supported
		node.dispatchEvent(new CustomEvent('visible'));
		onVisible?.();
	}

	return {
		destroy() {
			observer?.disconnect();
		}
	};
}

/**
 * Svelte action for lazy loading images.
 * Automatically sets src from data-src when visible.
 */
export function lazyImage(
	node: HTMLImageElement,
	options: LazyLoadOptions & { placeholder?: string } = {}
): { destroy: () => void; update: (newOptions: typeof options) => void } {
	const { placeholder = '', ...observerOptions } = options;

	// Set placeholder if provided
	if (placeholder && !node.src) {
		node.src = placeholder;
	}

	// Add loading class
	node.classList.add('lazy-loading');

	const observer = createLazyObserver(
		() => {
			const dataSrc = node.getAttribute('data-src');
			const dataSrcset = node.getAttribute('data-srcset');

			if (dataSrc) {
				node.src = dataSrc;
				node.removeAttribute('data-src');
			}

			if (dataSrcset) {
				node.srcset = dataSrcset;
				node.removeAttribute('data-srcset');
			}

			node.addEventListener('load', () => {
				node.classList.remove('lazy-loading');
				node.classList.add('lazy-loaded');
			}, { once: true });

			node.addEventListener('error', () => {
				node.classList.remove('lazy-loading');
				node.classList.add('lazy-error');
			}, { once: true });
		},
		observerOptions
	);

	if (observer) {
		observer.observe(node);
	}

	return {
		destroy() {
			observer?.disconnect();
		},
		update(newOptions) {
			// Could re-initialize observer with new options if needed
		}
	};
}

/**
 * Hook for lazy loading components.
 * Returns whether the element is visible.
 */
export function useLazyLoad(options: LazyLoadOptions = {}): {
	observe: (node: HTMLElement) => void;
	unobserve: (node: HTMLElement) => void;
	destroy: () => void;
	isVisible: () => boolean;
} {
	let visible = false;
	let observer: IntersectionObserver | null = null;

	return {
		observe(node: HTMLElement) {
			observer = createLazyObserver(
				() => {
					visible = true;
				},
				options
			);
			observer?.observe(node);
		},
		unobserve(node: HTMLElement) {
			observer?.unobserve(node);
		},
		destroy() {
			observer?.disconnect();
			observer = null;
		},
		isVisible() {
			return visible;
		}
	};
}

/**
 * Batch lazy load manager for multiple elements.
 * More efficient than individual observers.
 */
export class LazyLoadManager {
	private observer: IntersectionObserver | null = null;
	private callbacks: Map<Element, LazyLoadCallback> = new Map();
	private once: boolean;

	constructor(options: LazyLoadOptions = {}) {
		const { once = true, ...observerOptions } = options;
		this.once = once;

		if (typeof window !== 'undefined' && 'IntersectionObserver' in window) {
			this.observer = new IntersectionObserver(
				(entries) => {
					entries.forEach((entry) => {
						if (entry.isIntersecting) {
							const callback = this.callbacks.get(entry.target);
							if (callback) {
								callback(entry);
								if (this.once) {
									this.unobserve(entry.target);
								}
							}
						}
					});
				},
				{
					root: observerOptions.root ?? null,
					rootMargin: observerOptions.rootMargin ?? '50px',
					threshold: observerOptions.threshold ?? 0
				}
			);
		}
	}

	observe(element: Element, callback: LazyLoadCallback): void {
		if (!this.observer) {
			// Fallback: trigger immediately
			callback({ target: element, isIntersecting: true } as IntersectionObserverEntry);
			return;
		}

		this.callbacks.set(element, callback);
		this.observer.observe(element);
	}

	unobserve(element: Element): void {
		this.callbacks.delete(element);
		this.observer?.unobserve(element);
	}

	disconnect(): void {
		this.observer?.disconnect();
		this.callbacks.clear();
	}
}

// Global lazy load manager instance
export const globalLazyLoader = typeof window !== 'undefined'
	? new LazyLoadManager({ rootMargin: '100px', once: true })
	: null;
