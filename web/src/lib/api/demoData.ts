/**
 * Demo Data for Mysa Mail
 * 
 * Mock data used when the app is in demo mode.
 */

import type { CalendarEvent } from '$lib/types/calendar';

// Sample calendar events for demo mode
export const demoCalendarEvents: CalendarEvent[] = [
	{
		id: 'demo-cal-1',
		title: 'Morning Team Standup',
		description: 'Daily sync with the engineering team',
		start_time: new Date(new Date().setHours(9, 0, 0, 0)).toISOString(),
		end_time: new Date(new Date().setHours(9, 30, 0, 0)).toISOString(),
		location: 'Zoom',
		is_all_day: false
	},
	{
		id: 'demo-cal-2',
		title: 'Lunch with Sarah',
		description: 'Catch up over lunch',
		start_time: new Date(new Date().setHours(12, 0, 0, 0)).toISOString(),
		end_time: new Date(new Date().setHours(13, 30, 0, 0)).toISOString(),
		location: 'Blue Bottle Coffee',
		is_all_day: false
	},
	{
		id: 'demo-cal-3',
		title: 'Product Review',
		description: 'Review Q4 roadmap and priorities',
		start_time: new Date(new Date().setHours(14, 0, 0, 0)).toISOString(),
		end_time: new Date(new Date().setHours(15, 0, 0, 0)).toISOString(),
		location: 'Conference Room A',
		is_all_day: false
	},
	{
		id: 'demo-cal-4',
		title: 'Code Review',
		start_time: new Date(new Date().setHours(16, 0, 0, 0)).toISOString(),
		end_time: new Date(new Date().setHours(16, 30, 0, 0)).toISOString(),
		is_all_day: false
	}
];

// Demo urgent messages
export const demoUrgentMessages = [
	{
		id: 'demo-urgent-1',
		subject: 'Urgent: Server Downtime',
		sender: 'ops@company.com',
		preview: 'Our main server is experiencing issues...',
		received_at: new Date().toISOString()
	},
	{
		id: 'demo-urgent-2',
		subject: 'Security Alert: New Login',
		sender: 'security@company.com',
		preview: 'We detected a new login from an unknown device...',
		received_at: new Date(Date.now() - 3600000).toISOString()
	}
];

// Demo action required messages
export const demoActionMessages = [
	{
		id: 'demo-action-1',
		subject: 'Action Required: Review Q4 Budget',
		sender: 'finance@company.com',
		preview: 'Please review and approve the Q4 budget proposal...',
		received_at: new Date(Date.now() - 7200000).toISOString()
	},
	{
		id: 'demo-action-2',
		subject: 'Signature Needed: Contract',
		sender: 'legal@company.com',
		preview: 'The updated vendor contract requires your signature...',
		received_at: new Date(Date.now() - 86400000).toISOString()
	}
];

// Demo waiting on messages
export const demoWaitingMessages = [
	{
		id: 'demo-waiting-1',
		subject: 'Re: Project Proposal',
		sender: 'client@example.com',
		preview: 'Thanks for sending this over. I\'ll review and get back...',
		received_at: new Date(Date.now() - 172800000).toISOString()
	},
	{
		id: 'demo-waiting-2',
		subject: 'Following up on Invoice',
		sender: 'vendor@supplier.com',
		preview: 'Just checking on the status of invoice #12345...',
		received_at: new Date(Date.now() - 259200000).toISOString()
	}
];

// Demo bucket summaries
export const demoBucketSummaries = [
	{ bucket: 'htt-brands', name: 'HTT Brands', count: 12, unread: 3 },
	{ bucket: 'frenchies', name: 'Frenchies', count: 8, unread: 2 },
	{ bucket: 'the-lash-lounge', name: 'The Lash Lounge', count: 15, unread: 5 },
	{ bucket: 'bishops', name: 'Bishops', count: 6, unread: 1 },
	{ bucket: 'subscriptions-review', name: 'Subscriptions (Review)', count: 24, unread: 8 },
	{ bucket: 'receipts-invoices', name: 'Receipts & Invoices', count: 18, unread: 0 }
];

// Demo total unread count
export const demoTotalUnread = 45;

// Demo triage queue count
export const demoTriageQueueCount = { count: 12 };

// ============================================================================
// Backward Compatibility Exports (resolving pack merge errors)
// ============================================================================

import type { ClassifiedMessage, BucketSummary } from '$lib/types/api';

/** @deprecated */
export const demoDailyBrief = {
	totalProcessedToday: 47,
	urgentCount: 2,
	actionRequiredCount: 3,
	waitingOnCount: 1,
	unreadCount: 45,
	lastUpdated: new Date().toISOString()
};

/** @deprecated */
export const demoUnreadCounts = {
	total: 45,
	urgent: 2,
	action: 3,
	waiting: 1
};

/** @deprecated */
export const demoInsights = [
	{ type: 'trend', message: 'Email volume down 12% this week' },
	{ type: 'alert', message: '3 urgent emails need attention' }
];

/** @deprecated */
export const demoWeeklySummary = {
	received: 234,
	sent: 45,
	archived: 189,
	starred: 12
};

/** @deprecated */
export const demoEmails: ClassifiedMessage[] = [
	...(demoUrgentMessages as ClassifiedMessage[]),
	...(demoActionMessages as ClassifiedMessage[]),
	...(demoWaitingMessages as ClassifiedMessage[])
];

/** @deprecated */
export function getDemoMessages(bucket?: string): ClassifiedMessage[] {
	if (bucket === 'urgent') return demoUrgentMessages as ClassifiedMessage[];
	if (bucket === 'action') return demoActionMessages as ClassifiedMessage[];
	if (bucket === 'waiting') return demoWaitingMessages as ClassifiedMessage[];
	return demoEmails;
}

/** @deprecated */
export function getDemoMessage(id: string): ClassifiedMessage | null {
	return demoEmails.find(e => e.id === id) || null;
}

/** @deprecated */
export function getAllDemoBucketSummaries(): BucketSummary[] {
	return demoBucketSummaries as BucketSummary[];
}

/** @deprecated */
export function getDemoBucketSummary(bucketId: string): BucketSummary | null {
	return (demoBucketSummaries as BucketSummary[]).find(b => b.bucket === bucketId) || null;
}

// Triage demo data
/** @deprecated */
export const demoTriageQueue = [
	{ id: '1', subject: 'Review Q4 Budget', sender: 'finance@company.com', urgency: 'high' },
	{ id: '2', subject: 'Meeting Reschedule', sender: 'assistant@company.com', urgency: 'medium' }
];

/** @deprecated */
export const demoTriageStats = {
	total: 12,
	high: 3,
	medium: 5,
	low: 4
};
