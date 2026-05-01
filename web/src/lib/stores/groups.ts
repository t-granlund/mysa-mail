/**
 * Groups Store
 *
 * Manages email groups/conversations.
 */

import { writable, derived } from 'svelte/store';

export interface EmailGroup {
	id: string;
	subject: string;
	participants: string[];
	messageCount: number;
	lastMessageAt: string;
	unread: boolean;
}

export interface GroupParticipant {
	email: string;
	name?: string;
	messageCount: number;
}

export type GroupSortBy =
	| 'date'
	| 'size'
	| 'unread'
	| 'latestMessage'
	| 'messageCount'
	| 'participantCount';
export type GroupFilters = {
	onlyUnread?: boolean;
	searchQuery?: string;
	participantEmail?: string;
	startDate?: string;
	endDate?: string;
	hasAttachments?: boolean;
	minMessages?: number;
};

interface GroupsState {
	groups: EmailGroup[];
	loading: boolean;
	hasMore: boolean;
	sortBy: GroupSortBy;
	filters: GroupFilters;
	selectedGroupId: string | null;
	messagesLoading: boolean;
}

function createGroupsStore() {
	const { subscribe, set, update } = writable<GroupsState>({
		groups: [],
		loading: false,
		hasMore: true,
		sortBy: 'date',
		filters: {},
		selectedGroupId: null,
		messagesLoading: false
	});

	return {
		subscribe,
		setGroups: (groups: EmailGroup[]) => update((s) => ({ ...s, groups, loading: false })),
		setLoading: (loading: boolean) => update((s) => ({ ...s, loading })),
		setHasMore: (hasMore: boolean) => update((s) => ({ ...s, hasMore })),
		setSortBy: (sortBy: GroupSortBy) => update((s) => ({ ...s, sortBy })),
		setSort: (sortBy: GroupSortBy) => update((s) => ({ ...s, sortBy })),
		setFilters: (filters: GroupFilters) => update((s) => ({ ...s, filters })),
		clearFilters: () => update((s) => ({ ...s, filters: {} })),

		selectGroup: (id: string | null) => update((s) => ({ ...s, selectedGroupId: id })),
		setMessagesLoading: (loading: boolean) => update((s) => ({ ...s, messagesLoading: loading })),
		appendGroups: (groups: EmailGroup[]) =>
			update((s) => ({
				...s,
				groups: [...s.groups, ...groups]
			})),
		loadMoreGroups: () => update((s) => ({ ...s, hasMore: false })),
		clear: () =>
			set({
				groups: [],
				loading: false,
				hasMore: true,
				sortBy: 'date',
				filters: {},
				selectedGroupId: null,
				messagesLoading: false
			})
	};
}

export const groupsStore = createGroupsStore();

// Derived stores
export const groupsLoading = derived(groupsStore, ($s) => $s.loading);
export const hasMoreGroups = derived(groupsStore, ($s) => $s.hasMore);
export const groupsSortBy = derived(groupsStore, ($s) => $s.sortBy);
export const groupsFilters = derived(groupsStore, ($s) => $s.filters);
export const groupMessagesLoading = derived(groupsStore, ($s) => $s.messagesLoading);
export const selectedGroup = derived(
	groupsStore,
	($s) => $s.groups.find((g) => g.id === $s.selectedGroupId) || null
);
