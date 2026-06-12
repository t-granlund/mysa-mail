// Performance Monitoring Utilities for Mysa Mail
// Track render times, log slow operations, and measure Core Web Vitals

export interface PerformanceMark {
	name: string;
	startTime: number;
	endTime?: number;
	duration?: number;
}

export interface PerformanceMetrics {
	renderTimes: Map<string, number[]>;
	slowOperations: PerformanceMark[];
	webVitals: {
		FCP?: number; // First Contentful Paint
		LCP?: number; // Largest Contentful Paint
		FID?: number; // First Input Delay
		CLS?: number; // Cumulative Layout Shift
		TTFB?: number; // Time to First Byte
	};
}

// Threshold for "slow" operations in ms
const SLOW_THRESHOLD = 100;

/**
 * Performance monitor for tracking component render times and operations.
 */
export class PerformanceMonitor {
	private marks: Map<string, PerformanceMark> = new Map();
	private renderTimes: Map<string, number[]> = new Map();
	private slowOperations: PerformanceMark[] = [];
	private enabled: boolean;

	constructor(options: { enabled?: boolean } = {}) {
		this.enabled =
			options.enabled ?? (typeof window !== 'undefined' && process.env.NODE_ENV === 'development');
	}

	/**
	 * Start measuring an operation.
	 */
	start(name: string): void {
		if (!this.enabled) return;

		this.marks.set(name, {
			name,
			startTime: performance.now()
		});
	}

	/**
	 * End measuring an operation and log if slow.
	 */
	end(name: string): number | null {
		if (!this.enabled) return null;

		const mark = this.marks.get(name);
		if (!mark) {
			console.warn(`Performance mark "${name}" not found`);
			return null;
		}

		const endTime = performance.now();
		const duration = endTime - mark.startTime;

		mark.endTime = endTime;
		mark.duration = duration;

		// Track render time
		if (!this.renderTimes.has(name)) {
			this.renderTimes.set(name, []);
		}
		const times = this.renderTimes.get(name)!;
		times.push(duration);

		// Keep only last 100 measurements
		if (times.length > 100) {
			times.shift();
		}

		// Log slow operations
		if (duration > SLOW_THRESHOLD) {
			this.slowOperations.push({ ...mark });
			console.warn(`[SLOW] ${name}: ${duration.toFixed(2)}ms`);

			// Keep only last 50 slow operations
			if (this.slowOperations.length > 50) {
				this.slowOperations.shift();
			}
		}

		this.marks.delete(name);
		return duration;
	}

	/**
	 * Measure an async operation.
	 */
	async measure<T>(name: string, fn: () => Promise<T>): Promise<T> {
		this.start(name);
		try {
			return await fn();
		} finally {
			this.end(name);
		}
	}

	/**
	 * Measure a sync operation.
	 */
	measureSync<T>(name: string, fn: () => T): T {
		this.start(name);
		try {
			return fn();
		} finally {
			this.end(name);
		}
	}

	/**
	 * Get average render time for a component.
	 */
	getAverageTime(name: string): number | null {
		const times = this.renderTimes.get(name);
		if (!times || times.length === 0) return null;

		return times.reduce((a, b) => a + b, 0) / times.length;
	}

	/**
	 * Get all metrics.
	 */
	getMetrics(): PerformanceMetrics {
		return {
			renderTimes: new Map(this.renderTimes),
			slowOperations: [...this.slowOperations],
			webVitals: this.getWebVitals()
		};
	}

	/**
	 * Get Core Web Vitals (if available).
	 */
	private getWebVitals(): PerformanceMetrics['webVitals'] {
		if (typeof window === 'undefined') return {};

		const vitals: PerformanceMetrics['webVitals'] = {};

		// Try to get navigation timing
		const navigation = performance.getEntriesByType('navigation')[0] as
			| PerformanceNavigationTiming
			| undefined;
		if (navigation) {
			vitals.TTFB = navigation.responseStart - navigation.requestStart;
		}

		// Try to get paint timing
		const paintEntries = performance.getEntriesByType('paint');
		for (const entry of paintEntries) {
			if (entry.name === 'first-contentful-paint') {
				vitals.FCP = entry.startTime;
			}
		}

		return vitals;
	}

	/**
	 * Log a summary of performance metrics.
	 */
	logSummary(): void {
		if (!this.enabled) return;

		console.group('Performance Summary');

		// Render times
		console.group('Render Times (avg)');
		for (const [name, times] of this.renderTimes) {
			const avg = times.reduce((a, b) => a + b, 0) / times.length;
			const max = Math.max(...times);
			console.log(
				`${name}: avg=${avg.toFixed(2)}ms, max=${max.toFixed(2)}ms (${times.length} samples)`
			);
		}
		console.groupEnd();

		// Slow operations
		if (this.slowOperations.length > 0) {
			console.group(`Slow Operations (>${SLOW_THRESHOLD}ms)`);
			for (const op of this.slowOperations.slice(-10)) {
				console.log(`${op.name}: ${op.duration?.toFixed(2)}ms`);
			}
			console.groupEnd();
		}

		// Web Vitals
		const vitals = this.getWebVitals();
		if (Object.keys(vitals).length > 0) {
			console.group('Core Web Vitals');
			if (vitals.TTFB) console.log(`TTFB: ${vitals.TTFB.toFixed(2)}ms`);
			if (vitals.FCP) console.log(`FCP: ${vitals.FCP.toFixed(2)}ms`);
			if (vitals.LCP) console.log(`LCP: ${vitals.LCP.toFixed(2)}ms`);
			console.groupEnd();
		}

		console.groupEnd();
	}

	/**
	 * Clear all metrics.
	 */
	clear(): void {
		this.marks.clear();
		this.renderTimes.clear();
		this.slowOperations = [];
	}
}

// Global performance monitor
export const perfMonitor = new PerformanceMonitor();

/**
 * Decorator for measuring function execution time.
 */
export function measureTime(name?: string) {
	return function <T extends (...args: unknown[]) => unknown>(
		target: T,
		context: ClassMethodDecoratorContext
	) {
		const methodName = name ?? String(context.name);

		return function (this: unknown, ...args: Parameters<T>): ReturnType<T> {
			perfMonitor.start(methodName);
			try {
				const result = target.apply(this, args);

				// Handle async functions
				if (result instanceof Promise) {
					return result.finally(() => perfMonitor.end(methodName)) as ReturnType<T>;
				}

				perfMonitor.end(methodName);
				return result as ReturnType<T>;
			} catch (error) {
				perfMonitor.end(methodName);
				throw error;
			}
		} as T;
	};
}

/**
 * HOF for measuring async function execution.
 */
export function withPerfTracking<TArgs extends unknown[], TResult>(
	name: string,
	fn: (...args: TArgs) => Promise<TResult>
): (...args: TArgs) => Promise<TResult> {
	return async (...args: TArgs): Promise<TResult> => {
		return perfMonitor.measure(name, () => fn(...args));
	};
}

/**
 * Request Animation Frame based render scheduler.
 * Batches multiple updates into single paint.
 */
export class RenderScheduler {
	private pending: Set<() => void> = new Set();
	private frameId: number | null = null;

	schedule(fn: () => void): void {
		this.pending.add(fn);

		if (this.frameId === null) {
			this.frameId = requestAnimationFrame(() => {
				this.frameId = null;
				const callbacks = Array.from(this.pending);
				this.pending.clear();

				perfMonitor.start('batch-render');
				for (const callback of callbacks) {
					callback();
				}
				perfMonitor.end('batch-render');
			});
		}
	}

	cancel(): void {
		if (this.frameId !== null) {
			cancelAnimationFrame(this.frameId);
			this.frameId = null;
		}
		this.pending.clear();
	}
}

export const renderScheduler = typeof window !== 'undefined' ? new RenderScheduler() : null;
