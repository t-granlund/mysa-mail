<!--
	A11yProvider.svelte
	Global accessibility provider that manages:
	- Live region for dynamic announcements
	- Reduced motion preference tracking
	- Focus management utilities
	
	Usage:
	<A11yProvider>
		<App />
	</A11yProvider>
-->
<script lang="ts" context="module">
	import { writable } from 'svelte/store';
	
	// Global announcement store
	export const a11yAnnouncement = writable<{
		message: string;
		politeness: 'polite' | 'assertive';
	} | null>(null);
	
	// Global reduced motion store
	export const reducedMotion = writable(false);
	
	/**
	 * Announce a message to screen readers via the global live region.
	 */
	export function announce(
		message: string, 
		politeness: 'polite' | 'assertive' = 'polite'
	): void {
		a11yAnnouncement.set({ message, politeness });
	}
	
	/**
	 * Announce an error message (assertive).
	 */
	export function announceError(message: string): void {
		announce(message, 'assertive');
	}
	
	/**
	 * Announce a success message (polite).
	 */
	export function announceSuccess(message: string): void {
		announce(message, 'polite');
	}
</script>

<script lang="ts">
	import { onMount, onDestroy, setContext, tick } from 'svelte';
	import { browser } from '$app/environment';
	import { watchReducedMotion } from '$lib/utils/a11y';
	
	let politeMessage = '';
	let assertiveMessage = '';
	let unsubscribeMotion: (() => void) | null = null;
	let announcementKey = 0;
	
	// Set up context for child components
	setContext('a11y', {
		announce,
		announceError,
		announceSuccess,
		reducedMotion
	});
	
	// Handle announcement updates
	const unsubscribeAnnouncement = a11yAnnouncement.subscribe(async (announcement) => {
		if (!announcement) return;
		
		const { message, politeness } = announcement;
		
		// Clear first to ensure re-announcement
		if (politeness === 'assertive') {
			assertiveMessage = '';
		} else {
			politeMessage = '';
		}
		
		await tick();
		announcementKey++;
		
		// Set the message after a brief delay to ensure it's announced
		requestAnimationFrame(() => {
			if (politeness === 'assertive') {
				assertiveMessage = message;
			} else {
				politeMessage = message;
			}
		});
		
		// Clear the store after announcement
		setTimeout(() => {
			a11yAnnouncement.set(null);
		}, 100);
	});
	
	onMount(() => {
		if (browser) {
			// Watch for reduced motion preference changes
			unsubscribeMotion = watchReducedMotion((prefers) => {
				reducedMotion.set(prefers);
				
				// Update CSS custom property for components that need it
				document.documentElement.style.setProperty(
					'--transition-duration',
					prefers ? '0ms' : '200ms'
				);
			});
		}
	});
	
	onDestroy(() => {
		unsubscribeAnnouncement();
		if (unsubscribeMotion) {
			unsubscribeMotion();
		}
	});
</script>

<!-- Global live regions for screen reader announcements -->
<!-- Polite region (doesn't interrupt) -->
<div
	id="a11y-polite-region"
	role="status"
	aria-live="polite"
	aria-atomic="true"
	class="sr-only"
	data-key={announcementKey}
>
	{politeMessage}
</div>

<!-- Assertive region (interrupts immediately) -->
<div
	id="a11y-assertive-region"
	role="alert"
	aria-live="assertive"
	aria-atomic="true"
	class="sr-only"
	data-key={announcementKey}
>
	{assertiveMessage}
</div>

<!-- Main content -->
<slot />

<style>
	.sr-only {
		position: absolute;
		width: 1px;
		height: 1px;
		padding: 0;
		margin: -1px;
		overflow: hidden;
		clip: rect(0, 0, 0, 0);
		white-space: nowrap;
		border: 0;
	}
</style>
