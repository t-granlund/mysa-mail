// Accounts API endpoints
import { api } from '../client';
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
const emptyAccountResponse: AccountResponse = {
	success: false,
	accountId: null,
	message: 'Demo mode'
};
const emptyOAuthResponse: OAuthUrlResponse = { authUrl: '', state: '', provider: '' };
const emptyUnifiedInbox: UnifiedInboxResponse = { messages: [], total: 0 };

/**
 * List all connected accounts
 */
export async function listAccounts(): Promise<AccountsListResponse> {
	return (await api.get<AccountsListResponse>('/accounts')) ?? emptyAccountsList;
}

/**
 * Get Microsoft OAuth URL
 */
export async function getMicrosoftOAuthUrl(state?: string): Promise<OAuthUrlResponse> {
	const params = state ? `?state=${encodeURIComponent(state)}` : '';
	return (
		(await api.get<OAuthUrlResponse>(`/accounts/oauth/microsoft${params}`)) ?? emptyOAuthResponse
	);
}

/**
 * Get Google OAuth URL
 */
export async function getGoogleOAuthUrl(state?: string): Promise<OAuthUrlResponse> {
	const params = state ? `?state=${encodeURIComponent(state)}` : '';
	return (await api.get<OAuthUrlResponse>(`/accounts/oauth/google${params}`)) ?? emptyOAuthResponse;
}

/**
 * Add Microsoft account with tokens
 */
export async function addMicrosoftAccount(
	request: AddMicrosoftAccountRequest
): Promise<AccountResponse> {
	return (
		(await api.post<AccountResponse>('/accounts/microsoft', {
			access_token: request.accessToken,
			refresh_token: request.refreshToken,
			email: request.email
		})) ?? emptyAccountResponse
	);
}

/**
 * Add Google account with tokens
 */
export async function addGoogleAccount(request: AddGoogleAccountRequest): Promise<AccountResponse> {
	return (
		(await api.post<AccountResponse>('/accounts/google', {
			access_token: request.accessToken,
			refresh_token: request.refreshToken,
			email: request.email
		})) ?? emptyAccountResponse
	);
}

/**
 * Add Apple iCloud account
 */
export async function addAppleAccount(request: AddAppleAccountRequest): Promise<AccountResponse> {
	return (
		(await api.post<AccountResponse>('/accounts/apple', {
			email: request.email,
			app_password: request.appPassword,
			display_name: request.displayName
		})) ?? emptyAccountResponse
	);
}

/**
 * Remove an account
 */
export async function removeAccount(accountId: string): Promise<AccountResponse> {
	return (await api.delete<AccountResponse>(`/accounts/${accountId}`)) ?? emptyAccountResponse;
}

/**
 * Set default account
 */
export async function setDefaultAccount(accountId: string): Promise<AccountResponse> {
	return (
		(await api.post<AccountResponse>(`/accounts/${accountId}/default`, {})) ?? emptyAccountResponse
	);
}

/**
 * Verify account is working
 */
export async function verifyAccount(accountId: string): Promise<AccountResponse> {
	return (await api.get<AccountResponse>(`/accounts/${accountId}/verify`)) ?? emptyAccountResponse;
}

/**
 * Get unified inbox from all accounts
 */
export async function getUnifiedInbox(limit: number = 50): Promise<UnifiedInboxResponse> {
	return (
		(await api.get<UnifiedInboxResponse>(`/accounts/unified/inbox?limit=${limit}`)) ??
		emptyUnifiedInbox
	);
}

/**
 * Search across all accounts
 */
export async function unifiedSearch(
	query: string,
	limit: number = 50
): Promise<UnifiedInboxResponse> {
	return (
		(await api.get<UnifiedInboxResponse>(
			`/accounts/unified/search?q=${encodeURIComponent(query)}&limit=${limit}`
		)) ?? emptyUnifiedInbox
	);
}
