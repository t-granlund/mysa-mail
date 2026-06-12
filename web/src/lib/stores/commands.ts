/**
 * Commands Store - Full-featured command palette state management
 * Includes fuzzy search, recent commands, and context-aware commands
 */
import { writable, derived, get } from 'svelte/store';
import { browser } from '$app/environment';
import { goto } from '$app/navigation';
import { navigationStore } from './navigation';
import { themeStore } from './theme';

// =============================================================================
// TYPES
// =============================================================================

/** Command categories for grouping */
export type CommandCategory = 'recent' | 'navigation' | 'actions' | 'quick-actions' | 'search';

/** Context in which a command is available */
export type CommandContext = 'global' | 'triage' | 'message' | 'inbox' | 'search';

/** A single command definition */
export interface Command {
	id: string;
	label: string;
	description?: string;
	icon: string;
	category: CommandCategory;
	shortcut?: string;
	contexts: CommandContext[];
	action: () => void | Promise<void>;
	keywords?: string[]; // Additional search terms
}

/** Recent command entry with timestamp */
export interface RecentCommand {
	commandId: string;
	usedAt: number;
}

/** Commands store state */
export interface CommandsState {
	commands: Command[];
	recentCommandIds: string[];
	currentContext: CommandContext;
	searchQuery: string;
	isEmailSearchMode: boolean;
}

// =============================================================================
// CONSTANTS
// =============================================================================

const RECENT_COMMANDS_KEY = 'mysa-mail-recent-commands';
const MAX_RECENT_COMMANDS = 5;

// =============================================================================
// FUZZY SEARCH
// =============================================================================

/** Simple fuzzy match scoring - returns score (higher is better) or -1 if no match */
export function fuzzyMatch(
	pattern: string,
	text: string
): { score: number; matches: number[] } | null {
	const patternLower = pattern.toLowerCase();
	const textLower = text.toLowerCase();

	// Exact match gets highest score
	if (textLower === patternLower) {
		return { score: 1000, matches: Array.from({ length: text.length }, (_, i) => i) };
	}

	// Includes match gets high score
	const includesIndex = textLower.indexOf(patternLower);
	if (includesIndex !== -1) {
		return {
			score: 500 + (100 - includesIndex),
			matches: Array.from({ length: pattern.length }, (_, i) => includesIndex + i)
		};
	}

	// Fuzzy match
	let patternIdx = 0;
	let score = 0;
	const matches: number[] = [];
	let prevMatchIdx = -1;

	for (let i = 0; i < textLower.length && patternIdx < patternLower.length; i++) {
		if (textLower[i] === patternLower[patternIdx]) {
			matches.push(i);

			// Consecutive matches get bonus
			if (prevMatchIdx === i - 1) {
				score += 15;
			}

			// Word boundary matches get bonus
			if (i === 0 || text[i - 1] === ' ' || text[i - 1] === '-' || text[i - 1] === '_') {
				score += 20;
			}

			// Early matches get bonus
			score += Math.max(0, 10 - i);

			prevMatchIdx = i;
			patternIdx++;
		}
	}

	// All pattern chars must be found
	if (patternIdx < patternLower.length) {
		return null;
	}

	return { score, matches };
}

/** Search commands with fuzzy matching */
export function searchCommands(
	commands: Command[],
	query: string,
	context: CommandContext
): Array<Command & { matchScore: number; matchedIndices: number[] }> {
	if (!query.trim()) {
		// Filter by context only
		return commands
			.filter((cmd) => cmd.contexts.includes('global') || cmd.contexts.includes(context))
			.map((cmd) => ({ ...cmd, matchScore: 0, matchedIndices: [] }));
	}

	const results: Array<Command & { matchScore: number; matchedIndices: number[] }> = [];

	for (const cmd of commands) {
		// Must be available in current context
		if (!cmd.contexts.includes('global') && !cmd.contexts.includes(context)) {
			continue;
		}

		// Try matching label
		let bestMatch = fuzzyMatch(query, cmd.label);
		let matchType: 'label' | 'description' | 'keyword' = 'label';

		// Try matching description
		if (cmd.description) {
			const descMatch = fuzzyMatch(query, cmd.description);
			if (descMatch && (!bestMatch || descMatch.score > bestMatch.score * 0.7)) {
				if (!bestMatch || descMatch.score > bestMatch.score) {
					bestMatch = { score: descMatch.score * 0.8, matches: [] }; // Label indices don't apply
					matchType = 'description';
				}
			}
		}

		// Try matching keywords
		if (cmd.keywords) {
			for (const keyword of cmd.keywords) {
				const keyMatch = fuzzyMatch(query, keyword);
				if (keyMatch && (!bestMatch || keyMatch.score > bestMatch.score)) {
					bestMatch = { score: keyMatch.score * 0.9, matches: [] };
					matchType = 'keyword';
				}
			}
		}

		if (bestMatch) {
			results.push({
				...cmd,
				matchScore: bestMatch.score,
				matchedIndices: matchType === 'label' ? bestMatch.matches : []
			});
		}
	}

	// Sort by score descending
	return results.sort((a, b) => b.matchScore - a.matchScore);
}

// =============================================================================
// COMMAND DEFINITIONS
// =============================================================================

/** Create all available commands */
function createCommands(): Command[] {
	return [
		// === NAVIGATION ===
		{
			id: 'nav-dashboard',
			label: 'Go to Dashboard',
			description: 'View your email overview',
			icon: 'Home',
			category: 'navigation',
			shortcut: 'g d',
			contexts: ['global'],
			keywords: ['home', 'overview', 'main'],
			action: () => goto('/')
		},
		{
			id: 'nav-triage',
			label: 'Go to Triage',
			description: 'Process pending emails',
			icon: 'Zap',
			category: 'navigation',
			shortcut: 'g t',
			contexts: ['global'],
			keywords: ['process', 'queue', 'review', 'classify'],
			action: () => goto('/triage')
		},
		{
			id: 'nav-inbox',
			label: 'Go to Inbox',
			description: 'View all emails',
			icon: 'Inbox',
			category: 'navigation',
			shortcut: 'g i',
			contexts: ['global'],
			keywords: ['mail', 'emails', 'messages'],
			action: () => goto('/inbox')
		},
		{
			id: 'nav-rules',
			label: 'Go to Rules',
			description: 'Manage email routing rules',
			icon: 'FileText',
			category: 'navigation',
			shortcut: 'g r',
			contexts: ['global'],
			keywords: ['routing', 'filters', 'automation'],
			action: () => goto('/rules')
		},
		{
			id: 'nav-subscriptions',
			label: 'Go to Subscriptions',
			description: 'Manage newsletters',
			icon: 'Newspaper',
			category: 'navigation',
			shortcut: 'g s',
			contexts: ['global'],
			keywords: ['newsletters', 'unsubscribe', 'mailing lists'],
			action: () => goto('/subscriptions')
		},
		{
			id: 'nav-search',
			label: 'Go to Search',
			description: 'Advanced email search',
			icon: 'Search',
			category: 'navigation',
			shortcut: '/',
			contexts: ['global'],
			keywords: ['find', 'query', 'lookup'],
			action: () => goto('/search')
		},
		// Bucket navigation
		{
			id: 'nav-work-primary',
			label: 'Go to Work Primary',
			description: 'Work Primary bucket',
			icon: 'Building2',
			category: 'navigation',
			contexts: ['global'],
			keywords: ['bucket', 'htt'],
			action: () => goto('/buckets/work-primary')
		},
		{
			id: 'nav-work_brand_a',
			label: 'Go to Work Brand A',
			description: 'Work Brand A bucket',
			icon: 'Store',
			category: 'navigation',
			contexts: ['global'],
			keywords: ['bucket', 'dogs'],
			action: () => goto('/buckets/work_brand_a')
		},
		{
			id: 'nav-work-brand-b',
			label: 'Go to Lash Lounge',
			description: 'Lash Lounge bucket',
			icon: 'Eye',
			category: 'navigation',
			contexts: ['global'],
			keywords: ['bucket', 'lash', 'beauty'],
			action: () => goto('/buckets/work-brand-b')
		},
		{
			id: 'nav-work_brand_c',
			label: 'Go to Work Brand C',
			description: 'Work Brand C bucket',
			icon: 'Scissors',
			category: 'navigation',
			contexts: ['global'],
			keywords: ['bucket', 'barber'],
			action: () => goto('/buckets/work_brand_c')
		},
		{
			id: 'nav-buckets',
			label: 'Go to Buckets',
			description: 'View all email buckets',
			icon: 'Package',
			category: 'navigation',
			shortcut: 'g b',
			contexts: ['global'],
			keywords: ['categories', 'folders'],
			action: () => goto('/buckets')
		},

		// === ACTIONS ===
		{
			id: 'action-new-rule',
			label: 'New Rule',
			description: 'Create a new routing rule',
			icon: 'Plus',
			category: 'actions',
			shortcut: 'n r',
			contexts: ['global'],
			keywords: ['create', 'add', 'routing'],
			action: () => {
				goto('/rules?new=true');
			}
		},
		{
			id: 'action-refresh',
			label: 'Refresh Emails',
			description: 'Fetch new emails',
			icon: 'RefreshCw',
			category: 'actions',
			shortcut: '⌘R',
			contexts: ['global'],
			keywords: ['reload', 'sync', 'update'],
			action: () => {
				// Dispatch custom event for refresh
				if (browser) {
					window.dispatchEvent(new CustomEvent('mysa-mail:refresh'));
				}
			}
		},
		{
			id: 'action-mark-all-read',
			label: 'Mark All as Read',
			description: 'Mark all visible emails as read',
			icon: 'Check',
			category: 'actions',
			contexts: ['global', 'inbox'],
			keywords: ['read', 'seen'],
			action: () => {
				if (browser) {
					window.dispatchEvent(new CustomEvent('mysa-mail:mark-all-read'));
				}
			}
		},
		{
			id: 'action-toggle-sidebar',
			label: 'Toggle Sidebar',
			description: 'Show or hide the sidebar',
			icon: 'PanelLeftClose',
			category: 'actions',
			shortcut: '[',
			contexts: ['global'],
			keywords: ['hide', 'show', 'collapse', 'expand'],
			action: () => navigationStore.toggleMenu()
		},
		{
			id: 'action-toggle-dark-mode',
			label: 'Toggle Dark Mode',
			description: 'Switch between light and dark themes',
			icon: 'Moon',
			category: 'actions',
			contexts: ['global'],
			keywords: ['theme', 'light', 'dark', 'appearance'],
			action: () => themeStore.toggleTheme()
		},
		{
			id: 'action-theme-light',
			label: 'Set Theme: Light',
			description: 'Switch to light theme',
			icon: 'Sun',
			category: 'actions',
			contexts: ['global'],
			keywords: ['theme', 'bright', 'day'],
			action: () => themeStore.setTheme('light')
		},
		{
			id: 'action-theme-dark',
			label: 'Set Theme: Dark',
			description: 'Switch to dark theme',
			icon: 'Moon',
			category: 'actions',
			contexts: ['global'],
			keywords: ['theme', 'night', 'dim'],
			action: () => themeStore.setTheme('dark')
		},
		{
			id: 'action-theme-system',
			label: 'Set Theme: System',
			description: 'Follow system theme preference',
			icon: 'Monitor',
			category: 'actions',
			contexts: ['global'],
			keywords: ['theme', 'auto', 'os'],
			action: () => themeStore.setTheme('system')
		},
		{
			id: 'action-keyboard-shortcuts',
			label: 'Keyboard Shortcuts',
			description: 'View all keyboard shortcuts',
			icon: 'Keyboard',
			category: 'actions',
			shortcut: '?',
			contexts: ['global'],
			keywords: ['help', 'keys', 'hotkeys'],
			action: () => {
				if (browser) {
					window.dispatchEvent(new CustomEvent('mysa-mail:show-shortcuts'));
				}
			}
		},

		// === QUICK ACTIONS (Context-aware) ===
		{
			id: 'quick-accept-classification',
			label: 'Accept Classification',
			description: 'Accept the current email classification',
			icon: 'CheckCircle',
			category: 'quick-actions',
			shortcut: 'a',
			contexts: ['triage'],
			keywords: ['approve', 'confirm', 'yes'],
			action: () => {
				if (browser) {
					window.dispatchEvent(new CustomEvent('mysa-mail:triage-accept'));
				}
			}
		},
		{
			id: 'quick-skip',
			label: 'Skip Email',
			description: 'Skip current email and move to next',
			icon: 'SkipForward',
			category: 'quick-actions',
			shortcut: 's',
			contexts: ['triage'],
			keywords: ['next', 'pass'],
			action: () => {
				if (browser) {
					window.dispatchEvent(new CustomEvent('mysa-mail:triage-skip'));
				}
			}
		},
		{
			id: 'quick-archive',
			label: 'Archive Message',
			description: 'Archive the current message',
			icon: 'Folder',
			category: 'quick-actions',
			shortcut: 'e',
			contexts: ['message', 'inbox'],
			keywords: ['store', 'file', 'done'],
			action: () => {
				if (browser) {
					window.dispatchEvent(new CustomEvent('mysa-mail:archive'));
				}
			}
		},
		{
			id: 'quick-reply',
			label: 'Reply',
			description: 'Reply to current message',
			icon: 'Reply',
			category: 'quick-actions',
			shortcut: 'r',
			contexts: ['message'],
			keywords: ['respond', 'answer'],
			action: () => {
				if (browser) {
					window.dispatchEvent(new CustomEvent('mysa-mail:reply'));
				}
			}
		},
		{
			id: 'quick-forward',
			label: 'Forward',
			description: 'Forward current message',
			icon: 'Forward',
			category: 'quick-actions',
			shortcut: 'f',
			contexts: ['message'],
			keywords: ['send', 'share'],
			action: () => {
				if (browser) {
					window.dispatchEvent(new CustomEvent('mysa-mail:forward'));
				}
			}
		},

		// === SEARCH ===
		{
			id: 'search-emails',
			label: 'Search Emails',
			description: 'Search through all emails',
			icon: 'Search',
			category: 'search',
			shortcut: '/',
			contexts: ['global'],
			keywords: ['find', 'query'],
			action: () => goto('/search')
		},
		{
			id: 'search-rules',
			label: 'Search Rules',
			description: 'Find specific rules',
			icon: 'FileText',
			category: 'search',
			contexts: ['global'],
			keywords: ['find', 'routing'],
			action: () => goto('/rules?search=true')
		}
	];
}

// =============================================================================
// STORE IMPLEMENTATION
// =============================================================================

function loadRecentCommands(): string[] {
	if (!browser) return [];
	try {
		const stored = localStorage.getItem(RECENT_COMMANDS_KEY);
		if (stored) {
			const parsed = JSON.parse(stored) as RecentCommand[];
			return parsed
				.sort((a, b) => b.usedAt - a.usedAt)
				.slice(0, MAX_RECENT_COMMANDS)
				.map((r) => r.commandId);
		}
	} catch (e) {
		console.warn('Failed to load recent commands:', e);
	}
	return [];
}

function saveRecentCommands(commandIds: string[]) {
	if (!browser) return;
	try {
		const entries: RecentCommand[] = commandIds.map((id, index) => ({
			commandId: id,
			usedAt: Date.now() - index // Preserve order
		}));
		localStorage.setItem(RECENT_COMMANDS_KEY, JSON.stringify(entries));
	} catch (e) {
		console.warn('Failed to save recent commands:', e);
	}
}

function createCommandsStore() {
	const commands = createCommands();
	const initialState: CommandsState = {
		commands,
		recentCommandIds: loadRecentCommands(),
		currentContext: 'global',
		searchQuery: '',
		isEmailSearchMode: false
	};

	const { subscribe, set, update } = writable<CommandsState>(initialState);

	return {
		subscribe,

		/** Set current page context */
		setContext(context: CommandContext) {
			update((s) => ({ ...s, currentContext: context }));
		},

		/** Set search query */
		setSearchQuery(query: string) {
			const isEmailSearchMode = query.startsWith('>');
			update((s) => ({ ...s, searchQuery: query, isEmailSearchMode }));
		},

		/** Clear search query */
		clearSearchQuery() {
			update((s) => ({ ...s, searchQuery: '', isEmailSearchMode: false }));
		},

		/** Record command usage (for recent commands) */
		recordCommandUsage(commandId: string) {
			update((s) => {
				// Remove if exists, add to front
				const filtered = s.recentCommandIds.filter((id) => id !== commandId);
				const newRecent = [commandId, ...filtered].slice(0, MAX_RECENT_COMMANDS);
				saveRecentCommands(newRecent);
				return { ...s, recentCommandIds: newRecent };
			});
		},

		/** Execute a command by ID */
		executeCommand(commandId: string) {
			const state = get({ subscribe });
			const command = state.commands.find((c) => c.id === commandId);
			if (command) {
				this.recordCommandUsage(commandId);
				command.action();
			}
		},

		/** Get a command by ID */
		getCommand(commandId: string): Command | undefined {
			const state = get({ subscribe });
			return state.commands.find((c) => c.id === commandId);
		},

		/** Reset search state */
		reset() {
			update((s) => ({ ...s, searchQuery: '', isEmailSearchMode: false }));
		}
	};
}

export const commandsStore = createCommandsStore();

// =============================================================================
// DERIVED STORES
// =============================================================================

/** All commands */
export const allCommands = derived(commandsStore, ($s) => $s.commands);

/** Current search query */
export const commandSearchQuery = derived(commandsStore, ($s) => $s.searchQuery);

/** Whether in email search mode (query starts with >) */
export const isEmailSearchMode = derived(commandsStore, ($s) => $s.isEmailSearchMode);

/** Recent commands as full Command objects */
export const recentCommands = derived(commandsStore, ($s) => {
	return $s.recentCommandIds
		.map((id) => $s.commands.find((c) => c.id === id))
		.filter((c): c is Command => c !== undefined);
});

/** Filtered and scored commands based on search query */
export const filteredCommands = derived(commandsStore, ($s) => {
	if ($s.isEmailSearchMode) {
		return []; // In email search mode, we don't show commands
	}
	return searchCommands($s.commands, $s.searchQuery, $s.currentContext);
});

/** Commands grouped by category */
export const groupedCommands = derived(
	[filteredCommands, recentCommands, commandSearchQuery],
	([$filtered, $recent, $query]) => {
		// If there's a query, don't show recent section
		const showRecent = !$query.trim();

		const groups: Record<CommandCategory, typeof $filtered> = {
			recent: showRecent ? $recent.map((c) => ({ ...c, matchScore: 0, matchedIndices: [] })) : [],
			navigation: $filtered.filter((c) => c.category === 'navigation'),
			actions: $filtered.filter((c) => c.category === 'actions'),
			'quick-actions': $filtered.filter((c) => c.category === 'quick-actions'),
			search: $filtered.filter((c) => c.category === 'search')
		};

		return groups;
	}
);

/** Flat list of visible commands (for keyboard navigation) */
export const visibleCommandsList = derived(groupedCommands, ($groups) => {
	return [
		...$groups.recent,
		...$groups.navigation,
		...$groups.actions,
		...$groups['quick-actions'],
		...$groups.search
	];
});

/** Category display names */
export const categoryLabels: Record<CommandCategory, string> = {
	recent: 'Recent',
	navigation: 'Navigation',
	actions: 'Actions',
	'quick-actions': 'Quick Actions',
	search: 'Search'
};
