<!--
	LiveRegion.svelte
	ARIA live region for dynamic announcements to screen readers.
	
	Usage:
	<LiveRegion message={statusMessage} />
	<LiveRegion message="Error occurred" politeness="assertive" />
-->
<script lang="ts">
	import { onMount, tick } from 'svelte';
	
	/**
	 * Message to announce. Changes trigger new announcements.
	 */
	export let message = '';
	
	/**
	 * Politeness level:
	 * - 'polite': Waits for user to finish current activity (default)
	 * - 'assertive': Interrupts immediately (use sparingly!)
	 */
	export let politeness: 'polite' | 'assertive' = 'polite';
	
	/**
	 * Whether the entire region should be read on changes.
	 * true = read entire region, false = only read changed nodes
	 */
	export let atomic = true;
	
	/**
	 * What types of changes to announce:
	 * - 'additions': New content added
	 * - 'removals': Content removed
	 * - 'text': Text changes
	 * - 'all': All changes
	 */
	export let relevant: 'additions' | 'removals' | 'text' | 'all' | 'additions text' = 'additions text';
	
	/**
	 * Optional role override (defaults based on politeness)
	 */
	export let role: 'status' | 'alert' | 'log' | 'timer' | undefined = undefined;
	
	// Internal state for announcement cycling
	let displayMessage = '';
	let announcementKey = 0;
	
	// Compute default role based on politeness
	$: effectiveRole = role ?? (politeness === 'assertive' ? 'alert' : 'status');
	
	// When message changes, trigger a new announcement
	$: if (message) {
		triggerAnnouncement(message);
	}
	
	/**
	 * Force a new announcement by clearing and re-setting the message.
	 * This ensures screen readers pick up the change even if the message is the same.
	 */
	async function triggerAnnouncement(newMessage: string) {
		// Clear first to ensure screen readers detect the change
		displayMessage = '';
		announcementKey += 1;
		
		// Wait for DOM update
		await tick();
		
		// Set the new message
		requestAnimationFrame(() => {
			displayMessage = newMessage;
		});
	}
	
	/**
	 * Programmatically announce a message (useful for imperative calls)
	 */
	export function announce(msg: string) {
		triggerAnnouncement(msg);
	}
	
	/**
	 * Clear the current announcement
	 */
	export function clear() {
		displayMessage = '';
	}
</script>

<!--
	The live region container.
	Visually hidden but accessible to screen readers.
-->
<div
	role={effectiveRole}
	aria-live={politeness}
	aria-atomic={atomic}
	aria-relevant={relevant}
	class="sr-only"
	data-announcement-key={announcementKey}
>
	{#if displayMessage}
		{displayMessage}
	{/if}
	
	<!-- Allow custom content in addition to message prop -->
	<slot />
</div>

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
