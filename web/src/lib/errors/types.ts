// Mysa Mail - Error Type Definitions
// Comprehensive error types for consistent error handling across the app

// ============================================================================
// Error Codes
// ============================================================================

/** All possible error codes in the application */
export type ErrorCode =
	| 'NETWORK_ERROR'      // No internet / server unreachable
	| 'AUTH_ERROR'         // 401/403 - unauthorized
	| 'NOT_FOUND'          // 404 - resource doesn't exist
	| 'RATE_LIMITED'       // 429 - too many requests
	| 'SERVER_ERROR'       // 500+ - server-side issues
	| 'VALIDATION_ERROR'   // 422 - invalid data
	| 'TIMEOUT_ERROR'      // Request took too long
	| 'ABORT_ERROR'        // Request was cancelled
	| 'UNKNOWN';           // Catch-all for unexpected errors

// ============================================================================
// App Error Interface
// ============================================================================

/** Structured application error */
export interface AppError {
	/** Error code for programmatic handling */
	code: ErrorCode;
	/** User-friendly error message */
	message: string;
	/** Optional technical details (for debugging) */
	details?: unknown;
	/** Whether this error is retryable */
	retryable: boolean;
	/** HTTP status code if applicable */
	status?: number;
	/** Original error object */
	original?: Error;
	/** Timestamp when error occurred */
	timestamp: number;
	/** Endpoint that caused the error (for API errors) */
	endpoint?: string;
}

// ============================================================================
// Form Validation Types
// ============================================================================

/** Single field validation error */
export interface FieldError {
	field: string;
	message: string;
}

/** Form validation result */
export interface ValidationResult {
	valid: boolean;
	errors: FieldError[];
}

/** Validation rule for a single field */
export interface ValidationRule<T = unknown> {
	/** Validate the value, return error message or null if valid */
	validate: (value: T) => string | null;
	/** Optional: only run if condition is met */
	when?: (value: T) => boolean;
}

// ============================================================================
// Retry Configuration
// ============================================================================

/** Configuration for retry logic */
export interface RetryConfig {
	/** Maximum number of retry attempts */
	maxRetries: number;
	/** Base delay in ms (will be multiplied by backoff factor) */
	baseDelay: number;
	/** Exponential backoff multiplier */
	backoffFactor: number;
	/** Maximum delay between retries in ms */
	maxDelay: number;
	/** Custom function to determine if error is retryable */
	isRetryable?: (error: unknown) => boolean;
}

/** State of a retry operation */
export interface RetryState {
	attempt: number;
	maxAttempts: number;
	nextRetryIn: number | null;
	lastError: AppError | null;
}

// ============================================================================
// Loading State Types
// ============================================================================

/** Loading states with timeout awareness */
export type LoadingState = 
	| 'idle'
	| 'loading'
	| 'slow'      // Taking longer than expected
	| 'error'
	| 'success';

/** Configuration for loading with timeout */
export interface LoadingConfig {
	/** Show "slow" state after this many ms */
	slowThreshold: number;
	/** Abort/timeout after this many ms */
	timeout: number;
}

// ============================================================================
// Error Display Props
// ============================================================================

/** Props for error display components */
export interface ErrorDisplayProps {
	error: AppError;
	onRetry?: () => void;
	compact?: boolean;
	showDetails?: boolean;
}

/** Props for error boundary components */
export interface ErrorBoundaryProps {
	fallback?: (error: AppError) => unknown;
	onError?: (error: AppError) => void;
	resetOnPropsChange?: boolean;
}

// ============================================================================
// User-Friendly Error Messages
// ============================================================================

/** Mapping of error codes to user-friendly messages */
export const ERROR_MESSAGES: Record<ErrorCode, string> = {
	NETWORK_ERROR: "Can't connect to the server. Please check your internet connection.",
	AUTH_ERROR: 'Your session has expired. Please sign in again.',
	NOT_FOUND: "We couldn't find what you're looking for.",
	RATE_LIMITED: 'Too many requests. Please wait a moment and try again.',
	SERVER_ERROR: 'Something went wrong on our end. Please try again later.',
	VALIDATION_ERROR: 'Please check your input and try again.',
	TIMEOUT_ERROR: 'The request took too long. Please try again.',
	ABORT_ERROR: 'The request was cancelled.',
	UNKNOWN: 'An unexpected error occurred. Please try again.'
};

/** Get user-friendly message for an error code */
export function getErrorMessage(code: ErrorCode): string {
	return ERROR_MESSAGES[code] ?? ERROR_MESSAGES.UNKNOWN;
}

// ============================================================================
// Error Code Determination
// ============================================================================

/** Determine error code from HTTP status */
export function getErrorCodeFromStatus(status: number): ErrorCode {
	if (status === 0) return 'NETWORK_ERROR';
	if (status === 401 || status === 403) return 'AUTH_ERROR';
	if (status === 404) return 'NOT_FOUND';
	if (status === 422) return 'VALIDATION_ERROR';
	if (status === 429) return 'RATE_LIMITED';
	if (status >= 500) return 'SERVER_ERROR';
	return 'UNKNOWN';
}

/** Check if an error code is retryable */
export function isCodeRetryable(code: ErrorCode): boolean {
	return ['NETWORK_ERROR', 'SERVER_ERROR', 'TIMEOUT_ERROR', 'RATE_LIMITED'].includes(code);
}
