// Auth module exports
export {
	msalConfig,
	graphScopes,
	loginPopupRequest,
	loginRedirectRequest,
	AUTH_CONFIG,
	currentEnvironment,
	isDevelopment,
	logAuthConfig,
	type EnvironmentConfig
} from './config';

export {
	initializeMsal,
	getMsalInstance,
	getActiveAccount,
	isAuthenticated,
	isMsalInitialized,
	waitForMsal,
	login,
	logout,
	getAccessToken,
	getUserProfile,
	forceRefreshToken,
	parseJwtExpiry,
	getTokenInfo,
	type TokenStatus,
	type TokenInfo
} from './msal';
