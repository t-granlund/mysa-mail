// Mysa Mail - Error Handling Module
// Centralized exports for all error handling utilities

// ============================================================================
// Type Exports
// ============================================================================

export type {
	ErrorCode,
	AppError,
	FieldError,
	ValidationResult,
	ValidationRule,
	RetryConfig,
	RetryState,
	LoadingState,
	LoadingConfig,
	ErrorDisplayProps,
	ErrorBoundaryProps
} from './types';

export {
	ERROR_MESSAGES,
	getErrorMessage,
	getErrorCodeFromStatus,
	isCodeRetryable
} from './types';

// ============================================================================
// Error Handler Exports
// ============================================================================

export {
	// Classification functions
	isNetworkError,
	isAuthError,
	isNotFoundError,
	isValidationError,
	isServerError,
	isRetryable,
	isAbortError,
	isAppError,
	// Conversion
	toAppError,
	// Global handler
	handleError,
	// Retry logic
	calculateRetryDelay,
	withRetry,
	// Timeout handling
	withTimeout,
	// Online/offline
	isOnline,
	onOnlineChange,
	// Optimistic updates
	withOptimisticUpdate
} from './handler';

// ============================================================================
// Validation Exports
// ============================================================================

export {
	// Rule builders
	required,
	minLength,
	maxLength,
	email,
	pattern,
	range,
	min,
	max,
	custom,
	matches,
	url,
	// Validation execution
	validateField,
	validateForm,
	getFieldError,
	hasFieldError,
	focusFirstError,
	// Reactive form helper
	createFormState
} from './validation';

export type { ValidationSchema } from './validation';
