<script lang="ts">
	import TopBar from './TopBar.svelte';
</script>

<div class="app-shell">
	<TopBar />
	<main class="main-content">
		<slot />
	</main>
</div>

<style>
	.app-shell {
		display: flex;
		flex-direction: column;
		height: 100vh;
		overflow: hidden;
	}

	.main-content {
		flex: 1;
		overflow-y: auto;
		background: #f9fafb;
	}

	:global(.dark) .main-content {
		background: #111827;
	}
</style>
