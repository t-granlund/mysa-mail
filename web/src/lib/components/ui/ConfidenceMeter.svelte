<script lang="ts">
	export let confidence: number = 0;
	export let showLabel = true;
	export let size: 'sm' | 'md' | 'lg' = 'md';

	// Clamp confidence to 0-100
	$: clampedConfidence = Math.max(0, Math.min(100, confidence));

	// Color based on confidence level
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
		sm: { bar: 'h-1', text: 'text-xs' },
		md: { bar: 'h-2', text: 'text-sm' },
		lg: { bar: 'h-3', text: 'text-base' }
	};

	$: sizeConfig = sizeClasses[size];
</script>

<div
	class="flex items-center gap-2"
	role="meter"
	aria-valuenow={clampedConfidence}
	aria-valuemin={0}
	aria-valuemax={100}
>
	<!-- Bar -->
	<div class="flex-1 bg-bg-tertiary rounded-full overflow-hidden {sizeConfig.bar}">
		<div
			class="h-full rounded-full transition-all duration-300 ease-out {colorClass}"
			style="width: {clampedConfidence}%"
		></div>
	</div>

	<!-- Label -->
	{#if showLabel}
		<span class="font-medium tabular-nums {sizeConfig.text} {textColorClass}">
			{clampedConfidence}%
		</span>
	{/if}
</div>
