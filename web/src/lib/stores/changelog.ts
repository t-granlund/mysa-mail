/**
 * Changelog Store
 *
 * Tracks user actions for undo functionality.
 */

import { writable, derived } from 'svelte/store';
import { browser } from '$app/environment';

export type ChangelogEntityType =
	| 'message'
	| 'message_delete'
	| 'group'
	| 'rule'
	| 'subscription'
	| 'bucket';
export type ChangelogFilterCategory =
	| 'all'
	| 'triage'
	| 'rules'
	| 'subscriptions'
	| 'moves'
	| 'deletes';

export interface ChangelogEntry {
	id: string;
	action?: string;
	type?: ChangelogEntityType;
	entityType?: ChangelogEntityType;
	entityId?: string;
	entityName?: string;
	messageId?: string;
	subject?: string;
	fromBucket?: string;
	toBucket?: string;
	tag?: string;
	ruleName?: string;
	timestamp: Date;
	canUndo?: boolean;
	undoable?: boolean;
	undone?: boolean;
	details?: string;
	messageIds?: string[];
}

interface ChangelogState {
	entries: ChangelogEntry[];
	isLoading: boolean;
	filter: ChangelogFilterCategory;
}

function createChangelogStore() {
	const { subscribe, set, update } = writable<ChangelogState>({
		entries: [],
		isLoading: false,
		filter: 'all'
	});

	return {
		subscribe,
		addEntry: (entry: Omit<ChangelogEntry, 'id' | 'timestamp'>) => {
			const entityType = entry.entityType ?? entry.type ?? 'message';
			const newEntry: ChangelogEntry = {
				...entry,
				entityType,
				entityId: entry.entityId ?? entry.messageId ?? `entry-${Date.now()}`,
				entityName: entry.entityName ?? entry.subject ?? entry.action ?? 'Change',
				canUndo: entry.canUndo ?? entry.undoable ?? false,
				type: entry.type ?? entityType,
				undoable: entry.undoable ?? entry.canUndo,
				id: `changelog-${Date.now()}`,
				timestamp: new Date()
			};
			update((state) => ({
				...state,
				entries: [newEntry, ...state.entries].slice(0, 100) // Keep last 100
			}));

			// Save to localStorage
			if (browser) {
				update((state) => {
					localStorage.setItem('changelog', JSON.stringify(state.entries));
					return state;
				});
			}
		},
		setFilter: (filter: ChangelogFilterCategory) => update((state) => ({ ...state, filter })),
		undoEntry: (id: string) => {
			let found = false;
			update((state) => ({
				...state,
				entries: state.entries.map((e) => {
					if (e.id !== id) return e;
					found = true;
					return { ...e, undone: true };
				})
			}));
			return found;
		},
		loadHistory: () => {
			if (!browser) return;
			const saved = localStorage.getItem('changelog');
			if (saved) {
				try {
					const entries = JSON.parse(saved).map((e: any) => ({
						...e,
						timestamp: new Date(e.timestamp)
					}));
					set({ entries, isLoading: false, filter: 'all' });
				} catch (e) {
					console.error('Failed to load changelog:', e);
				}
			}
		},
		clearOldEntries: (keep = 100) =>
			update((state) => ({ ...state, entries: state.entries.slice(0, keep) })),
		clear: () => {
			set({ entries: [], isLoading: false, filter: 'all' });
			if (browser) {
				localStorage.removeItem('changelog');
			}
		}
	};
}

export const changelogStore = createChangelogStore();
export const changelog = derived(changelogStore, ($changelog) => $changelog.entries);
export const changelogLoading = derived(changelogStore, ($changelog) => $changelog.isLoading);

export const changelogFilter = derived(changelogStore, ($changelog) => $changelog.filter);

// Filtered changelog (excluding undone entries)
export const filteredChangelog = derived(changelogStore, ($changelog) =>
	$changelog.entries.filter((e) => !e.undone)
);

export const undoableChanges = derived(changelogStore, ($changelog) =>
	$changelog.entries.filter((entry) => (entry.undoable ?? entry.canUndo) && !entry.undone)
);
export const lastUndoable = derived(undoableChanges, ($entries) => $entries[0] ?? null);

export const changelogStats = derived(changelogStore, ($changelog) => {
	const today = new Date().toDateString();
	const entriesToday = $changelog.entries.filter(
		(entry) => entry.timestamp.toDateString() === today
	);
	return {
		actionsToday: entriesToday.length,
		messagesTriaged: entriesToday.filter((entry) => entry.entityType === 'message').length,
		rulesCreated: entriesToday.filter((entry) => entry.entityType === 'rule').length,
		undoableCount: $changelog.entries.filter(
			(entry) => (entry.undoable ?? entry.canUndo) && !entry.undone
		).length
	};
});

export const groupedChangelog = derived(filteredChangelog, ($entries) => {
	const groups = new Map<string, ChangelogEntry[]>();
	for (const entry of $entries) {
		const label = entry.timestamp.toDateString();
		groups.set(label, [...(groups.get(label) ?? []), entry]);
	}
	return [...groups.entries()].map(([label, entries]) => ({ label, entries }));
});

export function getEntryIcon(type: ChangelogEntityType | undefined): string {
	switch (type) {
		case 'message':
			return 'Mail';
		case 'rule':
			return 'Workflow';
		case 'subscription':
			return 'Bell';
		case 'group':
			return 'Layers';
		case 'bucket':
			return 'Folder';
		default:
			return 'History';
	}
}

export function getEntryDescription(entry: ChangelogEntry): string {
	return `${entry.action} ${entry.entityName}`.trim();
}
