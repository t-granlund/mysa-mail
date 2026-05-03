/**
 * API Client for Mysa Mail
 *
 * Thin wrapper over fetch() that:
 *  - attaches the auth header,
 *  - serializes query params,
 *  - surfaces a nullable result (null = network/API failure),
 *  - exposes both a functional API (apiGet/apiPost/...) and an
 *    axios-style facade (api.get/post/put/patch/delete).
 *
 * Endpoint modules should prefer the facade when they need query params,
 * and call apiGet/apiPost/... directly for simple cases.
 */

import { browser } from '$app/environment';
import { env } from '$env/dynamic/public';
import { writable, get as storeGet } from 'svelte/store';

// ---------------------------------------------------------------------------
// Public state
// ---------------------------------------------------------------------------

/** True when the app is running without a real backend (no auth token). */
export const isDemoMode = writable(false);
export const demoModeReason = writable<string | null>(null);

const publicApiUrl = (env.PUBLIC_API_URL ?? '')
	.replace(/\/$/, '')
	.replace('http://localhost:', 'http://127.0.0.1:');
export const API_BASE_URL = `${publicApiUrl}/api/v1`;

// ---------------------------------------------------------------------------
// Errors
// ---------------------------------------------------------------------------

/**
 * HTTP-shaped error thrown by the retry layer and matched via instanceof in
 * error-handling utilities. The base `request()` swallows errors and returns
 * null — this class is used by callers that want to re-throw with context.
 */
export class ApiError extends Error {
	constructor(
		message: string,
		public readonly status: number = 0,
		public readonly endpoint?: string,
		public readonly body?: unknown
	) {
		super(message);
		this.name = 'ApiError';
	}

	get isAuthError(): boolean {
		return this.status === 401 || this.status === 403;
	}
	get isNotFound(): boolean {
		return this.status === 404;
	}
	get isValidationError(): boolean {
		return this.status === 400 || this.status === 422;
	}
	get isServerError(): boolean {
		return this.status >= 500 && this.status < 600;
	}
	get isNetworkError(): boolean {
		return this.status === 0;
	}
}

// Re-export RequestOptions so callers can import everything from this module.
export type { RequestOptions } from '$lib/types/api';

// ---------------------------------------------------------------------------
// Demo-mode + auth helpers
// ---------------------------------------------------------------------------

export function checkDemoMode(): boolean {
	if (!browser) return false;
	const enabled =
		localStorage.getItem('demo_mode') === 'true' || !localStorage.getItem('auth_token');
	demoModeReason.set(
		enabled ? 'Demo mode is active because no backend session is connected.' : null
	);
	return enabled;
}

export async function tryReconnect(): Promise<boolean> {
	const connected = !checkDemoMode();
	isDemoMode.set(!connected);
	return connected;
}

export function getAuthToken(): string | null {
	if (!browser) return null;
	return localStorage.getItem('auth_token');
}

export function setAuthToken(token: string): void {
	if (!browser) return;
	localStorage.setItem('auth_token', token);
	isDemoMode.set(false);
}

export function clearAuthToken(): void {
	if (!browser) return;
	localStorage.removeItem('auth_token');
	isDemoMode.set(true);
}

// ---------------------------------------------------------------------------
// Internals
// ---------------------------------------------------------------------------

/** Request-config accepted by the axios-style facade. */
export interface RequestConfig {
	/** Query-string parameters. `undefined` values are dropped. */
	params?: Record<string, unknown>;
	/** Additional headers merged on top of the defaults. */
	headers?: Record<string, string>;
	/** Pass-through to the underlying fetch() signal. */
	signal?: AbortSignal;
}

function buildQueryString(params: Record<string, unknown> | undefined): string {
	if (!params) return '';
	const search = new URLSearchParams();
	for (const [key, value] of Object.entries(params)) {
		if (value === undefined || value === null) continue;
		if (Array.isArray(value)) {
			for (const v of value) search.append(key, String(v));
		} else {
			search.append(key, String(value));
		}
	}
	const q = search.toString();
	return q ? `?${q}` : '';
}

export async function fetchWithAuth(url: string, options: RequestInit = {}): Promise<Response> {
	const token = getAuthToken();
	const headers = new Headers(options.headers);

	if (token) headers.set('Authorization', `Bearer ${token}`);
	if (!headers.has('Content-Type') && !(options.body instanceof FormData)) {
		headers.set('Content-Type', 'application/json');
	}

	return fetch(url, { ...options, headers });
}

async function request<T>(
	method: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE',
	endpoint: string,
	data?: unknown,
	config?: RequestConfig
): Promise<T | null> {
	const url = `${API_BASE_URL}${endpoint}${buildQueryString(config?.params)}`;
	const init: RequestInit = { method, signal: config?.signal };

	if (config?.headers) init.headers = config.headers;
	if (data !== undefined && method !== 'GET' && method !== 'DELETE') {
		init.body = JSON.stringify(data);
	}

	try {
		const response = await fetchWithAuth(url, init);
		if (!response.ok) throw new Error(`API Error: ${response.status} ${response.statusText}`);
		// Some DELETE endpoints return 204 No Content.
		if (response.status === 204) return null;
		return (await response.json()) as T;
	} catch (error) {
		console.error(`API ${method} error: ${endpoint}`, error);
		return null;
	}
}

// ---------------------------------------------------------------------------
// Functional API (preferred for new code)
// ---------------------------------------------------------------------------

export function apiGet<T>(endpoint: string, config?: RequestConfig): Promise<T | null> {
	return request<T>('GET', endpoint, undefined, config);
}

export function apiPost<T>(
	endpoint: string,
	data?: unknown,
	config?: RequestConfig
): Promise<T | null> {
	return request<T>('POST', endpoint, data, config);
}

export function apiPut<T>(
	endpoint: string,
	data?: unknown,
	config?: RequestConfig
): Promise<T | null> {
	return request<T>('PUT', endpoint, data, config);
}

export function apiPatch<T>(
	endpoint: string,
	data?: unknown,
	config?: RequestConfig
): Promise<T | null> {
	return request<T>('PATCH', endpoint, data, config);
}

export function apiDelete<T>(endpoint: string, config?: RequestConfig): Promise<T | null> {
	return request<T>('DELETE', endpoint, undefined, config);
}

// ---------------------------------------------------------------------------
// Axios-style facade (what most endpoint modules use today)
// ---------------------------------------------------------------------------

export const api = {
	get: apiGet,
	post: apiPost,
	put: apiPut,
	patch: apiPatch,
	delete: apiDelete
};

// ---------------------------------------------------------------------------
// Demo-mode helpers
// ---------------------------------------------------------------------------

/** Either a concrete value or a thunk that produces one. */
export type DemoValue<T> = T | (() => T);

function resolveDemo<T>(demo: DemoValue<T>): T {
	return typeof demo === 'function' ? (demo as () => T)() : demo;
}

/**
 * Run a fetch thunk, falling back to demo data when demo mode is active
 * OR when the fetch returned null (offline / unauthenticated).
 *
 * The demo argument accepts either a value or a thunk. Prefer thunks when
 * building demo data is non-trivial.
 */
export async function apiWithDemoFallback<T>(
	fetcher: () => Promise<T | null>,
	demo: DemoValue<T>
): Promise<T> {
	if (storeGet(isDemoMode)) return resolveDemo(demo);
	const result = await fetcher();
	return result ?? resolveDemo(demo);
}

/**
 * Like {@link apiWithDemoFallback} but for mutations. Optionally accepts an
 * undo callback that fires in demo mode (so the UI still feels responsive
 * with no backend).
 */
export async function mutationWithDemoFallback<T>(
	mutator: () => Promise<T | null>,
	demo: DemoValue<T>,
	onUndo?: () => void | Promise<void>
): Promise<T> {
	if (storeGet(isDemoMode)) {
		if (onUndo) await onUndo();
		return resolveDemo(demo);
	}
	const result = await mutator();
	return result ?? resolveDemo(demo);
}

// ---------------------------------------------------------------------------
// Bootstrap
// ---------------------------------------------------------------------------

if (browser) {
	isDemoMode.set(checkDemoMode());
}
