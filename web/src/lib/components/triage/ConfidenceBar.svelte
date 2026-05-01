<script lang="ts">
	export let confidence: number;
	export let size: 'sm' | 'md' | 'lg' = 'md';
	export let showLabel = true;

	$: clampedConfidence = Math.max(0, Math.min(100, confidence));

	$: colorClass =
		clampedConfidence < 70
			? 'bg-accent-red'
			: clampedConfidence < 90
				? 'bg-accent-amber'
				: 'bg-accent-green';

	$: textColorClass =
		clampedConfidence < 70
			? 'text-accent-red'
			: clampedConfidence < 90
				? 'text-accent-amber'
				: 'text-accent-green';

	const sizeClasses = {
		sm: { bar: 'h-1.5', text: 'text-xs' },
		md: { bar: 'h-2', text: 'text-sm' },
		lg: { bar: 'h-3', text: 'text-base' }
	};
</script>

<div class="flex items-center gap-2">
	<div class="flex-1 bg-bg-tertiary rounded-full overflow-hidden {sizeClasses[size].bar}">
		<div
			class="h-full rounded-full transition-all duration-300 {colorClass}"
			style="width: {clampedConfidence}%"
		></div>
	</div>
	{#if showLabel}
		<span class="font-medium tabular-nums {sizeClasses[size].text} {textColorClass}">
			{clampedConfidence}%
		</span>
	{/if}
</div>
