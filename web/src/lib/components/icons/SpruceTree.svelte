<script lang="ts">
	export let size = 24;
	export let className = '';
	let klass = '';
	export { klass as class };
</script>

<svg
	width={size}
	height={size}
	viewBox="0 0 24 24"
	fill="none"
	class={[className, klass].filter(Boolean).join(' ')}
	stroke="currentColor"
	stroke-width="2"
	stroke-linecap="round"
	stroke-linejoin="round"
>
	<path d="M12 2L4 10h3v4h10v-4h3L12 2z" />
	<path d="M12 22v-8" />
</svg>
