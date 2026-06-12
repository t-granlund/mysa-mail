<script lang="ts">
	import { goto } from '$app/navigation';
	import { browser } from '$app/environment';
	import { get } from 'svelte/store';

	import { onMount } from 'svelte';
	import { env } from '$env/dynamic/public';
	import { setAuthToken } from '$lib/api/client';
	import { authStore, isAuthLoading, isAuthenticated } from '$lib/stores';
	import { Icon } from '$lib/components/ui';
	import {
		getAccessToken,
		getActiveAccount,
		getUserProfile,
		initializeMsal,
		isMsalInitialized
	} from '$lib/auth';

	export let redirectTo = '/login';

	// Start with checking=false if already authenticated (prevents flash on navigation)
	let checking = !get(isAuthenticated);
	let demoMode = false;

	/**
	 * Check if demo mode is enabled via URL param or env variable.
	 * This allows QA testing of authenticated pages without a running backend.
	 */
	function isDemoModeEnabled(): boolean {
		if (!browser) return false;

		// Check URL param: ?demo=true
		const urlParams = new URLSearchParams(window.location.search);
		const demoParam = urlParams.get('demo');
		if (demoParam === 'true') {
			localStorage.setItem('demo_mode', 'true');
			console.info('[AuthGuard] Demo mode enabled via URL param');
			return true;
		}

		// Check persisted demo-mode opt-in from the login page.
		if (localStorage.getItem('demo_mode') === 'true') {
			console.info('[AuthGuard] Demo mode enabled via localStorage');
			return true;
		}

		// Check environment variable: PUBLIC_DEMO_MODE=true
		if (env.PUBLIC_DEMO_MODE === 'true') {
			console.info('[AuthGuard] Demo mode enabled via PUBLIC_DEMO_MODE env var');
			return true;
		}

		return false;
	}

	async function syncBackendToken(): Promise<void> {
		const token = await getAccessToken();
		if (token) {
			localStorage.removeItem('demo_mode');
			setAuthToken(token);
		}
	}

	/**
	 * Set up a mock user for demo mode.
	 */
	function setupDemoUser(): void {
		authStore.setUser({
			id: 'demo-user-001',
			displayName: 'Demo User',
			email: 'demo@example.com'
		});
	}

	onMount(async () => {
		if (!browser) return;

		// Check for demo mode bypass first
		if (isDemoModeEnabled()) {
			demoMode = true;
			setupDemoUser();
			authStore.setInitialized();
			checking = false;
			return;
		}

		// OPTIMIZATION: If auth store already has a user, skip the expensive MSAL check
		// This prevents the "checking authentication" flash on page navigation
		const currentState = authStore.getState();
		if (currentState.isAuthenticated && currentState.user) {
			console.info('[AuthGuard] Already authenticated, syncing backend token');
			await syncBackendToken();
			checking = false;
			return;
		}

		// Also check if MSAL is already initialized with an account
		if (isMsalInitialized()) {
			const account = getActiveAccount();
			if (account) {
				const profile = getUserProfile();
				if (profile) {
					console.info('[AuthGuard] Found existing MSAL session, syncing to store');
					authStore.setUser(profile);
					await syncBackendToken();
					authStore.setInitialized();
					checking = false;
					return;
				}
			}
		}

		try {
			// Initialize MSAL and check for existing session
			await initializeMsal();
			const account = getActiveAccount();

			if (account) {
				const profile = getUserProfile();
				if (profile) {
					authStore.setUser(profile);
					await syncBackendToken();
				}
			} else {
				// Not authenticated - redirect to login
				console.info('[AuthGuard] No active account, redirecting to login');
				goto(redirectTo);
			}
		} catch (error) {
			console.error('[AuthGuard] Error checking auth:', error);
			goto(redirectTo);
		} finally {
			authStore.setInitialized();
			checking = false;
		}
	});
</script>

{#if checking || $isAuthLoading}
	<!-- Loading State -->
	<div class="min-h-screen flex items-center justify-center bg-bg-primary dark:bg-dark-surface">
		<div class="text-center">
			<div class="inline-flex items-center justify-center w-12 h-12 mb-4">
				<svg class="animate-spin h-8 w-8 text-accent-blue" fill="none" viewBox="0 0 24 24">
					<circle
						class="opacity-25"
						cx="12"
						cy="12"
						r="10"
						stroke="currentColor"
						stroke-width="4"
					/>
					<path
						class="opacity-75"
						fill="currentColor"
						d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
					/>
				</svg>
			</div>
			<p class="text-text-secondary dark:text-dark-text-secondary">Checking authentication...</p>
		</div>
	</div>
{:else if $isAuthenticated || demoMode}
	<!-- Demo Mode Banner -->
	{#if demoMode}
		<div
			class="fixed top-0 left-0 right-0 z-50 bg-accent-amber text-black text-center py-1 text-sm font-medium"
		>
			<Icon name="FlaskConical" size={14} class="inline-block mr-1" /> Demo Mode - Using mock authentication
			data
		</div>
		<div class="pt-8">
			<slot />
		</div>
	{:else}
		<slot />
	{/if}
{/if}
