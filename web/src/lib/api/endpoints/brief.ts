// Daily Brief API Endpoints with Demo Mode Support
import { api, apiWithDemoFallback } from '../client';
import {
	demoDailyBrief,
	getAllDemoBucketSummaries,
	getDemoBucketSummary,
	demoUnreadCounts,
	demoInsights,
	demoWeeklySummary,
	demoEmails
} from '../demoData';
import type { DailyBrief, BucketSummary, StorageBucket, ClassifiedMessage } from '$lib/types/api';

/** Get today's daily brief */
export async function getDailyBrief(): Promise<DailyBrief> {
	return apiWithDemoFallback(() => api.get('/brief/today'), demoDailyBrief);
}

/** Get brief for a specific date */
export async function getBriefForDate(date: string): Promise<DailyBrief> {
	return apiWithDemoFallback(() => api.get(`/brief/${date}`), { ...demoDailyBrief, date });
}

/** Get bucket summary for all buckets */
export async function getAllBucketSummaries(): Promise<BucketSummary[]> {
	return apiWithDemoFallback(() => api.get('/brief/buckets'), getAllDemoBucketSummaries);
}

/** Get summary for a specific bucket */
export async function getBucketSummary(bucket: StorageBucket): Promise<BucketSummary> {
	return apiWithDemoFallback(
		() => api.get(`/brief/buckets/${bucket}`),
		() =>
			getDemoBucketSummary(bucket) ?? {
				bucket,
				name: bucket,
				count: 0,
				totalCount: 0,
				unread: 0,
				unreadCount: 0
			}
	);
}

/** Get urgent messages */
export async function getUrgentMessages(limit?: number): Promise<ClassifiedMessage[]> {
	return apiWithDemoFallback(
		() => api.get('/brief/urgent', { params: { limit: limit ?? 10 } }),
		() =>
			demoEmails
				.filter((e) => e.classification?.overlayTags.includes('urgent'))
				.slice(0, limit ?? 10)
	);
}

/** Get action required messages */
export async function getActionRequiredMessages(limit?: number): Promise<ClassifiedMessage[]> {
	return apiWithDemoFallback(
		() => api.get('/brief/action-required', { params: { limit: limit ?? 10 } }),
		() =>
			demoEmails
				.filter((e) => e.classification?.overlayTags.includes('action_required'))
				.slice(0, limit ?? 10)
	);
}

/** Get waiting on messages */
export async function getWaitingOnMessages(limit?: number): Promise<ClassifiedMessage[]> {
	return apiWithDemoFallback(
		() => api.get('/brief/waiting-on', { params: { limit: limit ?? 10 } }),
		() =>
			demoEmails
				.filter((e) => e.classification?.overlayTags.includes('waiting_on'))
				.slice(0, limit ?? 10)
	);
}

/** Get unread count by bucket */
export async function getUnreadCounts(): Promise<Record<StorageBucket, number>> {
	return apiWithDemoFallback(() => api.get('/brief/unread-counts'), demoUnreadCounts);
}

/** Get recent activity/insights */
export async function getInsights(): Promise<string[]> {
	return apiWithDemoFallback(() => api.get('/brief/insights'), demoInsights);
}

/** Get weekly summary */
export async function getWeeklySummary(): Promise<{
	totalProcessed: number;
	byBucket: Record<StorageBucket, number>;
	topSenders: { email: string; count: number }[];
	busiestDay: string;
	averageDailyCount: number;
}> {
	return apiWithDemoFallback(() => api.get('/brief/weekly'), demoWeeklySummary);
}
