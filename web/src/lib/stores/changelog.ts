/**
 * Changelog Store
 * 
 * Tracks user actions for undo functionality.
 */

import { writable, derived } from 'svelte/store';
import { browser } from '$app/environment';

export interface ChangelogEntry {
	id: string;
	action: string;
	entityType: 'message' | 'group' | 'rule' | 'subscription' | 'bucket';
	entityId: string;
	entityName: string;
	timestamp: Date;
	canUndo: boolean;
	undone?: boolean;
}

interface ChangelogState {
	entries: ChangelogEntry[];
	isLoading: boolean;
}

function createChangelogStore() {
	const { subscribe, set, update } = writable<ChangelogState>({
		entries: [],
		isLoading: false
	});

	return {
		subscribe,
		addEntry: (entry: Omit<ChangelogEntry, 'id' | 'timestamp'>) => {
			const newEntry: ChangelogEntry = {
				...entry,
				id: `changelog-${Date.now()}`,
				timestamp: new Date()
			};
			update(state => ({
				...state,
				entries: [newEntry, ...state.entries].slice(0, 100) // Keep last 100
			}));
			
			// Save to localStorage
			if (browser) {
				update(state => {
					localStorage.setItem('changelog', JSON.stringify(state.entries));
					return state;
				});
			}
		},
		undoEntry: (id: string) => {
			update(state => ({
				...state,
				entries: state.entries.map(e => 
					e.id === id ? { ...e, undone: true } : e
				)
			}));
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
					set({ entries, isLoading: false });
				} catch (e) {
					console.error('Failed to load changelog:', e);
				}
			}
		},
		clear: () => {
			set({ entries: [], isLoading: false });
			if (browser) {
				localStorage.removeItem('changelog');
			}
		}
	};
}

export const changelogStore = createChangelogStore();

// Filtered changelog (excluding undone entries)
export const filteredChangelog = derived(changelogStore, $changelog => 
	$changelog.entries.filter(e => !e.undone)
);
