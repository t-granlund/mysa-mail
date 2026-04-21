// MSAL Configuration for Microsoft Authentication
// Supports environment-specific configurations (dev vs prod)
import type { Configuration, PopupRequest, RedirectRequest } from '@azure/msal-browser';
import {
	PUBLIC_AZURE_CLIENT_ID,
	PUBLIC_AZURE_CLIENT_ID_DEV,
	PUBLIC_AZURE_TENANT_ID,
	PUBLIC_REDIRECT_URI
} from '$env/static/public';

/**
 * Detect environment based on:
 * 1. Vite's DEV mode
 * 2. Hostname containing 'dev' or 'localhost'
 * 3. Window location check (for SSR safety)
 */
function detectEnvironment(): 'development' | 'production' {
	// Check Vite's DEV mode first
	if (import.meta.env.DEV) {
		return 'development';
	}

	// Check hostname for dev indicators (browser-only)
	if (typeof window !== 'undefined') {
		const hostname = window.location.hostname;
		if (
			hostname === 'localhost' ||
			hostname.includes('127.0.0.1') ||
			hostname.includes('dev.') ||
			hostname.includes('-dev')
		) {
			return 'development';
		}
	}

	return 'production';
}

export const currentEnvironment = detectEnvironment();
export const isDevelopment = currentEnvironment === 'development';

/**
 * Environment-specific auth configurations
 * Each environment can have its own Azure AD app registration
 */
export interface EnvironmentConfig {
	clientId: string;
	redirectUri: string;
	postLogoutRedirectUri: string;
}

// Check if dev client ID is actually set (not just empty string)
const hasDevClientId = PUBLIC_AZURE_CLIENT_ID_DEV && PUBLIC_AZURE_CLIENT_ID_DEV.trim().length > 0;

export const AUTH_CONFIG: Record<'development' | 'production', EnvironmentConfig> = {
	development: {
		// Use dev client ID if available, otherwise fall back to main
		clientId: hasDevClientId ? PUBLIC_AZURE_CLIENT_ID_DEV : (PUBLIC_AZURE_CLIENT_ID || ''),
		redirectUri: PUBLIC_REDIRECT_URI || 'http://localhost:5173',
		postLogoutRedirectUri: (PUBLIC_REDIRECT_URI || 'http://localhost:5173') + '/login'
	},
	production: {
		clientId: PUBLIC_AZURE_CLIENT_ID || '',
		redirectUri: PUBLIC_REDIRECT_URI || 'https://mysa-mail.vercel.app',
		postLogoutRedirectUri: PUBLIC_REDIRECT_URI
			? `${PUBLIC_REDIRECT_URI}/login`
			: 'https://mysa-mail.vercel.app/login'
	}
};

// Select config based on detected environment
const envConfig = AUTH_CONFIG[currentEnvironment];

// Extract values for backward compatibility
const clientId = envConfig.clientId;
const tenantId = PUBLIC_AZURE_TENANT_ID || 'common';
const redirectUri = envConfig.redirectUri;

// Validate required config
if (!clientId && typeof window !== 'undefined') {
	console.warn(
		`[Auth] PUBLIC_AZURE_CLIENT_ID${isDevelopment ? '_DEV' : ''} is not set. Authentication will not work.`
	);
	console.info(`[Auth] Current environment: ${currentEnvironment}`);
}

/**
 * MSAL Configuration
 * @see https://learn.microsoft.com/en-us/azure/active-directory/develop/msal-js-initializing-client-applications
 */
export const msalConfig: Configuration = {
	auth: {
		clientId,
		authority: `https://login.microsoftonline.com/${tenantId}`,
		redirectUri,
		postLogoutRedirectUri: envConfig.postLogoutRedirectUri,
		navigateToLoginRequestUrl: true
	},
	cache: {
		// sessionStorage is more secure but doesn't persist across tabs
		// localStorage persists but is less secure
		cacheLocation: 'sessionStorage',
		storeAuthStateInCookie: false
	},
	system: {
		loggerOptions: {
			logLevel: import.meta.env.DEV ? 3 : 0, // 3 = Info in dev, 0 = Error in prod
			loggerCallback: (level: number, message: string, containsPii: boolean) => {
				if (containsPii) return;
				if (import.meta.env.DEV) {
					const logFn = level === 0 ? console.error : level === 1 ? console.warn : console.info;
					logFn(`[MSAL] ${message}`);
				}
			}
		},
		allowNativeBroker: false
	}
};

/**
 * Scopes required for Microsoft Graph API access
 * - User.Read: Basic profile info
 * - Mail.Read: Read emails
 * - Mail.ReadWrite: Read and modify emails (move, delete, etc.)
 */
export const graphScopes = ['User.Read', 'Mail.Read', 'Mail.ReadWrite'];

/**
 * Request configuration for popup login
 * Using PKCE flow by default (more secure than implicit)
 */
export const loginPopupRequest: PopupRequest = {
	scopes: graphScopes,
	prompt: 'select_account'
};

/**
 * Request configuration for redirect login (fallback)
 */
export const loginRedirectRequest: RedirectRequest = {
	scopes: graphScopes,
	prompt: 'select_account'
};

/**
 * Request for silent token acquisition
 */
export const silentRequest = {
	scopes: graphScopes,
	forceRefresh: false
};

/**
 * Log current auth configuration (for debugging)
 */
export function logAuthConfig(): void {
	if (typeof window !== 'undefined') {
		console.group('[Auth] Configuration');
		console.log('Environment:', currentEnvironment);
		console.log('Client ID:', clientId ? `${clientId.substring(0, 8)}...` : 'NOT SET');
		console.log('Tenant:', tenantId);
		console.log('Redirect URI:', redirectUri);
		console.groupEnd();
	}
}
