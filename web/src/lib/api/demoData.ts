/**
 * Demo Data for Mysa Mail
 *
 * Mock data used when the app is in demo mode.
 */

import type { CalendarEvent } from '$lib/types/calendar';
type DemoMessageInput = {
	id: string;
	subject: string;
	sender: string;
	preview: string;
	received_at: string;
};

function emailAddress(email: string) {
	const name = email.split('@')[0] ?? email;
	return {
		email,
		address: email,
		name,
		emailAddress: { address: email, name }
	};
}

function makeDemoMessage(input: DemoMessageInput): ClassifiedMessage {
	return {
		id: input.id,
		subject: input.subject,
		preview: input.preview,
		bodyPreview: input.preview,
		from: emailAddress(input.sender),
		to: [emailAddress('tyler@example.com')],
		received_at: input.received_at,
		receivedDateTime: input.received_at,
		is_read: false,
		isRead: false,
		is_starred: false,
		is_archived: false,
		hasAttachments: false
	};
}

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
export const demoUrgentMessages: ClassifiedMessage[] = [
	makeDemoMessage({
		id: 'demo-urgent-1',
		subject: 'Urgent: Server Downtime',
		sender: 'ops@company.com',
		preview: 'Our main server is experiencing issues...',
		received_at: new Date().toISOString()
	}),
	makeDemoMessage({
		id: 'demo-urgent-2',
		subject: 'Security Alert: New Login',
		sender: 'security@company.com',
		preview: 'We detected a new login from an unknown device...',
		received_at: new Date(Date.now() - 3600000).toISOString()
	})
];

// Demo action required messages
export const demoActionMessages: ClassifiedMessage[] = [
	makeDemoMessage({
		id: 'demo-action-1',
		subject: 'Action Required: Review Q4 Budget',
		sender: 'finance@company.com',
		preview: 'Please review and approve the Q4 budget proposal...',
		received_at: new Date(Date.now() - 7200000).toISOString()
	}),
	makeDemoMessage({
		id: 'demo-action-2',
		subject: 'Signature Needed: Contract',
		sender: 'legal@company.com',
		preview: 'The updated vendor contract requires your signature...',
		received_at: new Date(Date.now() - 86400000).toISOString()
	})
];

// Demo waiting on messages
export const demoWaitingMessages: ClassifiedMessage[] = [
	makeDemoMessage({
		id: 'demo-waiting-1',
		subject: 'Re: Project Proposal',
		sender: 'client@example.com',
		preview: "Thanks for sending this over. I'll review and get back...",
		received_at: new Date(Date.now() - 172800000).toISOString()
	}),
	makeDemoMessage({
		id: 'demo-waiting-2',
		subject: 'Following up on Invoice',
		sender: 'vendor@supplier.com',
		preview: 'Just checking on the status of invoice #12345...',
		received_at: new Date(Date.now() - 259200000).toISOString()
	})
];

// Demo bucket summaries
export const demoBucketSummaries: BucketSummary[] = [
	{
		bucket: 'work_primary',
		name: 'Work Primary',
		count: 12,
		totalCount: 12,
		unread: 3,
		unreadCount: 3
	},
	{ bucket: 'work_brand_a', name: 'Work Brand A', count: 8, totalCount: 8, unread: 2, unreadCount: 2 },
	{
		bucket: 'work_brand_b',
		name: 'Work Brand B',
		count: 15,
		totalCount: 15,
		unread: 5,
		unreadCount: 5
	},
	{ bucket: 'work_brand_c', name: 'Work Brand C', count: 6, totalCount: 6, unread: 1, unreadCount: 1 },
	{
		bucket: 'subscriptions_review',
		name: 'Subscriptions (Review)',
		count: 24,
		totalCount: 24,
		unread: 8,
		unreadCount: 8
	},
	{
		bucket: 'receipts_invoices',
		name: 'Receipts & Invoices',
		count: 18,
		totalCount: 18,
		unread: 0,
		unreadCount: 0
	}
];

// Demo total unread count
export const demoTotalUnread = 45;

// Demo triage queue count
export const demoTriageQueueCount = { count: 12 };

// ============================================================================
// Backward Compatibility Exports (resolving pack merge errors)
// ============================================================================

import type {
	ClassifiedMessage,
	BucketSummary,
	DailyBriefData,
	StorageBucket
} from '$lib/types/api';

/** @deprecated Use the DailyBriefData shape. */
export const demoDailyBrief: DailyBriefData = {
	date: new Date().toISOString().slice(0, 10),
	totalProcessedToday: 47,
	urgentCount: 2,
	actionRequiredCount: 3,
	waitingOnCount: 1,
	unreadCount: 45,
	bucketSummary: {},
	triageQueueLength: 12,
	lastUpdated: new Date().toISOString()
};

/** @deprecated */
export const demoUnreadCounts: Record<StorageBucket, number> = {
	work_primary: 15,
	work_brand_a: 5,
	work_brand_b: 3,
	work_brand_c: 2,
	subscriptions_review: 8,
	subscriptions_kept: 0,
	automations_low_priority: 4,
	automations_needs_review: 3,
	receipts_invoices: 5,
	reference: 0,
	archive: 0
};

/** @deprecated */
export const demoInsights = ['Email volume down 12% this week', '3 urgent emails need attention'];

/** @deprecated */
export const demoWeeklySummary = {
	totalProcessed: 312,
	byBucket: demoUnreadCounts as Record<StorageBucket, number>,
	topSenders: [
		{ email: 'jane@company.com', count: 14 },
		{ email: 'finance@company.com', count: 8 }
	],
	busiestDay: 'Tuesday',
	averageDailyCount: 44.5
};

export const demoEmails: ClassifiedMessage[] = [
	...demoUrgentMessages,
	...demoActionMessages,
	...demoWaitingMessages
];

/**
 * Return a paginated slice of demo messages for a given bucket.
 *
 * Shape matches PaginatedResponse<ClassifiedMessage> so callers can use
 * the same destructuring whether the data came from the API or from here.
 */
export function getDemoMessages(
	bucket?: string,
	page = 1,
	pageSize = 50
): import('$lib/types/api').PaginatedResponse<ClassifiedMessage> {
	let pool: ClassifiedMessage[];
	if (bucket === 'urgent') pool = demoUrgentMessages;
	else if (bucket === 'action') pool = demoActionMessages;
	else if (bucket === 'waiting') pool = demoWaitingMessages;
	else pool = demoEmails;

	const start = (page - 1) * pageSize;
	const items = pool.slice(start, start + pageSize);
	return {
		items,
		total: pool.length,
		page,
		perPage: pageSize,
		hasMore: start + pageSize < pool.length
	};
}

/** @deprecated */
export function getDemoMessage(id: string): ClassifiedMessage | null {
	return demoEmails.find((e) => e.id === id) || null;
}

export const getDemoMessageForDetail = getDemoMessage;
export function getDemoAttachments(_messageId = ''): import('$lib/types/api').Attachment[] {
	return [];
}
export function getDemoThreadMessages(messageId: string): ClassifiedMessage[] {
	const message = getDemoMessage(messageId);
	return message ? [message] : [];
}

/** @deprecated */
export function getAllDemoBucketSummaries(): BucketSummary[] {
	return demoBucketSummaries as BucketSummary[];
}

/** @deprecated */
export function getDemoBucketSummary(bucketId: string): BucketSummary | null {
	return (demoBucketSummaries as BucketSummary[]).find((b) => b.bucket === bucketId) || null;
}

// Triage demo data
/** @deprecated */
export const demoTriageQueue: import('$lib/types/api').TriageItem[] = demoEmails
	.slice(0, 2)
	.map((message, index) => ({
		id: `triage-${message.id ?? index}`,
		message,
		suggestedAction: 'accept',
		confidence: index === 0 ? 0.94 : 0.72
	}));

/** @deprecated */
export const demoTriageStats = {
	total: 12,
	high: 3,
	medium: 5,
	low: 4
};

// ---------------------------------------------------------------------------
// Automation fixtures
// ---------------------------------------------------------------------------

export const demoReceiptMessages = demoActionMessages;
export const demoReceiptStats = {
	total: demoReceiptMessages.length,
	thisMonth: demoReceiptMessages.length,
	totalAmount: 128.5
};

export const demoAutomationsNeedsReview = demoUrgentMessages;
export const demoAutomationsLowPriority = demoWaitingMessages;
export const demoAutomationStats = {
	totalAutomated: demoAutomationsNeedsReview.length + demoAutomationsLowPriority.length,
	routedToday: demoAutomationsNeedsReview.length,
	timeSavedMinutes: 18
};

// ---------------------------------------------------------------------------
// Demo stubs for endpoints that haven't got real fixtures yet.
// These are intentionally minimal — they exist so the type system is happy
// and demo mode doesn't crash. Flesh out with richer data as needed.
// ---------------------------------------------------------------------------

/** Stub: no sample rules yet. Endpoints render an empty state. */
export const demoRules: import('$lib/types/api').Rule[] = [];

/** Stub: no sample subscriptions yet. */
export const demoSubscriptions: import('$lib/types/api').SubscriptionCard[] = [];

/** Stub: zero-valued subscription stats. */
export const demoSubscriptionStats = {
	total: 0,
	kept: 0,
	unsubscribed: 0,
	pending: 0,
	review: 0,
	frequencyBreakdown: {} as Record<string, number>
};

/** Stub: no sample groups yet. */
export const demoGroups: import('$lib/types/api').EmailGroup[] = [];
