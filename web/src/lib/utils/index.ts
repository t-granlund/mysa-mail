// Mysa Mail - Utility Functions
// Central export for all performance and utility modules

// ============================================
// Core Utilities
// ============================================

/**
 * Format a date relative to now (e.g., "2 hours ago")
 */
export function formatRelativeTime(date: Date): string {
	const now = new Date();
	const diffMs = now.getTime() - date.getTime();
	const diffMins = Math.floor(diffMs / (1000 * 60));
	const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
	const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

	if (diffMins < 1) return 'just now';
	if (diffMins < 60) return `${diffMins}m ago`;
	if (diffHours < 24) return `${diffHours}h ago`;
	if (diffDays < 7) return `${diffDays}d ago`;

	return date.toLocaleDateString();
}

/**
 * Truncate text to a maximum length with ellipsis
 */
export function truncate(text: string, maxLength: number): string {
	if (text.length <= maxLength) return text;
	return text.slice(0, maxLength - 1) + '…';
}

/**
 * Generate a unique ID
 */
export function generateId(): string {
	return `${Date.now()}-${Math.random().toString(36).slice(2, 11)}`;
}

/**
 * Deep clone an object
 */
export function deepClone<T>(obj: T): T {
	if (obj === null || typeof obj !== 'object') return obj;
	if (obj instanceof Date) return new Date(obj.getTime()) as T;
	if (obj instanceof Array) return obj.map(item => deepClone(item)) as T;
	if (typeof obj === 'object') {
		const clone = {} as T;
		for (const key in obj) {
			if (Object.prototype.hasOwnProperty.call(obj, key)) {
				clone[key] = deepClone(obj[key]);
			}
		}
		return clone;
	}
	return obj;
}

/**
 * Check if two values are deeply equal
 */
export function deepEqual(a: unknown, b: unknown): boolean {
	if (a === b) return true;
	if (a === null || b === null) return false;
	if (typeof a !== typeof b) return false;
	
	if (typeof a === 'object' && typeof b === 'object') {
		const aKeys = Object.keys(a as object);
		const bKeys = Object.keys(b as object);
		
		if (aKeys.length !== bKeys.length) return false;
		
		for (const key of aKeys) {
			if (!deepEqual((a as Record<string, unknown>)[key], (b as Record<string, unknown>)[key])) {
				return false;
			}
		}
		return true;
	}
	
	return false;
}

/**
 * Clamp a number between min and max
 */
export function clamp(value: number, min: number, max: number): number {
	return Math.min(Math.max(value, min), max);
}

/**
 * Group an array by a key function
 */
export function groupBy<T, K extends string | number>(
	array: T[],
	keyFn: (item: T) => K
): Record<K, T[]> {
	return array.reduce((groups, item) => {
		const key = keyFn(item);
		if (!groups[key]) {
			groups[key] = [];
		}
		groups[key].push(item);
		return groups;
	}, {} as Record<K, T[]>);
}

// ============================================
// Re-exports from specialized modules
// ============================================

// Privacy & GPC (CCPA/CPRA compliance)
export {
	isGPSEnabled,
	getGPCStatus,
	canUseAI,
	getAIBlockedMessage,
	withPrivacyCheck
} from './privacy';

// Debounce & Throttle
export {
	debounce,
	throttle,
	debounceLeading,
	debounceWithMaxWait,
	debounceAsync
} from './debounce';

// Virtual List
export {
	createVirtualList,
	useVirtualList,
	VariableHeightVirtualList,
	type VirtualListConfig,
	type VirtualListState,
	type VariableHeightItem
} from './virtualList';

// Cache
export {
	Cache,
	apiCache,
	cacheKeys,
	cacheTTL,
	withCache
} from './cache';

// Lazy Loading
export {
	createLazyObserver,
	lazyLoad,
	lazyImage,
	useLazyLoad,
	LazyLoadManager,
	globalLazyLoader,
	type LazyLoadOptions
} from './lazyLoad';

// Prefetch
export {
	PrefetchManager,
	prefetchManager,
	prefetchLinks,
	prefetchRouteData,
	prefetchNextPage,
	prefetchMessage,
	prefetchOnHover
} from './prefetch';

// Performance Monitoring
export {
	PerformanceMonitor,
	perfMonitor,
	measureTime,
	withPerfTracking,
	RenderScheduler,
	renderScheduler,
	type PerformanceMark,
	type PerformanceMetrics
} from './performance';

// Accessibility
export {
	announceToScreenReader,
	trapFocus,
	generateId as generateA11yId,
	prefersReducedMotion,
	watchReducedMotion,
	safeTransitionDuration,
	createRovingTabindex,
	buildAriaDescribedBy,
	focusUtils,
	keyboardUtils,
	landmarkRoles,
	srOnlyStyles,
	FOCUSABLE_SELECTOR,
	type FocusTrapOptions,
	type FocusTrapResult,
	type RovingTabindexOptions,
	type RovingTabindexResult,
	type LandmarkRole
} from './a11y';

// HTML Sanitization (SECURITY)
export {
	sanitizeEmailHtml,
	sanitizePlainText,
	isHtmlContent,
	stripHtml
} from './sanitize';
