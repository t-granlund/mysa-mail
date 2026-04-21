// Mysa Mail - Global Error Handler
// Centralized error processing, classification, and UI notification

import { browser } from '$app/environment';
import { goto } from '$app/navigation';
import { ApiError } from '$lib/api/client';
import { toast } from '$lib/stores/toasts';
import {
	type AppError,
	type ErrorCode,
	type RetryConfig,
	type RetryState,
	getErrorCodeFromStatus,
	getErrorMessage,
	isCodeRetryable
} from './types';

// ============================================================================
// Default Configuration
// ============================================================================

const DEFAULT_RETRY_CONFIG: RetryConfig = {
	maxRetries: 3,
	baseDelay: 1000,
	backoffFactor: 2,
	maxDelay: 10000
};

const SLOW_THRESHOLD_MS = 10000; // 10 seconds

// ============================================================================
// Error Classification
// ============================================================================

/** Check if an error is a network error */
export function isNetworkError(error: unknown): boolean {
	if (error instanceof ApiError && error.status === 0) return true;
	if (error instanceof TypeError && error.message.includes('fetch')) return true;
	if (error instanceof TypeError && error.message.includes('network')) return true;
	return false;
}

/** Check if an error is an auth error (401/403) */
export function isAuthError(error: unknown): boolean {
	if (error instanceof ApiError) return error.isAuthError;
	return false;
}

/** Check if an error is a not found error (404) */
export function isNotFoundError(error: unknown): boolean {
	if (error instanceof ApiError) return error.isNotFound;
	return false;
}

/** Check if an error is a validation error (422) */
export function isValidationError(error: unknown): boolean {
	if (error instanceof ApiError) return error.isValidationError;
	return false;
}

/** Check if an error is a server error (5xx) */
export function isServerError(error: unknown): boolean {
	if (error instanceof ApiError) return error.isServerError;
	return false;
}

/** Check if an error is retryable */
export function isRetryable(error: unknown): boolean {
	const appError = toAppError(error);
	return appError.retryable;
}

/** Check if an error is an abort error */
export function isAbortError(error: unknown): boolean {
	return error instanceof DOMException && error.name === 'AbortError';
}

// ============================================================================
// Error Conversion
// ============================================================================

/** Convert any error to a structured AppError */
export function toAppError(error: unknown): AppError {
	// Already an AppError
	if (isAppError(error)) {
		return error;
	}

	// API Error
	if (error instanceof ApiError) {
		const code = getErrorCodeFromStatus(error.status);
		return {
			code,
			message: error.message || getErrorMessage(code),
			details: error.body,
			retryable: isCodeRetryable(code),
			status: error.status,
			original: error,
			timestamp: Date.now(),
			endpoint: error.endpoint
		};
	}

	// Abort Error
	if (isAbortError(error)) {
		return {
			code: 'ABORT_ERROR',
			message: 'Request was cancelled',
			retryable: false,
			original: error as Error,
			timestamp: Date.now()
		};
	}

	// Network Error (TypeError from fetch)
	if (error instanceof TypeError && error.message.includes('fetch')) {
		return {
			code: 'NETWORK_ERROR',
			message: getErrorMessage('NETWORK_ERROR'),
			retryable: true,
			original: error,
			timestamp: Date.now()
		};
	}

	// Generic Error
	if (error instanceof Error) {
		return {
			code: 'UNKNOWN',
			message: error.message || getErrorMessage('UNKNOWN'),
			details: error.stack,
			retryable: false,
			original: error,
			timestamp: Date.now()
		};
	}

	// Unknown error type
	return {
		code: 'UNKNOWN',
		message: String(error) || getErrorMessage('UNKNOWN'),
		details: error,
		retryable: false,
		timestamp: Date.now()
	};
}

/** Type guard for AppError */
export function isAppError(error: unknown): error is AppError {
	return (
		typeof error === 'object' &&
		error !== null &&
		'code' in error &&
		'message' in error &&
		'retryable' in error &&
		'timestamp' in error
	);
}

// ============================================================================
// Global Error Handler
// ============================================================================

interface HandleErrorOptions {
	/** Show a toast notification */
	showToast?: boolean;
	/** Custom message to show instead of default */
	customMessage?: string;
	/** Callback when retry is clicked (shows retry button in toast) */
	onRetry?: () => void;
	/** Redirect to this path on certain errors */
	redirectOnAuth?: string;
	/** Log error to console */
	log?: boolean;
}

/** Global error handler - processes errors and shows appropriate UI */
export function handleError(error: unknown, options: HandleErrorOptions = {}): AppError {
	const {
		showToast = true,
		customMessage,
		onRetry,
		redirectOnAuth = '/login',
		log = true
	} = options;

	const appError = toAppError(error);

	// Don't show UI for aborted requests
	if (appError.code === 'ABORT_ERROR') {
		return appError;
	}

	// Log to console in development
	if (log && browser) {
		console.error('[Error Handler]', {
			code: appError.code,
			message: appError.message,
			details: appError.details,
			endpoint: appError.endpoint,
			original: appError.original
		});
	}

	// Handle auth errors - redirect to login
	if (appError.code === 'AUTH_ERROR' && browser && redirectOnAuth) {
		goto(redirectOnAuth);
		if (showToast) {
			toast.warning('Please sign in to continue');
		}
		return appError;
	}

	// Show toast notification
	if (showToast && browser) {
		const message = customMessage || appError.message;

		if (onRetry && appError.retryable) {
			toast.error(message, {
				action: {
					label: 'Retry',
					onClick: onRetry
				}
			});
		} else {
			toast.error(message);
		}
	}

	return appError;
}

// ============================================================================
// Retry Logic
// ============================================================================

/** Calculate delay for a retry attempt */
export function calculateRetryDelay(attempt: number, config: RetryConfig = DEFAULT_RETRY_CONFIG): number {
	const delay = config.baseDelay * Math.pow(config.backoffFactor, attempt - 1);
	return Math.min(delay, config.maxDelay);
}

/** Sleep for a given number of milliseconds */
function sleep(ms: number): Promise<void> {
	return new Promise((resolve) => setTimeout(resolve, ms));
}

/** Retry a function with exponential backoff */
export async function withRetry<T>(
	fn: () => Promise<T>,
	config: Partial<RetryConfig> = {},
	onStateChange?: (state: RetryState) => void
): Promise<T> {
	const fullConfig = { ...DEFAULT_RETRY_CONFIG, ...config };
	let lastError: AppError | null = null;

	for (let attempt = 1; attempt <= fullConfig.maxRetries; attempt++) {
		try {
			return await fn();
		} catch (error) {
			lastError = toAppError(error);

			// Check if retryable
			const shouldRetry = fullConfig.isRetryable
				? fullConfig.isRetryable(error)
				: lastError.retryable;

			if (!shouldRetry || attempt === fullConfig.maxRetries) {
				throw error;
			}

			// Calculate delay and notify
			const delay = calculateRetryDelay(attempt, fullConfig);
			
			if (onStateChange) {
				onStateChange({
					attempt,
					maxAttempts: fullConfig.maxRetries,
					nextRetryIn: delay,
					lastError
				});
			}

			await sleep(delay);
		}
	}

	// This shouldn't happen, but TypeScript needs it
	throw lastError?.original || new Error('Retry failed');
}

// ============================================================================
// Loading Timeout Handling
// ============================================================================

interface TimeoutResult<T> {
	data?: T;
	timeout: boolean;
	error?: AppError;
}

/** Execute a promise with timeout and slow detection */
export async function withTimeout<T>(
	fn: () => Promise<T>,
	timeoutMs: number = 30000,
	onSlow?: () => void,
	slowThresholdMs: number = SLOW_THRESHOLD_MS
): Promise<TimeoutResult<T>> {
	const controller = new AbortController();
	let slowTimer: ReturnType<typeof setTimeout> | null = null;
	let timeoutTimer: ReturnType<typeof setTimeout> | null = null;

	try {
		// Set up slow detection
		if (onSlow) {
			slowTimer = setTimeout(onSlow, slowThresholdMs);
		}

		// Set up timeout
		const timeoutPromise = new Promise<never>((_, reject) => {
			timeoutTimer = setTimeout(() => {
				controller.abort();
				reject(new Error('Request timeout'));
			}, timeoutMs);
		});

		// Race between the function and timeout
		const data = await Promise.race([fn(), timeoutPromise]);

		return { data, timeout: false };
	} catch (error) {
		if (isAbortError(error) || (error instanceof Error && error.message === 'Request timeout')) {
			return {
				timeout: true,
				error: {
					code: 'TIMEOUT_ERROR',
					message: getErrorMessage('TIMEOUT_ERROR'),
					retryable: true,
					timestamp: Date.now()
				}
			};
		}

		return {
			timeout: false,
			error: toAppError(error)
		};
	} finally {
		if (slowTimer) clearTimeout(slowTimer);
		if (timeoutTimer) clearTimeout(timeoutTimer);
	}
}

// ============================================================================
// Online/Offline Detection
// ============================================================================

let onlineListeners: Set<(online: boolean) => void> = new Set();
let currentOnlineStatus = browser ? navigator.onLine : true;

if (browser) {
	window.addEventListener('online', () => {
		currentOnlineStatus = true;
		onlineListeners.forEach((fn) => fn(true));
	});

	window.addEventListener('offline', () => {
		currentOnlineStatus = false;
		onlineListeners.forEach((fn) => fn(false));
	});
}

/** Check if browser is currently online */
export function isOnline(): boolean {
	return currentOnlineStatus;
}

/** Subscribe to online/offline changes */
export function onOnlineChange(callback: (online: boolean) => void): () => void {
	onlineListeners.add(callback);
	return () => onlineListeners.delete(callback);
}

// ============================================================================
// Optimistic Update Helpers
// ============================================================================

interface OptimisticUpdate<TData, TResult> {
	/** Execute the optimistic update immediately */
	apply: () => TData;
	/** Make the actual API call */
	commit: () => Promise<TResult>;
	/** Rollback if the API call fails */
	rollback: (previousData: TData) => void;
}

/** Execute an optimistic update with automatic rollback on failure */
export async function withOptimisticUpdate<TData, TResult>(
	update: OptimisticUpdate<TData, TResult>,
	options: {
		showErrorToast?: boolean;
		onError?: (error: AppError) => void;
	} = {}
): Promise<TResult> {
	const previousData = update.apply();

	try {
		return await update.commit();
	} catch (error) {
		// Rollback on failure
		update.rollback(previousData);

		const appError = toAppError(error);

		if (options.onError) {
			options.onError(appError);
		}

		if (options.showErrorToast !== false && browser) {
			toast.error('Failed to save changes. Reverted to previous state.');
		}

		throw error;
	}
}
