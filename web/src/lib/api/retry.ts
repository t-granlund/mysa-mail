// Mysa Mail - API Retry Wrapper
// Provides automatic retry with exponential backoff for API calls

import { browser } from '$app/environment';
import { api, ApiError, type RequestOptions } from './client';
import {
	type RetryConfig,
	type RetryState,
	toAppError,
	isRetryable,
	calculateRetryDelay,
	isOnline,
	onOnlineChange
} from '$lib/errors';

// ============================================================================
// Default Configuration
// ============================================================================

const DEFAULT_RETRY_CONFIG: RetryConfig = {
	maxRetries: 3,
	baseDelay: 1000,
	backoffFactor: 2,
	maxDelay: 10000
};

const DEFAULT_TIMEOUT = 30000; // 30 seconds
const SLOW_THRESHOLD = 10000; // 10 seconds

// ============================================================================
// Retry Options
// ============================================================================

interface RetryOptions extends Partial<RetryConfig> {
	/** Callback for retry state updates */
	onRetryStateChange?: (state: RetryState) => void;
	/** Callback when request becomes slow */
	onSlow?: () => void;
	/** Timeout in milliseconds */
	timeout?: number;
	/** Slow threshold in milliseconds */
	slowThreshold?: number;
	/** AbortController signal */
	signal?: AbortSignal;
	/** Wait for online before retrying network errors */
	waitForOnline?: boolean;
}

// ============================================================================
// Sleep Helper
// ============================================================================

function sleep(ms: number, signal?: AbortSignal): Promise<void> {
	return new Promise((resolve, reject) => {
		const timeout = setTimeout(resolve, ms);

		if (signal) {
			signal.addEventListener('abort', () => {
				clearTimeout(timeout);
				reject(new DOMException('Aborted', 'AbortError'));
			});
		}
	});
}

// ============================================================================
// Wait for Online Helper
// ============================================================================

function waitForOnline(signal?: AbortSignal): Promise<void> {
	return new Promise((resolve, reject) => {
		if (isOnline()) {
			resolve();
			return;
		}

		const unsubscribe = onOnlineChange((online) => {
			if (online) {
				unsubscribe();
				resolve();
			}
		});

		if (signal) {
			signal.addEventListener('abort', () => {
				unsubscribe();
				reject(new DOMException('Aborted', 'AbortError'));
			});
		}
	});
}

// ============================================================================
// Retry Wrapper
// ============================================================================

/** Execute an API request with retry logic */
async function withRetry<T>(
	requestFn: (signal?: AbortSignal) => Promise<T>,
	options: RetryOptions = {}
): Promise<T> {
	const {
		maxRetries = DEFAULT_RETRY_CONFIG.maxRetries,
		baseDelay = DEFAULT_RETRY_CONFIG.baseDelay,
		backoffFactor = DEFAULT_RETRY_CONFIG.backoffFactor,
		maxDelay = DEFAULT_RETRY_CONFIG.maxDelay,
		onRetryStateChange,
		onSlow,
		timeout = DEFAULT_TIMEOUT,
		slowThreshold = SLOW_THRESHOLD,
		signal: externalSignal,
		waitForOnline: shouldWaitForOnline = true,
		isRetryable: customIsRetryable
	} = options;

	const config: RetryConfig = { maxRetries, baseDelay, backoffFactor, maxDelay };
	let lastError: Error | null = null;

	for (let attempt = 1; attempt <= maxRetries; attempt++) {
		// Create abort controller for this attempt
		const controller = new AbortController();
		let slowTimer: ReturnType<typeof setTimeout> | null = null;
		let timeoutTimer: ReturnType<typeof setTimeout> | null = null;

		// Store abort handler so we can remove it later (prevent memory leak)
		const abortHandler = () => controller.abort();

		// Link to external signal
		if (externalSignal) {
			if (externalSignal.aborted) {
				throw new DOMException('Aborted', 'AbortError');
			}
			externalSignal.addEventListener('abort', abortHandler);
		}

		try {
			// Set up slow detection
			if (onSlow && attempt === 1) {
				slowTimer = setTimeout(onSlow, slowThreshold);
			}

			// Set up timeout
			timeoutTimer = setTimeout(() => {
				controller.abort();
			}, timeout);

			// Execute request
			const result = await requestFn(controller.signal);

			// Clear timers and remove event listener on success
			if (slowTimer) clearTimeout(slowTimer);
			if (timeoutTimer) clearTimeout(timeoutTimer);
			if (externalSignal) externalSignal.removeEventListener('abort', abortHandler);

			return result;
		} catch (error) {
			// Clear timers and remove event listener
			if (slowTimer) clearTimeout(slowTimer);
			if (timeoutTimer) clearTimeout(timeoutTimer);
			if (externalSignal) externalSignal.removeEventListener('abort', abortHandler);

			lastError = error as Error;
			const appError = toAppError(error);

			// Check if aborted by external signal
			if (externalSignal?.aborted) {
				throw error;
			}

			// Check if error is retryable
			const shouldRetry = customIsRetryable
				? customIsRetryable(error)
				: isRetryable(error);

			if (!shouldRetry || attempt === maxRetries) {
				throw error;
			}

			// Calculate delay
			const delay = calculateRetryDelay(attempt, config);

			// Notify of retry state
			if (onRetryStateChange) {
				onRetryStateChange({
					attempt,
					maxAttempts: maxRetries,
					nextRetryIn: delay,
					lastError: appError
				});
			}

			// Wait for online if network error
			if (shouldWaitForOnline && appError.code === 'NETWORK_ERROR' && browser) {
				await waitForOnline(externalSignal);
			}

			// Wait before retry
			await sleep(delay, externalSignal);
		}
	}

	// Should never reach here, but TypeScript needs it
	throw lastError || new Error('Retry failed');
}

// ============================================================================
// Retry-enabled API Client
// ============================================================================

/** API client with automatic retry */
export const retryApi = {
	/** GET request with retry */
	async get<T>(
		endpoint: string,
		options?: RequestOptions,
		retryOptions?: RetryOptions
	): Promise<T | undefined> {
		return withRetry(
			(signal) => api.get<T>(endpoint, { ...options, signal }),
			retryOptions
		);
	},

	/** POST request with retry */
	async post<T>(
		endpoint: string,
		body?: unknown,
		options?: RequestOptions,
		retryOptions?: RetryOptions
	): Promise<T | undefined> {
		return withRetry(
			(signal) => api.post<T>(endpoint, body, { ...options, signal }),
			retryOptions
		);
	},

	/** PUT request with retry */
	async put<T>(
		endpoint: string,
		body?: unknown,
		options?: RequestOptions,
		retryOptions?: RetryOptions
	): Promise<T | undefined> {
		return withRetry(
			(signal) => api.put<T>(endpoint, body, { ...options, signal }),
			retryOptions
		);
	},

	/** PATCH request with retry */
	async patch<T>(
		endpoint: string,
		body?: unknown,
		options?: RequestOptions,
		retryOptions?: RetryOptions
	): Promise<T | undefined> {
		return withRetry(
			(signal) => api.patch<T>(endpoint, body, { ...options, signal }),
			retryOptions
		);
	},

	/** DELETE request with retry - typically returns undefined for 204 responses */
	async delete<T>(
		endpoint: string,
		options?: RequestOptions,
		retryOptions?: RetryOptions
	): Promise<T | undefined> {
		return withRetry(
			(signal) => api.delete<T>(endpoint, { ...options, signal }),
			retryOptions
		);
	}
};

export default retryApi;
export { withRetry };
export type { RetryOptions };
