// Brief Store - Reactive state for daily brief
import { writable, derived, get } from 'svelte/store';
import * as briefApi from '$lib/api/endpoints/brief';
import { demoDailyBrief, getAllDemoBucketSummaries, demoUnreadCounts } from '$lib/api/demoData';
import type { DailyBrief, BucketSummary, ClassifiedMessage, StorageBucket } from '$lib/types/api';

/** Brief state shape */
export interface BriefState {
	brief: DailyBrief | null;
	bucketSummaries: BucketSummary[];
	unreadCounts: Record<StorageBucket, number>;
	isLoading: boolean;
	error: string | null;
	lastUpdated: Date | null;
}

const initialState: BriefState = {
	brief: null,
	bucketSummaries: [],
	unreadCounts: {} as Record<StorageBucket, number>,
	isLoading: false,
	error: null,
	lastUpdated: null
};

function createBriefStore() {
	const { subscribe, set, update } = writable<BriefState>(initialState);

	return {
		subscribe,

		/** Load today's brief */
		async load() {
			update((s) => ({ ...s, isLoading: true, error: null }));

			try {
				// Timeout promise - 5 seconds
				const timeoutPromise = new Promise<never>((_, reject) => {
					setTimeout(() => reject(new Error('Request timeout')), 5000);
				});
				
				// Race all API calls against timeout
				const [brief, bucketSummaries, unreadCounts] = await Promise.race([
					Promise.all([
						briefApi.getDailyBrief(),
						briefApi.getAllBucketSummaries(),
						briefApi.getUnreadCounts()
					]),
					timeoutPromise
				]);

				// Check if we got empty data - fall back to demo
				if (!brief || !bucketSummaries || bucketSummaries.length === 0) {
					console.info('[Brief] API returned empty data, using demo data');
					const demoBucketSummaries = getAllDemoBucketSummaries();
					update((s) => ({
						...s,
						brief: demoDailyBrief,
						bucketSummaries: demoBucketSummaries,
						unreadCounts: demoUnreadCounts,
						isLoading: false,
						lastUpdated: new Date()
					}));
					return;
				}

				update((s) => ({
					...s,
					brief,
					bucketSummaries,
					unreadCounts,
					isLoading: false,
					lastUpdated: new Date()
				}));
			} catch (error) {
				// Fall back to demo data on timeout or error
				console.warn('[Brief] API failed or timed out, using demo data:', error);
				const demoBucketSummaries = getAllDemoBucketSummaries();
				
				update((s) => ({
					...s,
					brief: demoDailyBrief,
					bucketSummaries: demoBucketSummaries,
					unreadCounts: demoUnreadCounts,
					isLoading: false,
					lastUpdated: new Date(),
					error: null // Clear error since we have demo data
				}));
			}
		},

		/** Refresh just the unread counts */
		async refreshUnreadCounts() {
			try {
				const unreadCounts = await briefApi.getUnreadCounts();
				update((s) => ({ ...s, unreadCounts }));
			} catch (error) {
				console.error('Failed to refresh unread counts:', error);
			}
		},

		/** Get brief for specific date */
		async loadForDate(date: string) {
			update((s) => ({ ...s, isLoading: true, error: null }));

			try {
				const brief = await briefApi.getBriefForDate(date);
				update((s) => ({ ...s, brief, isLoading: false }));
			} catch (error) {
				update((s) => ({
					...s,
					isLoading: false,
					error: error instanceof Error ? error.message : 'Failed to load brief'
				}));
			}
		},

		/** Get unread count for a bucket */
		getUnreadCount(bucket: StorageBucket): number {
			const state = get({ subscribe });
			return state.unreadCounts[bucket] ?? 0;
		},

		/** Reset store */
		reset() {
			set(initialState);
		}
	};
}

export const briefStore = createBriefStore();

// Derived stores
export const dailyBrief = derived(briefStore, ($s) => $s.brief);
export const urgentMessages = derived(briefStore, ($s) => $s.brief?.urgentCount ?? 0);
export const actionRequiredMessages = derived(briefStore, ($s) => $s.brief?.actionRequiredCount ?? 0);
export const waitingOnMessages = derived(briefStore, ($s) => $s.brief?.waitingOnCount ?? 0);
export const bucketSummaries = derived(briefStore, ($s) => $s.bucketSummaries);
export const unreadCounts = derived(briefStore, ($s) => $s.unreadCounts);
export const totalUnread = derived(briefStore, ($s) => $s.brief?.unreadCount ?? 0);
export const briefLoading = derived(briefStore, ($s) => $s.isLoading);
export const briefError = derived(briefStore, ($s) => $s.error);
