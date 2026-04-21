// Groups Store - Reactive state for email groups/conversations
import { writable, derived, get } from 'svelte/store';
import * as groupsApi from '$lib/api/endpoints/groups';
import type { EmailGroup, ClassifiedMessage, PaginatedResponse } from '$lib/types/api';

/** Participant info with message stats */
export interface GroupParticipant {
	email: string;
	name?: string;
	messageCount: number;
}

/** Filter options for groups */
export interface GroupFilters {
	participantEmail?: string;
	startDate?: string;
	endDate?: string;
	hasAttachments?: boolean;
	minMessages?: number;
}

/** Sort options for groups */
export type GroupSortBy = 'latestMessage' | 'messageCount' | 'participantCount';

/** Groups state shape */
export interface GroupsState {
	groups: EmailGroup[];
	currentGroup: EmailGroup | null;
	groupMessages: ClassifiedMessage[];
	participants: GroupParticipant[];
	total: number;
	page: number;
	pageSize: number;
	hasMore: boolean;
	isLoading: boolean;
	isLoadingMessages: boolean;
	error: string | null;
	sortBy: GroupSortBy;
	sortOrder: 'asc' | 'desc';
	filters: GroupFilters;
}

const initialState: GroupsState = {
	groups: [],
	currentGroup: null,
	groupMessages: [],
	participants: [],
	total: 0,
	page: 1,
	pageSize: 20,
	hasMore: false,
	isLoading: false,
	isLoadingMessages: false,
	error: null,
	sortBy: 'latestMessage',
	sortOrder: 'desc',
	filters: {}
};

function createGroupsStore() {
	const { subscribe, set, update } = writable<GroupsState>(initialState);

	return {
		subscribe,

		/** Load groups with current filters and sorting */
		async loadGroups() {
			update((s) => ({ ...s, isLoading: true, error: null }));

			try {
				const state = get({ subscribe });
				const response = await groupsApi.getGroups({
					page: 1,
					pageSize: state.pageSize,
					sortBy: state.sortBy,
					sortOrder: state.sortOrder
				});

				update((s) => ({
					...s,
					groups: response.items,
					total: response.total,
					page: 1,
					hasMore: response.hasMore,
					isLoading: false
				}));
			} catch (error) {
				update((s) => ({
					...s,
					isLoading: false,
					error: error instanceof Error ? error.message : 'Failed to load groups'
				}));
			}
		},

		/** Load next page of groups */
		async loadMoreGroups() {
			const state = get({ subscribe });
			if (!state.hasMore || state.isLoading) return;

			update((s) => ({ ...s, isLoading: true }));

			try {
				const response = await groupsApi.getGroups({
					page: state.page + 1,
					pageSize: state.pageSize,
					sortBy: state.sortBy,
					sortOrder: state.sortOrder
				});

				update((s) => ({
					...s,
					groups: [...s.groups, ...response.items],
					page: s.page + 1,
					hasMore: response.hasMore,
					isLoading: false
				}));
			} catch (error) {
				update((s) => ({
					...s,
					isLoading: false,
					error: error instanceof Error ? error.message : 'Failed to load more groups'
				}));
			}
		},

		/** Load a single group by ID */
		async loadGroup(groupId: string) {
			update((s) => ({ ...s, isLoading: true, error: null, currentGroup: null }));

			try {
				const group = await groupsApi.getGroup(groupId);
				update((s) => ({
					...s,
					currentGroup: group,
					isLoading: false
				}));
				return group;
			} catch (error) {
				update((s) => ({
					...s,
					isLoading: false,
					error: error instanceof Error ? error.message : 'Failed to load group'
				}));
				return null;
			}
		},

		/** Load messages for a group */
		async loadGroupMessages(groupId: string) {
			update((s) => ({ ...s, isLoadingMessages: true, error: null }));

			try {
				const response = await groupsApi.getGroupMessages(groupId, {
					page: 1,
					pageSize: 100 // Load more messages for thread view
				});

				update((s) => ({
					...s,
					groupMessages: response.items,
					isLoadingMessages: false
				}));
				return response.items;
			} catch (error) {
				update((s) => ({
					...s,
					isLoadingMessages: false,
					error: error instanceof Error ? error.message : 'Failed to load messages'
				}));
				return [];
			}
		},

		/** Load participants for a group */
		async loadGroupParticipants(groupId: string) {
			try {
				const participants = await groupsApi.getGroupParticipants(groupId);
				update((s) => ({ ...s, participants }));
				return participants;
			} catch (error) {
				console.error('Failed to load participants:', error);
				return [];
			}
		},

		/** Set sort option */
		setSort(sortBy: GroupSortBy, sortOrder: 'asc' | 'desc' = 'desc') {
			update((s) => ({ ...s, sortBy, sortOrder }));
			this.loadGroups();
		},

		/** Set filters */
		setFilters(filters: GroupFilters) {
			update((s) => ({ ...s, filters }));
			this.loadGroups();
		},

		/** Clear all filters */
		clearFilters() {
			update((s) => ({ ...s, filters: {} }));
			this.loadGroups();
		},

		/** Clear current group and messages */
		clearCurrentGroup() {
			update((s) => ({
				...s,
				currentGroup: null,
				groupMessages: [],
				participants: []
			}));
		},

		/** Reset store to initial state */
		reset() {
			set(initialState);
		}
	};
}

export const groupsStore = createGroupsStore();

// Derived stores for convenience
export const groups = derived(groupsStore, ($s) => $s.groups);
export const currentGroup = derived(groupsStore, ($s) => $s.currentGroup);
export const groupMessages = derived(groupsStore, ($s) => $s.groupMessages);
export const groupParticipants = derived(groupsStore, ($s) => $s.participants);
export const groupsLoading = derived(groupsStore, ($s) => $s.isLoading);
export const groupMessagesLoading = derived(groupsStore, ($s) => $s.isLoadingMessages);
export const groupsError = derived(groupsStore, ($s) => $s.error);
export const hasMoreGroups = derived(groupsStore, ($s) => $s.hasMore);
export const groupsTotal = derived(groupsStore, ($s) => $s.total);
export const groupsSortBy = derived(groupsStore, ($s) => $s.sortBy);
export const groupsFilters = derived(groupsStore, ($s) => $s.filters);

// Helper derived store - groups filtered by local criteria
export const filteredGroups = derived(
	[groups, groupsStore],
	([$groups, $state]) => {
		let result = [...$groups];

		// Filter by minimum messages
		if ($state.filters.minMessages) {
			result = result.filter((g) => g.messageCount >= ($state.filters.minMessages || 0));
		}

		return result;
	}
);
