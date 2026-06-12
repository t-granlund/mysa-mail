<script lang="ts">
	import { goto } from '$app/navigation';
	import { browser } from '$app/environment';
	import { onMount } from 'svelte';
	import { Card, ThemeToggle } from '$lib/components/ui';
	import { setAuthToken } from '$lib/api/client';
	import { authStore, isAuthenticated, themeStore } from '$lib/stores';
	import { login, logAuthConfig, msalConfig } from '$lib/auth';

	let isLoggingIn = false;
	let errorMessage = '';

	// Initialize theme on mount
	onMount(() => {
		themeStore.initialize();
	});

	// Redirect if already authenticated
	$: if (browser && $isAuthenticated) {
		goto('/');
	}

	const LOGIN_TIMEOUT_MS = 30000; // 30 seconds

	function createTimeout(ms: number): Promise<never> {
		return new Promise((_, reject) => {
			setTimeout(() => reject(new Error('Sign in timed out. Please try again.')), ms);
		});
	}

	function resetLoginState(error?: string) {
		isLoggingIn = false;
		authStore.setLoading(false);
		if (error) {
			errorMessage = error;
			authStore.setError(error);
		}
	}

	async function handleLogin() {
		isLoggingIn = true;
		errorMessage = '';
		authStore.setLoading(true);

		try {
			logAuthConfig();
			// Race the login against a timeout
			const result = await Promise.race([login(), createTimeout(LOGIN_TIMEOUT_MS)]);

			if (result?.account) {
				localStorage.removeItem('demo_mode');
				if (result.accessToken) {
					setAuthToken(result.accessToken);
				}

				authStore.setUser({
					id: result.account.localAccountId,
					displayName: result.account.name || result.account.username.split('@')[0],
					email: result.account.username
				});
				goto('/');
			} else {
				// No account returned but no error - reset state
				resetLoginState('Sign in was cancelled or failed. Please try again.');
			}
		} catch (error) {
			console.error('[Login] Error:', error);
			const message = error instanceof Error ? error.message : 'An error occurred during sign in';
			resetLoginState(
				`${message}\n\nCheck that Azure has this exact SPA redirect URI: ${msalConfig.auth.redirectUri}`
			);
		} finally {
			// Ensure state is always reset (in case of unexpected paths)
			if (isLoggingIn) {
				isLoggingIn = false;
				authStore.setLoading(false);
			}
		}
	}

	function continueInDemoMode() {
		localStorage.setItem('demo_mode', 'true');
		goto('/launch?demo=true');
	}
</script>

<svelte:head>
	<title>Sign In | Mysa Mail</title>
</svelte:head>

<main
	class="min-h-screen flex items-center justify-center bg-paper-cream dark:bg-dark-surface p-4 relative"
>
	<!-- Theme Toggle -->
	<div class="absolute top-4 right-4">
		<ThemeToggle size="md" />
	</div>

	<div class="w-full max-w-md animate-fade-in">
		<!-- Logo -->
		<div class="text-center mb-8">
			<div class="flex justify-center mb-4">
				<img src="/mysa-mail-logo.svg" alt="Mysa Mail Logo" class="w-24 h-24" />
			</div>
			<h1 class="text-4xl font-bold text-spruce-deep dark:text-paper-cream mb-2">Mysa Mail</h1>
			<p class="text-spruce-deep-700 dark:text-spruce-deep-300">Find your calm in the chaos</p>
		</div>

		<!-- Login Card -->
		<Card padding="lg">
			<div class="text-center">
				<h2 class="text-xl font-semibold text-spruce-deep dark:text-paper-cream mb-2">Welcome</h2>
				<p class="text-spruce-deep-700 dark:text-spruce-deep-300 mb-6">
					Sign in with your Microsoft account to access your emails
				</p>

				<!-- Error Message -->
				{#if errorMessage}
					<div
						class="mb-4 whitespace-pre-line p-3 bg-ember-coral/10 border border-ember-coral/20 rounded-lg text-ember-coral-600 text-sm"
						role="alert"
					>
						{errorMessage}
					</div>
				{/if}

				<div
					class="mb-4 rounded-lg border border-nordic-sage/25 bg-nordic-sage/10 p-3 text-left text-xs text-spruce-deep-700 dark:text-spruce-deep-200"
				>
					<p class="font-semibold text-spruce-deep dark:text-paper-cream">Local auth checklist</p>
					<ul class="mt-2 list-disc space-y-1 pl-4">
						<li>
							Open the app at <code>http://localhost:5173</code>, not <code>127.0.0.1</code>, unless
							Azure has both redirect URIs.
						</li>
						<li>
							Azure app type must be SPA/public client with redirect URI <code
								>{msalConfig.auth.redirectUri}</code
							>.
						</li>
						<li>Permissions needed: User.Read, Mail.Read, Mail.ReadWrite.</li>
					</ul>
				</div>

				<!-- Microsoft Sign In Button -->
				<button
					on:click={handleLogin}
					disabled={isLoggingIn}
					class="w-full flex items-center justify-center gap-3 px-4 py-3
						   bg-nordic-sage hover:bg-nordic-sage-500 dark:bg-nordic-sage dark:hover:bg-nordic-sage-500 text-white rounded-lg
						   font-medium transition-colors
						   disabled:opacity-50 disabled:cursor-not-allowed
						   focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-nordic-sage focus-visible:ring-offset-2 dark:focus-visible:ring-offset-dark-surface-secondary"
				>
					{#if isLoggingIn}
						<!-- Loading Spinner -->
						<svg class="animate-spin h-5 w-5" fill="none" viewBox="0 0 24 24">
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
						<span>Signing in...</span>
					{:else}
						<!-- Microsoft Logo -->
						<svg width="20" height="20" viewBox="0 0 21 21" fill="none">
							<rect x="1" y="1" width="9" height="9" fill="#F25022" />
							<rect x="11" y="1" width="9" height="9" fill="#7FBA00" />
							<rect x="1" y="11" width="9" height="9" fill="#00A4EF" />
							<rect x="11" y="11" width="9" height="9" fill="#FFB900" />
						</svg>
						<span>Sign in with Microsoft</span>
					{/if}
				</button>

				<button
					type="button"
					on:click={continueInDemoMode}
					class="mt-3 w-full rounded-lg border border-nordic-sage/35 px-4 py-3 font-medium text-spruce-deep transition-colors hover:bg-nordic-sage/10 dark:text-paper-cream"
				>
					Continue in Demo Mode
				</button>

				<p class="mt-6 text-xs text-ink-muted dark:text-spruce-deep-400">
					By signing in, you agree to grant Mysa Mail read access to your emails. Demo mode uses
					local mock data only.
				</p>
			</div>
		</Card>

		<!-- Footer -->
		<p class="text-center text-sm text-ink-muted dark:text-spruce-deep-400 mt-6">
			<a href="/" class="hover:text-nordic-sage transition-colors">← Back to home</a>
		</p>
	</div>
</main>
