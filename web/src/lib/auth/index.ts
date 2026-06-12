/**
 * Auth Module
 *
 * Barrel exports for the real MSAL integration. This file used to contain
 * no-op stubs, which made the login button look useful while doing exactly
 * nothing. Rude.
 */

export type { TokenInfo, TokenStatus } from './msal';
export {
	forceRefreshToken,
	getAccessToken,
	getActiveAccount,
	getMsalInstance,
	getTokenInfo,
	getUserProfile,
	initializeMsal,
	isAuthenticated,
	isMsalInitialized,
	login,
	logout,
	parseJwtExpiry,
	waitForMsal
} from './msal';
export {
	AUTH_CONFIG,
	currentEnvironment,
	graphScopes,
	isDevelopment,
	logAuthConfig,
	msalConfig
} from './config';
