<script lang="ts">
	import { onMount, onDestroy, createEventDispatcher } from 'svelte';
	import { fly, fade } from 'svelte/transition';
	import type { ToastType, ToastAction } from '$lib/stores/toasts';

	// Props
	export let id: string;
	export let type: ToastType = 'info';
	export let message: string;
	export let description: string | undefined = undefined;
	export let duration = 5000;
	export let dismissible = true;
	export let action: ToastAction | undefined = undefined;

	const dispatch = createEventDispatcher<{
		dismiss: { id: string };
	}>();

	let timeoutId: ReturnType<typeof setTimeout>;
	let progressInterval: ReturnType<typeof setInterval>;
	let visible = true;
	let progress = 100;
	let isPaused = false;
	let remainingTime = duration;
	let lastTick = Date.now();

	// Type-specific configuration
	// Type-specific configuration with proper ARIA roles
	// role="alert" for errors (assertive), role="status" for others (polite)
	const typeConfig: Record<
		ToastType,
		{
			icon: string;
			iconBg: string;
			borderColor: string;
			progressColor: string;
			ariaLive: 'polite' | 'assertive';
			role: 'alert' | 'status';
			iconLabel: string;
		}
	> = {
		success: {
			icon: '✓',
			iconBg: 'bg-accent-green/20 text-accent-green',
			borderColor: 'border-l-accent-green',
			progressColor: 'bg-accent-green',
			ariaLive: 'polite',
			role: 'status',
			iconLabel: 'Success'
		},
		error: {
			icon: '✕',
			iconBg: 'bg-accent-red/20 text-accent-red',
			borderColor: 'border-l-accent-red',
			progressColor: 'bg-accent-red',
			ariaLive: 'assertive',
			role: 'alert',
			iconLabel: 'Error'
		},
		warning: {
			icon: '⚠',
			iconBg: 'bg-accent-amber/20 text-accent-amber',
			borderColor: 'border-l-accent-amber',
			progressColor: 'bg-accent-amber',
			ariaLive: 'polite',
			role: 'status',
			iconLabel: 'Warning'
		},
		info: {
			icon: 'ℹ',
			iconBg: 'bg-accent-blue/20 text-accent-blue',
			borderColor: 'border-l-accent-blue',
			progressColor: 'bg-accent-blue',
			ariaLive: 'polite',
			role: 'status',
			iconLabel: 'Information'
		},
		undo: {
			icon: '↩',
			iconBg:
				'bg-bg-tertiary dark:bg-dark-surface-tertiary text-text-secondary dark:text-dark-text-secondary',
			borderColor: 'border-l-bg-tertiary dark:border-l-dark-border',
			progressColor: 'bg-text-secondary dark:bg-dark-text-secondary',
			ariaLive: 'polite',
			role: 'status',
			iconLabel: 'Undo available'
		}
	};

	$: config = typeConfig[type];

	function dismiss() {
		if (!visible) return;
		visible = false;
		clearTimeout(timeoutId);
		clearInterval(progressInterval);
		// Dispatch after animation completes
		setTimeout(() => dispatch('dismiss', { id }), 200);
	}

	function handleAction() {
		if (action?.onClick) {
			action.onClick();
		}
		dismiss();
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape' && dismissible) {
			dismiss();
		}
	}

	function pauseTimer() {
		isPaused = true;
		clearTimeout(timeoutId);
		clearInterval(progressInterval);
	}

	function resumeTimer() {
		if (duration <= 0) return;
		isPaused = false;
		lastTick = Date.now();

		// Resume timeout with remaining time
		timeoutId = setTimeout(dismiss, remainingTime);

		// Resume progress bar
		startProgressBar();
	}

	function startProgressBar() {
		if (duration <= 0) {
			progress = 0; // No progress bar for infinite toasts
			return;
		}

		progressInterval = setInterval(() => {
			if (isPaused) return;

			const now = Date.now();
			const elapsed = now - lastTick;
			lastTick = now;

			remainingTime = Math.max(0, remainingTime - elapsed);
			progress = (remainingTime / duration) * 100;

			if (remainingTime <= 0) {
				clearInterval(progressInterval);
			}
		}, 50);
	}

	onMount(() => {
		if (duration > 0) {
			remainingTime = duration;
			timeoutId = setTimeout(dismiss, duration);
			startProgressBar();
		}
	});

	onDestroy(() => {
		clearTimeout(timeoutId);
		clearInterval(progressInterval);
	});
</script>

{#if visible}
	<div
		role={config.role}
		aria-live={config.ariaLive}
		aria-atomic="true"
		class="relative flex items-start gap-3 w-80 p-4 rounded-lg border border-l-4 {config.borderColor}
		       bg-white dark:bg-dark-surface-secondary border-bg-tertiary dark:border-dark-border
		       shadow-lg dark:shadow-dark-strong overflow-hidden"
		in:fly={{ x: 50, duration: 200, opacity: 0 }}
		out:fly={{ x: 50, duration: 150, opacity: 0 }}
		on:mouseenter={pauseTimer}
		on:mouseleave={resumeTimer}
		on:focusin={pauseTimer}
		on:focusout={resumeTimer}
		on:keydown={handleKeydown}
	>
		<!-- Icon -->
		<div
			class="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold {config.iconBg}"
			aria-hidden="true"
			role="img"
		>
			{config.icon}
		</div>
		<!-- Screen reader only label for icon -->
		<span class="sr-only">{config.iconLabel}:</span>

		<!-- Content -->
		<div class="flex-1 min-w-0 pt-0.5">
			<p class="text-sm font-medium text-text-primary dark:text-dark-text-primary leading-snug">
				{message}
			</p>
			{#if description}
				<p class="mt-1 text-xs text-text-secondary dark:text-dark-text-secondary leading-relaxed">
					{description}
				</p>
			{/if}

			<!-- Action Button -->
			{#if action}
				<button
					on:click={handleAction}
					class="mt-2 text-sm font-medium text-accent-blue hover:text-accent-blue/80
					       focus:outline-none focus:underline transition-colors"
				>
					{action.label}
				</button>
			{/if}
		</div>

		<!-- Dismiss Button -->
		{#if dismissible}
			<button
				on:click={dismiss}
				class="flex-shrink-0 p-1 -mt-1 -mr-1 rounded-md text-text-muted dark:text-dark-text-muted
				       hover:text-text-secondary dark:hover:text-dark-text-secondary
				       hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary
				       focus:outline-none focus:ring-2 focus:ring-accent-blue/50
				       transition-colors"
				aria-label="Dismiss notification"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M6 18L18 6M6 6l12 12"
					/>
				</svg>
			</button>
		{/if}

		<!-- Progress Bar -->
		{#if duration > 0}
			<div
				class="absolute bottom-0 left-0 right-0 h-1 bg-bg-tertiary dark:bg-dark-surface-tertiary"
			>
				<div
					class="h-full {config.progressColor} transition-all duration-50 ease-linear"
					style="width: {progress}%"
				/>
			</div>
		{/if}
	</div>
{/if}
