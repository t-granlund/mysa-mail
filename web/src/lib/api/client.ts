// API Client - Base fetch wrapper with authentication and demo mode fallback
import { browser } from '$app/environment';
import { writable, get } from 'svelte/store';
import { getAccessToken, waitForMsal, forceRefreshToken, isMsalInitialized } from '$lib/auth';

/**
 * Create a timeout AbortSignal (Safari-compatible polyfill).
 * AbortSignal.timeout() is not supported in Safari < 16.
 */
function createTimeoutSignal(ms: number): AbortSignal {
	const controller = new AbortController();
	setTimeout(() => controller.abort(), ms);
	return controller.signal;
}

// Base URL from environment or default to localhost
const BASE_URL = import.meta.env.PUBLIC_API_URL || 'http://localhost:8001';
const API_PREFIX = '/api/v1';

// =============================================================================
// DEMO MODE STATE
// =============================================================================

/** Whether the app is running in demo mode (API unavailable) */
export const isDemoMode = writable<boolean>(false);

/** Reason for demo mode activation */
export const demoModeReason = writable<string>('');

/** Check if we should use demo mode */
function activateDemoMode(reason: string): void {
	isDemoMode.set(true);
	demoModeReason.set(reason);
	if (browser) {
		console.warn(`[API] Demo mode activated: ${reason}`);
	}
}

/** Try to reconnect to real API */
export async function tryReconnect(): Promise<boolean> {
	try {
		const response = await fetch(`${BASE_URL}/health`, {
			method: 'GET',
			signal: createTimeoutSignal(5000)
		});
		if (response.ok) {
			isDemoMode.set(false);
			demoModeReason.set('');
			return true;
		}
	} catch {
		// Still can't connect
	}
	return false;
}

// =============================================================================
// API ERROR
// =============================================================================

/** API Error with typed structure */
/** Type guard for error responses with detail field */
function hasDetail(body: unknown): body is { detail: unknown } {
	return typeof body === 'object' && body !== null && 'detail' in body;
}

/** API Error with typed structure */
export class ApiError extends Error {
	constructor(
		public readonly status: number,
		public readonly statusText: string,
		public readonly body: unknown,
		public readonly endpoint: string
	) {
		const message = hasDetail(body) ? String(body.detail) : `${status} ${statusText}`;
		super(message);
		this.name = 'ApiError';
	}

	/** Check if error is an authentication error */
	get isAuthError(): boolean {
		return this.status === 401 || this.status === 403;
	}

	/** Check if error is a not found error */
	get isNotFound(): boolean {
		return this.status === 404;
	}

	/** Check if error is a validation error */
	get isValidationError(): boolean {
		return this.status === 422;
	}

	/** Check if error is a server error */
	get isServerError(): boolean {
		return this.status >= 500;
	}

	/** Check if error is a network error (can't reach server) */
	get isNetworkError(): boolean {
		return this.status === 0;
	}
}

// =============================================================================
// REQUEST OPTIONS
// =============================================================================

/** Request options */
export interface RequestOptions {
	params?: Record<string, string | number | boolean | undefined>;
	headers?: Record<string, string>;
	signal?: AbortSignal;
	skipAuth?: boolean;
	/** If true, don't fall back to demo mode on failure */
	skipDemoFallback?: boolean;
	/** Internal flag to prevent infinite retry loops */
	_isRetry?: boolean;
}

/** Build URL with query parameters */
function buildUrl(endpoint: string, params?: RequestOptions['params']): string {
	const url = new URL(`${API_PREFIX}${endpoint}`, BASE_URL);

	if (params) {
		Object.entries(params).forEach(([key, value]) => {
			if (value !== undefined && value !== null) {
				url.searchParams.append(key, String(value));
			}
		});
	}

	return url.toString();
}

// =============================================================================
// CORE REQUEST FUNCTION
// =============================================================================

/**
 * Get an access token, waiting for MSAL to be ready if needed.
 * This prevents race conditions where API calls happen before auth is initialized.
 */
async function getAuthToken(): Promise<string | null> {
	if (!browser) return null;
	
	// If MSAL isn't initialized yet, wait for it (with timeout)
	if (!isMsalInitialized()) {
		console.info('[API] Waiting for MSAL to initialize...');
		const ready = await Promise.race([
			waitForMsal(),
			new Promise<boolean>(resolve => setTimeout(() => resolve(false), 5000))
		]);
		
		if (!ready) {
			console.warn('[API] MSAL initialization timeout - proceeding without auth');
			return null;
		}
	}
	
	try {
		return await getAccessToken();
	} catch (error) {
		console.warn('[API] Failed to get access token:', error);
		return null;
	}
}

/** Make an authenticated request */
async function request<T>(
	method: string,
	endpoint: string,
	body?: unknown,
	options: RequestOptions = {}
): Promise<T | undefined> {
	const { params, headers: customHeaders, signal, skipAuth, _isRetry } = options;

	// Build headers
	const headers: Record<string, string> = {
		'Content-Type': 'application/json',
		'Accept': 'application/json',
		...customHeaders
	};

	// Add auth token if in browser and not skipping auth
	if (browser && !skipAuth) {
		const token = await getAuthToken();
		if (token) {
			headers['Authorization'] = `Bearer ${token}`;
		} else {
			console.warn(`[API] No auth token available for ${method} ${endpoint}`);
		}
	}

	const url = buildUrl(endpoint, params);

	try {
		const response = await fetch(url, {
			method,
			headers,
			body: body ? JSON.stringify(body) : undefined,
			signal,
			credentials: 'include'
		});

		// Handle non-OK responses
		if (!response.ok) {
			let errorBody: unknown;
			try {
				errorBody = await response.json();
			} catch {
				errorBody = await response.text();
			}
			
			// Handle 401 with token refresh retry (once only)
			if (response.status === 401 && !skipAuth && !_isRetry && browser) {
				console.info('[API] Got 401, attempting token refresh and retry...');
				try {
					const newToken = await forceRefreshToken();
					if (newToken) {
						// Retry the request with new token
						return request<T>(method, endpoint, body, { ...options, _isRetry: true });
					}
				} catch (refreshError) {
					console.warn('[API] Token refresh failed:', refreshError);
				}
			}
			
			throw new ApiError(response.status, response.statusText, errorBody, endpoint);
		}

		// Handle empty responses (204 No Content)
		if (response.status === 204) {
			return undefined;
		}

		// Parse JSON response
		return await response.json();
	} catch (error) {
		// Re-throw ApiErrors
		if (error instanceof ApiError) {
			throw error;
		}

		// Handle network errors
		if (error instanceof TypeError && error.message.includes('fetch')) {
			throw new ApiError(0, 'Network Error', 'Unable to connect to server', endpoint);
		}

		// Handle abort errors
		if (error instanceof DOMException && error.name === 'AbortError') {
			throw error;
		}

		// Wrap other errors
		throw new ApiError(0, 'Unknown Error', String(error), endpoint);
	}
}

// =============================================================================
// API CLIENT WITH DEMO MODE FALLBACK
// =============================================================================

/** API client with typed methods */
export const api = {
	/** GET request */
	get<T>(endpoint: string, options?: RequestOptions): Promise<T | undefined> {
		return request<T>('GET', endpoint, undefined, options);
	},

	/** POST request */
	post<T>(endpoint: string, body?: unknown, options?: RequestOptions): Promise<T | undefined> {
		return request<T>('POST', endpoint, body, options);
	},

	/** PUT request */
	put<T>(endpoint: string, body?: unknown, options?: RequestOptions): Promise<T | undefined> {
		return request<T>('PUT', endpoint, body, options);
	},

	/** PATCH request */
	patch<T>(endpoint: string, body?: unknown, options?: RequestOptions): Promise<T | undefined> {
		return request<T>('PATCH', endpoint, body, options);
	},

	/** DELETE request - typically returns undefined for 204 responses */
	delete<T>(endpoint: string, options?: RequestOptions): Promise<T | undefined> {
		return request<T>('DELETE', endpoint, undefined, options);
	}
};

// =============================================================================
// DEMO-AWARE API WRAPPER
// =============================================================================

/**
 * Wrapper that tries the real API first, then falls back to demo data.
 * Use this for GET requests where demo data is available.
 * Handles:
 * - 204 (no content) responses
 * - Empty paginated responses { items: [], total: 0 }
 * - Network/server errors
 */
export async function apiWithDemoFallback<T>(
	apiCall: () => Promise<T | undefined>,
	demoData: T | (() => T),
	options?: { skipDemoFallback?: boolean }
): Promise<T> {
	if (import.meta.env.DEV) {
		console.log('[apiWithDemoFallback] Called, isDemoMode:', get(isDemoMode));
	}
	
	// Helper to get demo data (handles both direct values and functions)
	const getDemoData = (): T => {
		if (import.meta.env.DEV) {
			console.log('[apiWithDemoFallback] Getting demo data');
		}
		return typeof demoData === 'function' ? (demoData as () => T)() : demoData;
	};

	// If already in demo mode and not skipping fallback, return demo data immediately
	if (get(isDemoMode) && !options?.skipDemoFallback) {
		console.log('[apiWithDemoFallback] Already in demo mode, returning demo data immediately');
		return getDemoData();
	}

	try {
		const result = await apiCall();
		
		// If API returned undefined (204 no content), use demo data as fallback
		if (result === undefined) {
			console.info('[API] Undefined response, using demo data');
			return getDemoData();
		}
		
		// CRITICAL FIX: If result is a paginated response with empty items, use demo data
		// This handles cases where API returns { items: [], total: 0 } which is technically
		// "successful" but means the user has no real data yet
		if (result && typeof result === 'object' && 'items' in result) {
			const paginatedResult = result as { items?: unknown[] };
			if (!paginatedResult.items || paginatedResult.items.length === 0) {
				console.info('[API] Empty paginated response, using demo data');
				return getDemoData();
			}
		}
		
		// CRITICAL FIX: If result is an empty array, use demo data
		if (Array.isArray(result) && result.length === 0) {
			console.info('[API] Empty array response, using demo data');
			return getDemoData();
		}
		
		return result;
	} catch (error) {
		if (error instanceof ApiError) {
			// Network error or server error - fall back to demo mode
			if (error.isNetworkError || error.isServerError) {
				const reason = error.isNetworkError
					? 'Cannot connect to backend server'
					: `Server error: ${error.status}`;
				activateDemoMode(reason);
				return getDemoData();
			}
			
			// For 401/403 errors, also fall back to demo data (user not authenticated)
			if (error.isAuthError) {
				console.info('[API] Auth error, using demo data');
				activateDemoMode('Authentication required');
				return getDemoData();
			}
		}
		
		// For any other error, fall back to demo data rather than crashing
		console.warn('[API] Unexpected error, using demo data:', error);
		return getDemoData();
	}
}

/**
 * For mutations (POST/PUT/DELETE) in demo mode, simulate success.
 * Returns the provided mock response.
 * Handles 204 (no content) responses by returning the mock response.
 */
export async function mutationWithDemoFallback<T>(
	apiCall: () => Promise<T | undefined>,
	mockResponse: T
): Promise<T> {
	if (get(isDemoMode)) {
		// Simulate network delay
		await new Promise((resolve) => setTimeout(resolve, 300));
		return mockResponse;
	}

	try {
		const result = await apiCall();
		// If API returned undefined (204 no content), use mock response
		if (result === undefined) {
			return mockResponse;
		}
		return result;
	} catch (error) {
		if (error instanceof ApiError && (error.isNetworkError || error.isServerError)) {
			activateDemoMode(error.isNetworkError ? 'Cannot connect to backend' : `Server error: ${error.status}`);
			await new Promise((resolve) => setTimeout(resolve, 300));
			return mockResponse;
		}
		throw error;
	}
}

export default api;
