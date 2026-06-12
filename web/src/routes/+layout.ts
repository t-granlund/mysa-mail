// Layout Load Function - Initialize auth on app start
import { browser } from '$app/environment';
import type { LayoutLoad } from './$types';

export const load: LayoutLoad = async () => {
	if (browser) {
		// Dynamically import MSAL to avoid SSR issues
		const { initializeMsal, getActiveAccount, getUserProfile } = await import('$lib/auth');
		const { authStore } = await import('$lib/stores');

		try {
			// Initialize MSAL
			await initializeMsal();

			// Check for existing session
			const account = getActiveAccount();
			if (account) {
				const profile = getUserProfile();
				if (profile && 'id' in profile && 'displayName' in profile) {
					authStore.setUser(profile as any);
				}
			}
		} catch (error) {
			console.error('[Layout] Failed to initialize auth:', error);
		} finally {
			authStore.setInitialized();
		}
	}

	return {};
};

// Disable SSR for this layout (MSAL needs browser APIs)
export const ssr = false;
