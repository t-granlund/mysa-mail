<script lang="ts">
	/**
	 * ToastProvider.svelte
	 *
	 * Provider component that renders the toast container.
	 * Add this to your root layout to enable toast notifications throughout the app.
	 *
	 * Usage in +layout.svelte:
	 *   import { ToastProvider } from '$lib/components/ui';
	 *   // Then add <ToastProvider /> at the end of your layout
	 *
	 * Then anywhere in your app:
	 *   import { toast } from '$lib/stores/toasts';
	 *
	 *   toast.success('Saved successfully!');
	 *   toast.error('Something went wrong');
	 *   toast.undo('Item deleted', () => { restore(); });
	 */

	import ToastContainer from './ToastContainer.svelte';
</script>

<ToastContainer />
