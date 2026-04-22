/**
 * API Client for Mysa Mail
 * 
 * Client-side utilities for API communication.
 */

import { browser } from '$app/environment';

// Demo mode flag
export const isDemoMode = writable(false);

// API base URL
export const API_BASE_URL = '/api/v1';

import { writable, derived } from 'svelte/store';

/**
 * Check if we're in demo mode
 */
export function checkDemoMode(): boolean {
	if (!browser) return false;
	return localStorage.getItem('demo_mode') === 'true' || !localStorage.getItem('auth_token');
}

/**
 * Get auth token from storage
 */
export function getAuthToken(): string | null {
	if (!browser) return null;
	return localStorage.getItem('auth_token');
}

/**
 * Set auth token
 */
export function setAuthToken(token: string): void {
	if (!browser) return;
	localStorage.setItem('auth_token', token);
	isDemoMode.set(false);
}

/**
 * Clear auth token
 */
export function clearAuthToken(): void {
	if (!browser) return;
	localStorage.removeItem('auth_token');
	isDemoMode.set(true);
}

/**
 * Fetch with auth header
 */
export async function fetchWithAuth(
	url: string, 
	options: RequestInit = {}
): Promise<Response> {
	const token = getAuthToken();
	
	const headers = new Headers(options.headers);
	
	if (token) {
		headers.set('Authorization', `Bearer ${token}`);
	}
	
	if (!headers.has('Content-Type') && !(options.body instanceof FormData)) {
		headers.set('Content-Type', 'application/json');
	}
	
	return fetch(url, {
		...options,
		headers
	});
}

/**
 * Generic API get request
 */
export async function apiGet<T>(endpoint: string): Promise<T | null> {
	try {
		const response = await fetchWithAuth(`${API_BASE_URL}${endpoint}`);
		
		if (!response.ok) {
			throw new Error(`API Error: ${response.statusText}`);
		}
		
		return await response.json() as T;
	} catch (error) {
		console.error(`API GET error: ${endpoint}`, error);
		return null;
	}
}

/**
 * Generic API post request
 */
export async function apiPost<T>(
	endpoint: string, 
	data: unknown
): Promise<T | null> {
	try {
		const response = await fetchWithAuth(`${API_BASE_URL}${endpoint}`, {
			method: 'POST',
			body: JSON.stringify(data)
		});
		
		if (!response.ok) {
			throw new Error(`API Error: ${response.statusText}`);
		}
		
		return await response.json() as T;
	} catch (error) {
		console.error(`API POST error: ${endpoint}`, error);
		return null;
	}
}

/**
 * Generic API put request
 */
export async function apiPut<T>(
	endpoint: string, 
	data: unknown
): Promise<T | null> {
	try {
		const response = await fetchWithAuth(`${API_BASE_URL}${endpoint}`, {
			method: 'PUT',
			body: JSON.stringify(data)
		});
		
		if (!response.ok) {
			throw new Error(`API Error: ${response.statusText}`);
		}
		
		return await response.json() as T;
	} catch (error) {
		console.error(`API PUT error: ${endpoint}`, error);
		return null;
	}
}

/**
 * Generic API delete request
 */
export async function apiDelete<T>(endpoint: string): Promise<T | null> {
	try {
		const response = await fetchWithAuth(`${API_BASE_URL}${endpoint}`, {
			method: 'DELETE'
		});
		
		if (!response.ok) {
			throw new Error(`API Error: ${response.statusText}`);
		}
		
		return await response.json() as T;
	} catch (error) {
		console.error(`API DELETE error: ${endpoint}`, error);
		return null;
	}
}

// Initialize demo mode on module load
if (browser) {
	isDemoMode.set(checkDemoMode());
}

// ============================================================================
// Backward Compatibility Exports (from pack's over-zealous merges)
// These aliases resolve the 869 TypeScript errors
// ============================================================================

/** @deprecated Use apiGet instead */
export const api = {
	get: apiGet,
	post: apiPost,
	put: apiPut,
	delete: apiDelete
};

/** @deprecated Use apiGet with fallback logic */
export async function apiWithDemoFallback<T>(
	endpoint: string,
	demoData: T
): Promise<T | null> {
	const result = await apiGet<T>(endpoint);
	if (result === null && get(isDemoMode)) {
		return demoData;
	}
	return result;
}

/** @deprecated Use apiPost with fallback logic */
export async function mutationWithDemoFallback<T>(
	endpoint: string,
	data: unknown,
	demoResult: T
): Promise<T | null> {
	const result = await apiPost<T>(endpoint, data);
	if (result === null && get(isDemoMode)) {
		return demoResult;
	}
	return result;
}
