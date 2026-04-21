// Accounts API endpoints
import type { Account, ProviderType } from '$lib/stores/accounts';

export interface AccountsListResponse {
	accounts: Account[];
	defaultAccountId: string | null;
}

export interface OAuthUrlResponse {
	authUrl: string;
	state: string;
	provider: string;
}

export interface AccountResponse {
	success: boolean;
	accountId: string | null;
	message: string;
}

export interface AddMicrosoftAccountRequest {
	accessToken: string;
	refreshToken?: string;
	email?: string;
}

export interface AddGoogleAccountRequest {
	accessToken: string;
	refreshToken?: string;
	email?: string;
}

export interface AddAppleAccountRequest {
	email: string;
	appPassword: string;
	displayName?: string;
}

export interface UnifiedInboxResponse {
	messages: any[];
	total: number;
}

// Default empty responses for demo mode
const emptyAccountsList: AccountsListResponse = { accounts: [], defaultAccountId: null };
const emptyAccountResponse: AccountResponse = { success: false, accountId: null, message: 'Demo mode' };
const emptyOAuthResponse: OAuthUrlResponse = { authUrl: '', state: '', provider: '' };
const emptyUnifiedInbox: UnifiedInboxResponse = { messages: [], total: 0 };

// Simple fetch wrapper - in a real implementation, this would be imported from client.ts
async function apiGet<T>(url: string): Promise<T | null> {
	try {
		const response = await fetch(`/api/v1${url}`, {
			headers: {
				'Content-Type': 'application/json'
			}
		});
		if (!response.ok) return null;
		return await response.json();
	} catch (error) {
		console.error(`API GET ${url} failed:`, error);
		return null;
	}
}

async function apiPost<T>(url: string, data: unknown): Promise<T | null> {
	try {
		const response = await fetch(`/api/v1${url}`, {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json'
			},
			body: JSON.stringify(data)
		});
		if (!response.ok) return null;
		return await response.json();
	} catch (error) {
		console.error(`API POST ${url} failed:`, error);
		return null;
	}
}

async function apiDelete<T>(url: string): Promise<T | null> {
	try {
		const response = await fetch(`/api/v1${url}`, {
			method: 'DELETE',
			headers: {
				'Content-Type': 'application/json'
			}
		});
		if (!response.ok) return null;
		return await response.json();
	} catch (error) {
		console.error(`API DELETE ${url} failed:`, error);
		return null;
	}
}

/**
 * List all connected accounts
 */
export async function listAccounts(): Promise<AccountsListResponse> {
	return (await apiGet<AccountsListResponse>('/accounts')) ?? emptyAccountsList;
}

/**
 * Get Microsoft OAuth URL
 */
export async function getMicrosoftOAuthUrl(state?: string): Promise<OAuthUrlResponse> {
	const params = state ? `?state=${encodeURIComponent(state)}` : '';
	return (await apiGet<OAuthUrlResponse>(`/accounts/oauth/microsoft${params}`)) ?? emptyOAuthResponse;
}

/**
 * Get Google OAuth URL
 */
export async function getGoogleOAuthUrl(state?: string): Promise<OAuthUrlResponse> {
	const params = state ? `?state=${encodeURIComponent(state)}` : '';
	return (await apiGet<OAuthUrlResponse>(`/accounts/oauth/google${params}`)) ?? emptyOAuthResponse;
}

/**
 * Add Microsoft account with tokens
 */
export async function addMicrosoftAccount(request: AddMicrosoftAccountRequest): Promise<AccountResponse> {
	return (await apiPost<AccountResponse>('/accounts/microsoft', {
		access_token: request.accessToken,
		refresh_token: request.refreshToken,
		email: request.email
	})) ?? emptyAccountResponse;
}

/**
 * Add Google account with tokens
 */
export async function addGoogleAccount(request: AddGoogleAccountRequest): Promise<AccountResponse> {
	return (await apiPost<AccountResponse>('/accounts/google', {
		access_token: request.accessToken,
		refresh_token: request.refreshToken,
		email: request.email
	})) ?? emptyAccountResponse;
}

/**
 * Add Apple iCloud account
 */
export async function addAppleAccount(request: AddAppleAccountRequest): Promise<AccountResponse> {
	return (await apiPost<AccountResponse>('/accounts/apple', {
		email: request.email,
		app_password: request.appPassword,
		display_name: request.displayName
	})) ?? emptyAccountResponse;
}

/**
 * Remove an account
 */
export async function removeAccount(accountId: string): Promise<AccountResponse> {
	return (await apiDelete<AccountResponse>(`/accounts/${accountId}`)) ?? emptyAccountResponse;
}

/**
 * Set default account
 */
export async function setDefaultAccount(accountId: string): Promise<AccountResponse> {
	return (await apiPost<AccountResponse>(`/accounts/${accountId}/default`, {})) ?? emptyAccountResponse;
}

/**
 * Verify account is working
 */
export async function verifyAccount(accountId: string): Promise<AccountResponse> {
	return (await apiGet<AccountResponse>(`/accounts/${accountId}/verify`)) ?? emptyAccountResponse;
}

/**
 * Get unified inbox from all accounts
 */
export async function getUnifiedInbox(limit: number = 50): Promise<UnifiedInboxResponse> {
	return (await apiGet<UnifiedInboxResponse>(`/accounts/unified/inbox?limit=${limit}`)) ?? emptyUnifiedInbox;
}

/**
 * Search across all accounts
 */
export async function unifiedSearch(query: string, limit: number = 50): Promise<UnifiedInboxResponse> {
	return (await apiGet<UnifiedInboxResponse>(
		`/accounts/unified/search?q=${encodeURIComponent(query)}&limit=${limit}`
	)) ?? emptyUnifiedInbox;
}
