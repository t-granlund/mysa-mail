import type { PageLoad } from './$types';
import { getSubscriptions, getSubscriptionStats } from '$lib/api/endpoints/subscriptions';
import type { SubscriptionCard, SubscriptionStatus } from '$lib/types/api';

export interface SubscriptionsPageData {
	subscriptions: SubscriptionCard[];
	stats: {
		total: number;
		kept: number;
		unsubscribed: number;
		pending: number;
		review: number;
		frequencyBreakdown: Record<string, number>;
	};
	counts: {
		pending: number;
		kept: number;
		unsubscribed: number;
	};
}

export const load: PageLoad = async (): Promise<SubscriptionsPageData> => {
	try {
		// Fetch all subscriptions and stats in parallel
		const [subscriptions, stats] = await Promise.all([
			getSubscriptions({ sortBy: 'lastReceived', sortOrder: 'desc' }),
			getSubscriptionStats()
		]);

		// Calculate counts by status
		const counts = {
			pending: subscriptions.filter((s) => s.status === 'pending' || s.status === 'review').length,
			kept: subscriptions.filter((s) => s.status === 'kept').length,
			unsubscribed: subscriptions.filter((s) => s.status === 'unsubscribed').length
		};

		return {
			subscriptions,
			stats,
			counts
		};
	} catch (error) {
		console.error('Failed to load subscriptions:', error);
		// Return empty data on error - page will handle empty state
		return {
			subscriptions: [],
			stats: {
				total: 0,
				kept: 0,
				unsubscribed: 0,
				pending: 0,
				review: 0,
				frequencyBreakdown: {}
			},
			counts: {
				pending: 0,
				kept: 0,
				unsubscribed: 0
			}
		};
	}
};
