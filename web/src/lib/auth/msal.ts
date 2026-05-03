// MSAL Client - Microsoft Authentication Library Integration
import {
	PublicClientApplication,
	InteractionRequiredAuthError,
	BrowserAuthError,
	type AccountInfo,
	type AuthenticationResult
} from '@azure/msal-browser';
import {
	msalConfig,
	loginPopupRequest,
	loginRedirectRequest,
	silentRequest,
	graphScopes
} from './config';

let msalInstance: PublicClientApplication | null = null;
let initializationPromise: Promise<void> | null = null;
let msalInitialized = false;

// Token expiry caching for UI display
let cachedTokenExpiry: Date | null = null;
let lastTokenRefresh: Date | null = null;

/** Check if MSAL has been fully initialized */
export function isMsalInitialized(): boolean {
	return msalInitialized && msalInstance !== null;
}

/** Wait for MSAL to be ready - useful for ensuring auth is ready before API calls */
export async function waitForMsal(): Promise<boolean> {
	if (msalInitialized && msalInstance) {
		return true;
	}
	if (initializationPromise) {
		await initializationPromise;
		return msalInitialized;
	}
	return false;
}

/**
 * Token status for UI display
 */
export type TokenStatus = 'valid' | 'expiring' | 'expired' | 'unknown';

/**
 * Token information for UI display
 */
export interface TokenInfo {
	status: TokenStatus;
	expiresAt: Date | null;
	expiresIn: number | null; // seconds until expiry
	lastRefresh: Date | null;
}

/**
 * Initialize the MSAL instance
 * Safe to call multiple times - will only initialize once
 */
export async function initializeMsal(): Promise<PublicClientApplication> {
	// Return existing instance if already initialized
	if (msalInstance) {
		return msalInstance;
	}

	// Wait for existing initialization if in progress
	if (initializationPromise) {
		await initializationPromise;
		return msalInstance!;
	}

	// Start initialization
	initializationPromise = (async () => {
		try {
			msalInstance = new PublicClientApplication(msalConfig);
			await msalInstance.initialize();

			// Handle redirect response if returning from redirect login
			const response = await msalInstance.handleRedirectPromise();
			if (response) {
				console.info('[Auth] Redirect login successful');
				if (response.account) {
					msalInstance.setActiveAccount(response.account);
				}
				updateTokenExpiry(response.accessToken);
			}

			// Mark as fully initialized
			msalInitialized = true;
			console.info('[Auth] MSAL initialized successfully');
		} catch (error) {
			console.error('[Auth] Failed to initialize MSAL:', error);
			msalInitialized = false;
			throw error;
		}
	})();

	await initializationPromise;
	return msalInstance!;
}

/**
 * Get the current MSAL instance (must be initialized first)
 */
export function getMsalInstance(): PublicClientApplication | null {
	return msalInstance;
}

/**
 * Get the currently signed-in account
 */
export function getActiveAccount(): AccountInfo | null {
	if (!msalInstance) return null;

	// Try to get the active account first
	const activeAccount = msalInstance.getActiveAccount();
	if (activeAccount) return activeAccount;

	// Fall back to first account if no active account set
	const accounts = msalInstance.getAllAccounts();
	if (accounts.length > 0) {
		msalInstance.setActiveAccount(accounts[0]);
		return accounts[0];
	}

	return null;
}

/**
 * Check if user is currently authenticated
 */
export function isAuthenticated(): boolean {
	return getActiveAccount() !== null;
}

/**
 * Trigger login flow
 * Tries popup first, falls back to redirect if popup is blocked
 */
export async function login(): Promise<AuthenticationResult | null> {
	const instance = await initializeMsal();

	try {
		// Try popup login first (better UX)
		const response = await instance.loginPopup(loginPopupRequest);

		if (response.account) {
			instance.setActiveAccount(response.account);
			console.info('[Auth] Login successful:', response.account.username);
			updateTokenExpiry(response.accessToken);
		}

		return response;
	} catch (error) {
		// Handle popup blocked - fall back to redirect
		if (error instanceof BrowserAuthError && error.errorCode === 'popup_window_error') {
			console.warn('[Auth] Popup blocked, falling back to redirect');
			await instance.loginRedirect(loginRedirectRequest);
			return null; // Redirect will navigate away
		}

		// Handle user cancelled
		if (error instanceof BrowserAuthError && error.errorCode === 'user_cancelled') {
			console.info('[Auth] User cancelled login');
			return null;
		}

		console.error('[Auth] Login failed:', error);
		throw error;
	}
}

/**
 * Sign out the current user
 */
export async function logout(): Promise<void> {
	const instance = await initializeMsal();
	const account = getActiveAccount();

	if (!account) {
		console.warn('[Auth] No active account to logout');
		return;
	}

	// Clear cached token info
	cachedTokenExpiry = null;
	lastTokenRefresh = null;

	try {
		// Use popup logout (doesn't navigate away)
		await instance.logoutPopup({
			account,
			postLogoutRedirectUri: msalConfig.auth.redirectUri
		});
		console.info('[Auth] Logout successful');
	} catch (error) {
		// Fall back to redirect logout
		if (error instanceof BrowserAuthError && error.errorCode === 'popup_window_error') {
			await instance.logoutRedirect({ account });
			return;
		}
		console.error('[Auth] Logout failed:', error);
		throw error;
	}
}

/**
 * Get an access token for Microsoft Graph API
 * Silently refreshes the token if expired
 */
export async function getAccessToken(): Promise<string | null> {
	const instance = await initializeMsal();
	const account = getActiveAccount();

	if (!account) {
		console.warn('[Auth] No active account, cannot get token');
		return null;
	}

	try {
		// Try silent token acquisition first
		const response = await instance.acquireTokenSilent({
			...silentRequest,
			account
		});

		updateTokenExpiry(response.accessToken);
		return response.accessToken;
	} catch (error) {
		// If silent acquisition fails, try interactive
		if (error instanceof InteractionRequiredAuthError) {
			console.warn('[Auth] Silent token acquisition failed, trying interactive');

			try {
				const response = await instance.acquireTokenPopup({
					scopes: graphScopes,
					account
				});
				updateTokenExpiry(response.accessToken);
				return response.accessToken;
			} catch (popupError) {
				// Fall back to redirect if popup blocked
				if (
					popupError instanceof BrowserAuthError &&
					popupError.errorCode === 'popup_window_error'
				) {
					await instance.acquireTokenRedirect({
						scopes: graphScopes,
						account
					});
					return null;
				}
				throw popupError;
			}
		}

		console.error('[Auth] Failed to get access token:', error);
		throw error;
	}
}

/**
 * Force refresh the access token
 * Use this for manual token refresh from the UI
 */
export async function forceRefreshToken(): Promise<string | null> {
	const instance = await initializeMsal();
	const account = getActiveAccount();

	if (!account) {
		console.warn('[Auth] No active account, cannot refresh token');
		return null;
	}

	console.info('[Auth] Force refreshing token...');

	try {
		const response = await instance.acquireTokenSilent({
			scopes: graphScopes,
			account,
			forceRefresh: true // Force a new token from the server
		});

		updateTokenExpiry(response.accessToken);
		console.info('[Auth] Token refreshed successfully');
		return response.accessToken;
	} catch (error) {
		// If silent refresh fails, try interactive
		if (error instanceof InteractionRequiredAuthError) {
			console.warn('[Auth] Silent refresh failed, trying interactive');

			try {
				const response = await instance.acquireTokenPopup({
					scopes: graphScopes,
					account
				});
				updateTokenExpiry(response.accessToken);
				return response.accessToken;
			} catch (popupError) {
				console.error('[Auth] Interactive refresh failed:', popupError);
				throw popupError;
			}
		}

		console.error('[Auth] Token refresh failed:', error);
		throw error;
	}
}

/**
 * Parse JWT token to extract expiry time
 * @param token - The JWT access token
 * @returns The expiry date or null if parsing fails
 */
export function parseJwtExpiry(token: string): Date | null {
	try {
		// JWT format: header.payload.signature
		const parts = token.split('.');
		if (parts.length !== 3) {
			console.warn('[Auth] Invalid JWT format');
			return null;
		}

		// Decode the payload (second part)
		const base64Url = parts[1];
		const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');

		// Handle padding
		const paddedBase64 = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), '=');

		const payload = JSON.parse(atob(paddedBase64));

		// exp is in seconds since epoch
		if (payload.exp) {
			return new Date(payload.exp * 1000);
		}

		return null;
	} catch (error) {
		console.warn('[Auth] Failed to parse JWT expiry:', error);
		return null;
	}
}

/**
 * Update cached token expiry from a token string
 */
function updateTokenExpiry(token: string): void {
	cachedTokenExpiry = parseJwtExpiry(token);
	lastTokenRefresh = new Date();

	if (cachedTokenExpiry) {
		const expiresIn = Math.round((cachedTokenExpiry.getTime() - Date.now()) / 1000);
		console.info(`[Auth] Token expires in ${Math.round(expiresIn / 60)} minutes`);
	}
}

/**
 * Get current token information for UI display
 */
export function getTokenInfo(): TokenInfo {
	const now = Date.now();

	if (!cachedTokenExpiry) {
		return {
			status: 'unknown',
			expiresAt: null,
			expiresIn: null,
			lastRefresh: lastTokenRefresh
		};
	}

	const expiresIn = Math.round((cachedTokenExpiry.getTime() - now) / 1000);

	// Determine status based on time until expiry
	let status: TokenStatus;
	if (expiresIn <= 0) {
		status = 'expired';
	} else if (expiresIn <= 5 * 60) {
		// 5 minutes
		status = 'expiring';
	} else {
		status = 'valid';
	}

	return {
		status,
		expiresAt: cachedTokenExpiry,
		expiresIn: expiresIn > 0 ? expiresIn : 0,
		lastRefresh: lastTokenRefresh
	};
}

/**
 * Get user profile from the active account
 */
export function getUserProfile(): { id: string; displayName: string; email: string } | null {
	const account = getActiveAccount();

	if (!account) return null;

	return {
		id: account.localAccountId,
		displayName: account.name || account.username.split('@')[0],
		email: account.username
	};
}
