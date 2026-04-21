<script lang="ts">
	export let size: number = 24;
	export let strokeWidth: number = 0;
	let className = '';
	export { className as class };
</script>

<svg
	xmlns="http://www.w3.org/2000/svg"
	width={size}
	height={size}
	viewBox="0 0 24 24"
	fill="currentColor"
	class={className}
>
	<!-- Three-tiered spruce tree -->
	<!-- Top tier -->
	<polygon points="12,2 8,7 16,7" />
	<!-- Middle tier -->
	<polygon points="12,5 6,11 18,11" />
	<!-- Bottom tier -->
	<polygon points="12,9 4,17 20,17" />
	<!-- Trunk -->
	<rect x="10" y="17" width="4" height="4" rx="0.5" />
</svg>
