<script lang="ts">
	import { onMount, onDestroy, setContext } from 'svelte';
	import { goto } from '$app/navigation';
	import {
		handleKeyboardEvent,
		onKeyboardShortcut,
		registerShortcutHandlers,
		type ShortcutCallback
	} from './handler';
	import { keyboardStore, shortcutsModalOpen } from '$lib/stores/keyboard';
	import { navigationStore } from '$lib/stores/navigation';
	import type { ShortcutContext } from './shortcuts';

	// Context key for child components
	const KEYBOARD_CONTEXT_KEY = 'keyboard';

	// Provide context to child components
	setContext(KEYBOARD_CONTEXT_KEY, {
		registerShortcut: onKeyboardShortcut,
		setContext: (ctx: ShortcutContext) => keyboardStore.setContext(ctx),
		enable: () => keyboardStore.enable(),
		disable: () => keyboardStore.disable()
	});

	// Track unsubscribers
	let unsubscribeHandlers: (() => void) | null = null;

	onMount(() => {
		// Set up global keyboard listener
		function handleKeydown(event: KeyboardEvent) {
			handleKeyboardEvent(event);
		}

		window.addEventListener('keydown', handleKeydown);

		// Register global navigation handlers
		unsubscribeHandlers = registerShortcutHandlers({
			// Navigation shortcuts
			'goto-dashboard': () => goto('/'),
			'goto-triage': () => goto('/triage'),
			'goto-inbox': () => goto('/inbox'),
			'goto-rules': () => goto('/rules'),
			'goto-subscriptions': () => goto('/subscriptions'),
			'goto-automations': () => goto('/automations'),
			'goto-changelog': () => goto('/changelog'),

			// Global shortcuts
			'show-shortcuts': () => keyboardStore.toggleShortcutsModal(),
			'close-modal': () => {
				keyboardStore.closeShortcutsModal();
				navigationStore.closeCommandPalette();
			},
			'toggle-sidebar': () => navigationStore.toggleSidebar(),
			'open-command-palette': () => navigationStore.toggleCommandPalette(),
			'focus-search': () => {
				// Try to focus the search input in command palette or sidebar
				const searchInput = document.querySelector<HTMLInputElement>(
					'[data-keyboard-search], input[type="search"], input[placeholder*="Search"]'
				);
				if (searchInput) {
					searchInput.focus();
				} else {
					// Fall back to opening command palette
					navigationStore.openCommandPalette();
				}
			}
		});

		// Track focus changes to enable/disable shortcuts
		function handleFocusIn(event: FocusEvent) {
			const target = event.target as Element;
			if (isInputLike(target)) {
				keyboardStore.disable();
			}
		}

		function handleFocusOut(event: FocusEvent) {
			const related = event.relatedTarget as Element | null;
			if (!related || !isInputLike(related)) {
				keyboardStore.enable();
			}
		}

		function isInputLike(element: Element | null): boolean {
			if (!element) return false;
			const tagName = element.tagName.toLowerCase();
			return (
				tagName === 'input' ||
				tagName === 'textarea' ||
				tagName === 'select' ||
				element.getAttribute('contenteditable') === 'true' ||
				element.getAttribute('role') === 'textbox'
			);
		}

		document.addEventListener('focusin', handleFocusIn);
		document.addEventListener('focusout', handleFocusOut);

		return () => {
			window.removeEventListener('keydown', handleKeydown);
			document.removeEventListener('focusin', handleFocusIn);
			document.removeEventListener('focusout', handleFocusOut);
		};
	});

	onDestroy(() => {
		if (unsubscribeHandlers) {
			unsubscribeHandlers();
		}
	});
</script>

<slot />
