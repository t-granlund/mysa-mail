/**
 * Auth Module
 *
 * Authentication utilities.
 */

export interface LoginResult {
	account?: {
		localAccountId: string;
		name?: string;
		username: string;
	};
}

export const login = async (): Promise<LoginResult | null> => null;
export const logout = async (): Promise<void> => {};
export const isAuthenticated = (): boolean => false;
export const initializeMsal = async (): Promise<void> => {};
export const isMsalInitialized = (): boolean => false;
export const getActiveAccount = (): LoginResult['account'] | null => null;
export const getUserProfile = () => null as import('$lib/stores/auth').AuthUser | null;
