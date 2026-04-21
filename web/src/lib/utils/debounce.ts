// Debounce and Throttle Utilities for Mysa Mail

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyFunction = (...args: any[]) => any;

/**
 * Creates a debounced version of a function that delays invocation
 * until after `delay` milliseconds have elapsed since the last call.
 * 
 * @example
 * const debouncedSearch = debounce((query: string) => search(query), 300);
 */
export function debounce<T extends AnyFunction>(
	fn: T,
	delay: number
): ((...args: Parameters<T>) => void) & { cancel: () => void; flush: () => void } {
	let timeoutId: ReturnType<typeof setTimeout> | null = null;
	let lastArgs: Parameters<T> | null = null;

	const debouncedFn = (...args: Parameters<T>) => {
		lastArgs = args;
		if (timeoutId) {
			clearTimeout(timeoutId);
		}
		timeoutId = setTimeout(() => {
			timeoutId = null;
			if (lastArgs) {
				fn(...lastArgs);
				lastArgs = null;
			}
		}, delay);
	};

	debouncedFn.cancel = () => {
		if (timeoutId) {
			clearTimeout(timeoutId);
			timeoutId = null;
		}
		lastArgs = null;
	};

	debouncedFn.flush = () => {
		if (timeoutId && lastArgs) {
			clearTimeout(timeoutId);
			timeoutId = null;
			fn(...lastArgs);
			lastArgs = null;
		}
	};

	return debouncedFn;
}

/**
 * Creates a throttled version of a function that only invokes `fn`
 * at most once per `delay` milliseconds.
 * 
 * @example
 * const throttledScroll = throttle(() => updatePosition(), 100);
 */
export function throttle<T extends AnyFunction>(
	fn: T,
	delay: number,
	options: { leading?: boolean; trailing?: boolean } = {}
): ((...args: Parameters<T>) => void) & { cancel: () => void } {
	const { leading = true, trailing = true } = options;
	let timeoutId: ReturnType<typeof setTimeout> | null = null;
	let lastArgs: Parameters<T> | null = null;
	let lastCallTime: number | null = null;

	const throttledFn = (...args: Parameters<T>) => {
		const now = Date.now();
		const timeSinceLastCall = lastCallTime ? now - lastCallTime : delay + 1;

		if (timeSinceLastCall >= delay) {
			// Enough time has passed, call immediately if leading is true
			if (leading) {
				lastCallTime = now;
				fn(...args);
			} else {
				lastArgs = args;
				if (!timeoutId && trailing) {
					timeoutId = setTimeout(() => {
						timeoutId = null;
						lastCallTime = Date.now();
						if (lastArgs) {
							fn(...lastArgs);
							lastArgs = null;
						}
					}, delay);
				}
			}
		} else {
			// Not enough time has passed, schedule trailing call
			lastArgs = args;
			if (!timeoutId && trailing) {
				const remainingTime = delay - timeSinceLastCall;
				timeoutId = setTimeout(() => {
					timeoutId = null;
					lastCallTime = Date.now();
					if (lastArgs) {
						fn(...lastArgs);
						lastArgs = null;
					}
				}, remainingTime);
			}
		}
	};

	throttledFn.cancel = () => {
		if (timeoutId) {
			clearTimeout(timeoutId);
			timeoutId = null;
		}
		lastArgs = null;
		lastCallTime = null;
	};

	return throttledFn;
}

/**
 * Creates a debounced function that immediately invokes on the first call (leading edge)
 * and then debounces subsequent calls.
 * 
 * @example
 * const debouncedClick = debounceLeading(() => handleClick(), 300);
 */
export function debounceLeading<T extends AnyFunction>(
	fn: T,
	delay: number
): (...args: Parameters<T>) => void {
	let timeoutId: ReturnType<typeof setTimeout> | null = null;
	let hasLeadingCall = false;

	return (...args: Parameters<T>) => {
		if (!hasLeadingCall) {
			hasLeadingCall = true;
			fn(...args);
		}

		if (timeoutId) {
			clearTimeout(timeoutId);
		}

		timeoutId = setTimeout(() => {
			hasLeadingCall = false;
			timeoutId = null;
		}, delay);
	};
}

/**
 * Creates a function that only executes after it has stopped being called
 * for `delay` milliseconds, but also guarantees execution at least every `maxWait` milliseconds.
 * 
 * @example
 * const debouncedResize = debounceWithMaxWait(() => recalculate(), 100, 1000);
 */
export function debounceWithMaxWait<T extends AnyFunction>(
	fn: T,
	delay: number,
	maxWait: number
): (...args: Parameters<T>) => void {
	let timeoutId: ReturnType<typeof setTimeout> | null = null;
	let maxWaitTimeoutId: ReturnType<typeof setTimeout> | null = null;
	let lastArgs: Parameters<T> | null = null;

	const invoke = () => {
		if (timeoutId) {
			clearTimeout(timeoutId);
			timeoutId = null;
		}
		if (maxWaitTimeoutId) {
			clearTimeout(maxWaitTimeoutId);
			maxWaitTimeoutId = null;
		}
		if (lastArgs) {
			fn(...lastArgs);
			lastArgs = null;
		}
	};

	return (...args: Parameters<T>) => {
		lastArgs = args;

		if (timeoutId) {
			clearTimeout(timeoutId);
		}
		timeoutId = setTimeout(invoke, delay);

		// Set max wait timeout if not already set
		if (!maxWaitTimeoutId) {
			maxWaitTimeoutId = setTimeout(invoke, maxWait);
		}
	};
}

/**
 * Creates an async debounced function that returns a promise resolving
 * to the result of the debounced function call.
 * 
 * @example
 * const debouncedFetch = debounceAsync(async (query) => await fetchResults(query), 300);
 */
export function debounceAsync<T extends (...args: unknown[]) => Promise<unknown>>(
	fn: T,
	delay: number
): (...args: Parameters<T>) => Promise<Awaited<ReturnType<T>>> {
	let timeoutId: ReturnType<typeof setTimeout> | null = null;
	let pendingPromise: {
		resolve: (value: Awaited<ReturnType<T>>) => void;
		reject: (error: unknown) => void;
	} | null = null;

	return (...args: Parameters<T>): Promise<Awaited<ReturnType<T>>> => {
		if (timeoutId) {
			clearTimeout(timeoutId);
		}

		return new Promise((resolve, reject) => {
			// Store the latest promise handlers
			pendingPromise = { resolve, reject };

			timeoutId = setTimeout(async () => {
				timeoutId = null;
				try {
					const result = await fn(...args);
					if (pendingPromise) {
						pendingPromise.resolve(result as Awaited<ReturnType<T>>);
						pendingPromise = null;
					}
				} catch (error) {
					if (pendingPromise) {
						pendingPromise.reject(error);
						pendingPromise = null;
					}
				}
			}, delay);
		});
	};
}
