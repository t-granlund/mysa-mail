<script lang="ts">
	/**
	 * SignalBar - Reusable signal score visualization
	 * Shows a score from 0-1 with a color gradient and optional tooltip
	 */
	export let name: string;
	export let score: number;
	export let description: string = '';
	export let showLabel = true;

	// Clamp score to 0-1 range
	$: clampedScore = Math.max(0, Math.min(1, score));
	$: percentage = Math.round(clampedScore * 100);

	// Color based on score level (gradient from red to green)
	$: colorClass = getColorClass(clampedScore);
	$: textColorClass = getTextColorClass(clampedScore);

	function getColorClass(value: number): string {
		if (value < 0.25) return 'bg-gray-300';
		if (value < 0.5) return 'bg-accent-amber';
		if (value < 0.75) return 'bg-accent-blue';
		return 'bg-accent-green';
	}

	function getTextColorClass(value: number): string {
		if (value < 0.25) return 'text-gray-400';
		if (value < 0.5) return 'text-accent-amber';
		if (value < 0.75) return 'text-accent-blue';
		return 'text-accent-green';
	}

	let showTooltip = false;
</script>

<div
	class="relative group"
	on:mouseenter={() => (showTooltip = true)}
	on:mouseleave={() => (showTooltip = false)}
	role="group"
>
	<div class="flex items-center gap-3">
		<!-- Signal Name -->
		{#if showLabel}
			<span class="text-sm text-text-secondary w-28 flex-shrink-0 truncate" title={name}>
				{name}
			</span>
		{/if}

		<!-- Bar Container -->
		<div class="flex-1 flex items-center gap-2">
			<div
				class="flex-1 h-2 bg-bg-tertiary rounded-full overflow-hidden"
				role="meter"
				aria-valuenow={percentage}
				aria-valuemin={0}
				aria-valuemax={100}
				aria-label="{name}: {percentage}%"
			>
				<div
					class="h-full rounded-full transition-all duration-300 ease-out {colorClass}"
					style="width: {percentage}%"
				></div>
			</div>

			<!-- Score Value -->
			<span class="text-xs font-mono tabular-nums w-10 text-right {textColorClass}">
				{clampedScore.toFixed(2)}
			</span>
		</div>
	</div>

	<!-- Tooltip -->
	{#if description && showTooltip}
		<div
			class="absolute z-50 left-0 -top-2 -translate-y-full w-64 p-2 bg-gray-900 text-white text-xs rounded-lg shadow-lg
				   animate-fade-in pointer-events-none"
			role="tooltip"
		>
			{description}
			<div class="absolute left-4 bottom-0 translate-y-1/2 rotate-45 w-2 h-2 bg-gray-900"></div>
		</div>
	{/if}
</div>
