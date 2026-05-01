<script lang="ts">
	import { fade, fly } from 'svelte/transition';
	import { onMount, onDestroy } from 'svelte';
	import { browser } from '$app/environment';

	export let visible = true;
	export let hasSelection = false;

	// Auto-show after keyboard activity
	let showTimeout: ReturnType<typeof setTimeout> | undefined;
	let hideTimeout: ReturnType<typeof setTimeout> | undefined;
	let isKeyboardActive = false;

	function handleKeydown() {
		isKeyboardActive = true;
		clearTimeout(hideTimeout);
		hideTimeout = setTimeout(() => {
			isKeyboardActive = false;
		}, 3000);
	}

	onMount(() => {
		if (browser) {
			window.addEventListener('keydown', handleKeydown);
		}
	});

	onDestroy(() => {
		if (browser) {
			window.removeEventListener('keydown', handleKeydown);
			clearTimeout(showTimeout);
			clearTimeout(hideTimeout);
		}
	});

	$: showHints = visible || isKeyboardActive;

	const shortcuts = [
		{ key: 'j', label: '↓', desc: 'next' },
		{ key: 'k', label: '↑', desc: 'prev' },
		{ key: 'a', label: '✓', desc: 'accept' },
		{ key: 's', label: '→', desc: 'skip' },
		{ key: 'x', label: '☐', desc: 'select' },
		{ key: '?', label: '?', desc: 'help' }
	];

	const selectionShortcuts = [
		{ key: '⌘A', label: '☑', desc: 'all' },
		{ key: 'Esc', label: '⌫', desc: 'clear' }
	];
</script>

{#if showHints}
	<div
		class="fixed bottom-16 left-1/2 -translate-x-1/2 z-40"
		in:fly={{ y: 20, duration: 200 }}
		out:fade={{ duration: 150 }}
	>
		<div
			class="bg-bg-primary/95 backdrop-blur-sm border border-border-default rounded-xl shadow-medium px-4 py-2"
		>
			<div class="flex items-center gap-4">
				<!-- Main shortcuts -->
				{#each shortcuts as shortcut}
					<div class="flex items-center gap-1.5 text-sm">
						<kbd
							class="inline-flex items-center justify-center min-w-[24px] h-6 px-1.5 font-mono text-xs font-semibold bg-bg-tertiary border border-border-default rounded text-text-primary"
						>
							{shortcut.key}
						</kbd>
						<span class="text-text-muted text-xs">{shortcut.label}</span>
					</div>
				{/each}

				<!-- Divider -->
				{#if hasSelection}
					<div class="w-px h-5 bg-border-default"></div>

					<!-- Selection shortcuts -->
					{#each selectionShortcuts as shortcut}
						<div class="flex items-center gap-1.5 text-sm">
							<kbd
								class="inline-flex items-center justify-center min-w-[24px] h-6 px-1.5 font-mono text-xs font-semibold bg-accent-blue/10 border border-accent-blue/20 rounded text-accent-blue"
							>
								{shortcut.key}
							</kbd>
							<span class="text-accent-blue/70 text-xs">{shortcut.desc}</span>
						</div>
					{/each}
				{/if}
			</div>
		</div>
	</div>
{/if}
