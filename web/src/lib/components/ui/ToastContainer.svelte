<script lang="ts">
	import { flip } from 'svelte/animate';
	import Toast from './Toast.svelte';
	import { visibleToasts, queuedCount, toastsStore } from '$lib/stores/toasts';

	function handleDismiss(event: CustomEvent<{ id: string }>) {
		toastsStore.removeToast(event.detail.id);
	}
</script>

<!-- Toast Container - Fixed bottom-right position -->
<div
	class="fixed bottom-4 right-4 z-50 flex flex-col-reverse gap-3 pointer-events-none"
	role="region"
	aria-label="Notifications"
	aria-live="polite"
>
	<!-- Queue indicator -->
	{#if $queuedCount > 0}
		<div
			class="self-end px-3 py-1.5 rounded-full text-xs font-medium
			       bg-surface-secondary text-text-secondary border border-border-primary
			       shadow-sm pointer-events-auto"
		>
			+{$queuedCount} more notification{$queuedCount === 1 ? '' : 's'}
		</div>
	{/if}

	<!-- Visible toasts -->
	{#each $visibleToasts as toast (toast.id)}
		<div class="pointer-events-auto" animate:flip={{ duration: 200 }}>
			<Toast
				id={toast.id}
				type={toast.type}
				message={toast.message}
				description={toast.description}
				duration={toast.duration}
				dismissible={toast.dismissible}
				action={toast.action}
				on:dismiss={handleDismiss}
			/>
		</div>
	{/each}
</div>
