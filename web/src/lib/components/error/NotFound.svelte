<script lang="ts">
	export let message = 'Page not found';
	export let resourceType = 'page';
</script>

<div class="flex flex-col items-center justify-center p-8 text-center">
	<svg
		class="w-16 h-16 text-text-tertiary mb-4"
		fill="none"
		stroke="currentColor"
		viewBox="0 0 24 24"
	>
		<path
			stroke-linecap="round"
			stroke-linejoin="round"
			stroke-width="2"
			d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
		/>
	</svg>
	<h2 class="text-xl font-semibold text-text-primary mb-2">Not Found</h2>
	<p class="text-text-secondary">{message || `${resourceType} not found`}</p>
</div>
