// Command Palette Components
// Exports all command-related components for the ⌘K palette

export { default as CommandItem } from './CommandItem.svelte';
export { default as CommandGroup } from './CommandGroup.svelte';
export { default as RecentCommands } from './RecentCommands.svelte';

// Re-export command types and store
export {
	commandsStore,
	allCommands,
	recentCommands,
	filteredCommands,
	groupedCommands,
	visibleCommandsList,
	commandSearchQuery,
	isEmailSearchMode,
	categoryLabels,
	fuzzyMatch,
	searchCommands,
	type Command,
	type CommandCategory,
	type CommandContext,
	type CommandsState
} from '$lib/stores/commands';
