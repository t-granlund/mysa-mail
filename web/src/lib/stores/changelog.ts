// Changelog Store - Track recent actions for undo support
import { writable, derived, get } from 'svelte/store';
import type { StorageBucket } from '$lib/types/api';
import { undoManager } from '$lib/undo';

/** Changelog entry types */
export type ChangelogEntryType =
	| 'triage_accept'
	| 'triage_reclassify'
	| 'message_move'
	| 'message_archive'
	| 'message_delete'
	| 'tag_add'
	| 'tag_remove'
	| 'rule_create'
	| 'rule_update'
	| 'rule_delete'
	| 'subscription_keep'
	| 'subscription_unsubscribe'
	| 'bulk_action';

/** Filter categories for changelog */
export type ChangelogFilterCategory =
	| 'all'
	| 'triage'
	| 'rules'
	| 'subscriptions'
	| 'moves'
	| 'deletes';

/** Changelog entry */
export interface ChangelogEntry {
	id: string;
	type: ChangelogEntryType;
	timestamp: Date;
	messageId?: string;
	messageIds?: string[]; // For bulk actions
	subject?: string;
	bucket?: StorageBucket;
	fromBucket?: StorageBucket;
	toBucket?: StorageBucket;
	tag?: string;
	ruleId?: string;
	ruleName?: string;
	undone: boolean;
	undoable: boolean;
	count?: number; // For bulk actions
	details?: Record<string, unknown>;
}

/** Changelog state shape */
export interface ChangelogState {
	entries: ChangelogEntry[];
	maxEntries: number;
	loaded: boolean;
	loading: boolean;
	filter: ChangelogFilterCategory;
}

const STORAGE_KEY = 'mysa-mail-changelog';

const initialState: ChangelogState = {
	entries: [],
	maxEntries: 200,
	loaded: false,
	loading: false,
	filter: 'all'
};

function generateId(): string {
	return `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

/** Serialize entries for localStorage */
function serializeEntries(entries: ChangelogEntry[]): string {
	return JSON.stringify(
		entries.map((e) => ({
			...e,
			timestamp: e.timestamp.toISOString()
		}))
	);
}

/** Deserialize entries from localStorage */
function deserializeEntries(json: string): ChangelogEntry[] {
	try {
		const parsed = JSON.parse(json);
		return parsed.map((e: Record<string, unknown>) => ({
			...e,
			timestamp: new Date(e.timestamp as string)
		}));
	} catch {
		return [];
	}
}

/** Map entry types to filter categories */
function getFilterCategory(type: ChangelogEntryType): ChangelogFilterCategory {
	switch (type) {
		case 'triage_accept':
		case 'triage_reclassify':
			return 'triage';
		case 'rule_create':
		case 'rule_update':
		case 'rule_delete':
			return 'rules';
		case 'subscription_keep':
		case 'subscription_unsubscribe':
			return 'subscriptions';
		case 'message_move':
		case 'message_archive':
			return 'moves';
		case 'message_delete':
			return 'deletes';
		default:
			return 'all';
	}
}

/** Get icon for entry type */
export function getEntryIcon(type: ChangelogEntryType): string {
	switch (type) {
		case 'triage_accept':
		case 'triage_reclassify':
			return 'RefreshCw';
		case 'message_move':
			return 'FolderInput';
		case 'message_archive':
			return 'Archive';
		case 'message_delete':
			return 'Trash2';
		case 'tag_add':
		case 'tag_remove':
			return 'Tag';
		case 'rule_create':
		case 'rule_update':
			return 'FileText';
		case 'rule_delete':
			return 'Trash2';
		case 'subscription_keep':
			return 'Heart';
		case 'subscription_unsubscribe':
			return 'BellOff';
		case 'bulk_action':
			return 'Layers';
		default:
			return 'Circle';
	}
}

/** Get human-readable description for entry */
export function getEntryDescription(entry: ChangelogEntry): string {
	const count = entry.count || 1;
	const plural = count > 1 ? 's' : '';

	switch (entry.type) {
		case 'triage_accept':
			return `Accepted classification for "${entry.subject || 'message'}"`;
		case 'triage_reclassify':
			return `Reclassified "${entry.subject || 'message'}" to ${formatBucket(entry.toBucket)}`;
		case 'message_move':
			return `Moved ${count} message${plural} to ${formatBucket(entry.toBucket)}`;
		case 'message_archive':
			return `Archived ${count} message${plural}`;
		case 'message_delete':
			return `Deleted ${count} message${plural}`;
		case 'tag_add':
			return `Added tag "${entry.tag}" to message`;
		case 'tag_remove':
			return `Removed tag "${entry.tag}" from message`;
		case 'rule_create':
			return `Created rule "${entry.ruleName}"`;
		case 'rule_update':
			return `Updated rule "${entry.ruleName}"`;
		case 'rule_delete':
			return `Deleted rule "${entry.ruleName}"`;
		case 'subscription_keep':
			return `Kept subscription from ${entry.subject || 'sender'}`;
		case 'subscription_unsubscribe':
			return `Unsubscribed from ${entry.subject || 'sender'}`;
		case 'bulk_action':
			return `Bulk action on ${count} message${plural}`;
		default:
			return 'Unknown action';
	}
}

/** Format bucket name for display */
function formatBucket(bucket?: StorageBucket): string {
	if (!bucket) return 'Unknown';
	return bucket
		.replace(/_/g, ' ')
		.replace(/\b\w/g, (c) => c.toUpperCase());
}

function createChangelogStore() {
	const { subscribe, set, update } = writable<ChangelogState>(initialState);

	/** Persist entries to localStorage */
	function persist(entries: ChangelogEntry[]) {
		try {
			if (typeof window !== 'undefined') {
				localStorage.setItem(STORAGE_KEY, serializeEntries(entries));
			}
		} catch {
			// localStorage might be unavailable
		}
	}

	return {
		subscribe,

		/** Load history from localStorage */
		loadHistory() {
			update((s) => ({ ...s, loading: true }));

			try {
				if (typeof window !== 'undefined') {
					const stored = localStorage.getItem(STORAGE_KEY);
					if (stored) {
						const entries = deserializeEntries(stored);
						update((s) => ({
							...s,
							entries,
							loaded: true,
							loading: false
						}));
						return;
					}
				}
			} catch {
				// localStorage might be unavailable
			}

			update((s) => ({ ...s, loaded: true, loading: false }));
		},

		/** Add a new changelog entry */
		addEntry(entry: Omit<ChangelogEntry, 'id' | 'timestamp' | 'undone' | 'undoable'> & { undoable?: boolean }) {
			update((s) => {
				const newEntry: ChangelogEntry = {
					...entry,
					id: generateId(),
					timestamp: new Date(),
					undone: false,
					undoable: entry.undoable ?? true
				};

				// Add to front, trim to max entries
				const entries = [newEntry, ...s.entries].slice(0, s.maxEntries);
				persist(entries);
				return { ...s, entries };
			});
		},

		/** Undo a specific entry (performs the undo action via undoManager) */
		async undoEntry(entryId: string): Promise<boolean> {
			const state = get({ subscribe });
			const entry = state.entries.find((e) => e.id === entryId);

			if (!entry || entry.undone || !entry.undoable) {
				return false;
			}

			// Try to find a matching action in undoManager by entity ID
			// The undoManager tracks actual undo callbacks, changelog just tracks history
			const entityId = entry.messageId || entry.ruleId || entry.messageIds?.[0];
			
			if (entityId) {
				// Attempt to undo via undoManager if it has a matching action
				// This will call the actual API to reverse the action
				const undoManagerState = get(undoManager);
				const matchingAction = undoManagerState.undoStack.find(
					(action) => action.entityIds?.includes(entityId)
				);
				
				if (matchingAction) {
					const result = await undoManager.undoById(matchingAction.id);
					if (!result.success) {
						return false;
					}
				}
			}

			// Mark as undone in changelog (whether or not undoManager had a matching action)
			update((s) => {
				const entries = s.entries.map((e) =>
					e.id === entryId ? { ...e, undone: true } : e
				);
				persist(entries);
				return { ...s, entries };
			});

			return true;
		},

		/** Mark an entry as undone (without performing undo) */
		markAsUndone(entryId: string) {
			update((s) => {
				const entries = s.entries.map((e) =>
					e.id === entryId ? { ...e, undone: true } : e
				);
				persist(entries);
				return { ...s, entries };
			});
		},

		/** Set the active filter */
		setFilter(filter: ChangelogFilterCategory) {
			update((s) => ({ ...s, filter }));
		},

		/** Get the most recent undoable entry */
		getLastUndoable(): ChangelogEntry | null {
			const state = get({ subscribe });
			return state.entries.find((e) => !e.undone && e.undoable) ?? null;
		},

		/** Get recent entries by type */
		getByType(type: ChangelogEntryType): ChangelogEntry[] {
			const state = get({ subscribe });
			return state.entries.filter((e) => e.type === type && !e.undone);
		},

		/** Get entries for a specific message */
		getByMessageId(messageId: string): ChangelogEntry[] {
			const state = get({ subscribe });
			return state.entries.filter((e) => e.messageId === messageId);
		},

		/** Clear old entries (keep last N) */
		clearOldEntries(keepCount: number = 50) {
			update((s) => {
				const entries = s.entries.slice(0, keepCount);
				persist(entries);
				return { ...s, entries };
			});
		},

		/** Clear all entries */
		clear() {
			update((s) => {
				persist([]);
				return { ...s, entries: [] };
			});
		},

		/** Reset store */
		reset() {
			set(initialState);
		}
	};
}

export const changelogStore = createChangelogStore();

// Derived stores
export const changelog = derived(changelogStore, ($s) => $s.entries);
export const changelogFilter = derived(changelogStore, ($s) => $s.filter);
export const changelogLoading = derived(changelogStore, ($s) => $s.loading);

export const filteredChangelog = derived(changelogStore, ($s) => {
	if ($s.filter === 'all') {
		return $s.entries;
	}
	return $s.entries.filter((e) => getFilterCategory(e.type) === $s.filter);
});

export const recentChanges = derived(changelogStore, ($s) => $s.entries.slice(0, 10));

export const undoableChanges = derived(changelogStore, ($s) =>
	$s.entries.filter((e) => !e.undone && e.undoable)
);

export const lastChange = derived(changelogStore, ($s) => $s.entries[0] ?? null);

export const lastUndoable = derived(changelogStore, ($s) =>
	$s.entries.find((e) => !e.undone && e.undoable) ?? null
);

// Stats derived stores
export const changelogStats = derived(changelogStore, ($s) => {
	const now = new Date();
	const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate());

	const todayEntries = $s.entries.filter((e) => e.timestamp >= startOfToday);

	return {
		actionsToday: todayEntries.length,
		messagesTriaged: todayEntries.filter(
			(e) => e.type === 'triage_accept' || e.type === 'triage_reclassify'
		).length,
		rulesCreated: todayEntries.filter((e) => e.type === 'rule_create').length,
		messagesMoved: todayEntries.filter(
			(e) => e.type === 'message_move' || e.type === 'message_archive'
		).length,
		messagesDeleted: todayEntries.filter((e) => e.type === 'message_delete').length,
		undoableCount: $s.entries.filter((e) => !e.undone && e.undoable).length
	};
});

// Group entries by date
export const groupedChangelog = derived(filteredChangelog, ($entries) => {
	const now = new Date();
	const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate());
	const startOfYesterday = new Date(startOfToday.getTime() - 24 * 60 * 60 * 1000);
	const startOfWeek = new Date(startOfToday.getTime() - 7 * 24 * 60 * 60 * 1000);

	const groups: { label: string; entries: ChangelogEntry[] }[] = [
		{ label: 'Today', entries: [] },
		{ label: 'Yesterday', entries: [] },
		{ label: 'This Week', entries: [] },
		{ label: 'Older', entries: [] }
	];

	for (const entry of $entries) {
		if (entry.timestamp >= startOfToday) {
			groups[0].entries.push(entry);
		} else if (entry.timestamp >= startOfYesterday) {
			groups[1].entries.push(entry);
		} else if (entry.timestamp >= startOfWeek) {
			groups[2].entries.push(entry);
		} else {
			groups[3].entries.push(entry);
		}
	}

	// Return only non-empty groups
	return groups.filter((g) => g.entries.length > 0);
});
