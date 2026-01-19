// Automations Page Data Loader
import type { PageLoad } from './$types';
import { getMessages } from '$lib/api/endpoints/messages';
import type { ClassifiedMessage, StorageBucket } from '$lib/types/api';

/** Alert keywords to flag emails that need attention */
const ALERT_KEYWORDS = ['error', 'failed', 'warning', 'alert', 'urgent', 'failure', 'critical'];

export interface AutomationsPageData {
	needsReviewMessages: ClassifiedMessage[];
	lowPriorityMessages: ClassifiedMessage[];
	stats: {
		totalAutomated: number;
		routedToday: number;
		timeSavedMinutes: number;
	};
	error?: string;
}

/** Check if a message contains alert keywords */
function hasAlertKeywords(message: ClassifiedMessage): boolean {
	const searchText = `${message.subject} ${message.bodyPreview}`.toLowerCase();
	return ALERT_KEYWORDS.some(keyword => searchText.includes(keyword));
}

/** Count messages received today */
function countTodayMessages(messages: ClassifiedMessage[]): number {
	const today = new Date();
	today.setHours(0, 0, 0, 0);
	
	return messages.filter(msg => {
		const msgDate = new Date(msg.receivedDateTime);
		return msgDate >= today;
	}).length;
}

/** Estimate time saved (30 seconds per auto-routed email) */
function estimateTimeSaved(totalMessages: number): number {
	return Math.round(totalMessages * 0.5); // 30 seconds = 0.5 minutes per email
}

export const load: PageLoad = async (): Promise<AutomationsPageData> => {
	try {
		// Fetch messages from both automation buckets in parallel
		const [needsReviewResponse, lowPriorityResponse] = await Promise.all([
			getMessages({
				bucket: 'automations_needs_review' as StorageBucket,
				sortBy: 'receivedDateTime',
				sortOrder: 'desc',
				pageSize: 100
			}),
			getMessages({
				bucket: 'automations_low_priority' as StorageBucket,
				sortBy: 'receivedDateTime',
				sortOrder: 'desc',
				pageSize: 100
			})
		]);

		const needsReviewMessages = needsReviewResponse.items || [];
		const lowPriorityMessages = lowPriorityResponse.items || [];
		const allMessages = [...needsReviewMessages, ...lowPriorityMessages];

		// Calculate stats
		const stats = {
			totalAutomated: allMessages.length,
			routedToday: countTodayMessages(allMessages),
			timeSavedMinutes: estimateTimeSaved(allMessages.length)
		};

		return {
			needsReviewMessages,
			lowPriorityMessages,
			stats
		};
	} catch (error) {
		console.error('Failed to load automations:', error);
		
		// Return empty data on error - page will handle empty state
		return {
			needsReviewMessages: [],
			lowPriorityMessages: [],
			stats: {
				totalAutomated: 0,
				routedToday: 0,
				timeSavedMinutes: 0
			},
			error: 'Failed to load automation data. Please try again.'
		};
	}
};

export { hasAlertKeywords };
