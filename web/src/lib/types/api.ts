/**
 * API Types for Mysa Mail
 * 
 * Shared type definitions for API responses and data models.
 */

// -------------------------------------------------------------------------
// Core Message Types
// -------------------------------------------------------------------------

export interface EmailAddress {
	/** Email address */
	email: string;
	/** Display name */
	name?: string;
}

export interface EmailAttachment {
	id: string;
	filename: string;
	contentType: string;
	size: number;
	url?: string;
}

// ---------------------------------------------------------------------------
// Message Classification (from the backend orchestrator)
// ---------------------------------------------------------------------------

export interface MessageClassification {
	bucket: StorageBucket;
	overlayTags: OverlayTag[];
	confidence: number;
	reasons: string[];
}

export interface ClassifiedMessage {
	id: string;
	thread_id?: string;
	subject: string;
	body?: string;
	preview?: string;
	from: EmailAddress;
	to: EmailAddress[];
	cc?: EmailAddress[];
	bcc?: EmailAddress[];
	received_at: string;
	sent_at?: string;
	is_read: boolean;
	is_starred: boolean;
	is_archived: boolean;
	labels?: string[];
	attachments?: EmailAttachment[];
	hasAttachments?: boolean;
	urgency?: 'urgent' | 'normal' | 'low';
	action_required?: boolean;
	waiting_on?: boolean;
	category?: string;
	/** Classification result from the backend orchestrator. */
	classification?: MessageClassification;
	confidence_score?: number;
}

// -------------------------------------------------------------------------
// Bucket Types
// -------------------------------------------------------------------------

/**
 * Storage bucket identifiers.
 *
 * These values are the canonical enum values produced by the backend's
 * StorageBucket StrEnum (snake_case, lowercase). Do NOT hyphenate — URL
 * paths that use hyphens (e.g. `/buckets/htt-brands`) are a separate
 * presentation concern handled at the route layer.
 */
export type StorageBucket =
	| 'htt_brands'
	| 'frenchies'
	| 'the_lash_lounge'
	| 'bishops'
	| 'subscriptions_review'
	| 'subscriptions_kept'
	| 'automations_low_priority'
	| 'automations_needs_review'
	| 'receipts_invoices'
	| 'reference'
	| 'archive';

// -------------------------------------------------------------------------
// Subscription Types
// -------------------------------------------------------------------------

export interface Subscription {
	id: string;
	name: string;
	email: string;
	frequency?: 'daily' | 'weekly' | 'monthly' | 'quarterly' | 'unknown';
	lastReceived?: string;
	unsubscribeLink?: string;
	isKept: boolean;
	isReviewed: boolean;
}

// -------------------------------------------------------------------------
// Group Types
// -------------------------------------------------------------------------

export interface EmailGroup {
	id: string;
	subject: string;
	participants: string[];
	participantCount: number;
	messageCount: number;
	lastMessageAt: string;
	firstMessageAt: string;
	unreadCount: number;
	isStarred: boolean;
	hasAttachments: boolean;
}

// -------------------------------------------------------------------------
// Rule Types
// -------------------------------------------------------------------------

export interface AutomationRule {
	id: string;
	name: string;
	description?: string;
	condition: {
		type: 'from' | 'subject' | 'body' | 'has_attachment' | 'all';
		value?: string;
		pattern?: string;
	};
	action: {
		type: 'move' | 'archive' | 'star' | 'mark_read' | 'label';
		value?: string;
	};
	isActive: boolean;
	priority: number;
	createdAt: string;
	updatedAt?: string;
}

/** Rule as returned by the API — adds runtime metadata to AutomationRule. */
export interface Rule extends AutomationRule {
	matchCount: number;
	lastMatchedAt?: string;
}

/** Rule creation/update payload — omits server-managed fields. */
export type RuleInput = Omit<
	Rule,
	'id' | 'matchCount' | 'lastMatchedAt' | 'createdAt' | 'updatedAt'
> & {
	isActive?: boolean;
	priority?: number;
};

export interface RuleTestResult {
	ruleId: string;
	matched: boolean;
	matchCount: number;
	sampleMatches: ClassifiedMessage[];
}

// -------------------------------------------------------------------------
// Search Types
// -------------------------------------------------------------------------

export interface SearchFilters {
	from?: string;
	to?: string;
	subject?: string;
	dateFrom?: string;
	dateTo?: string;
	hasAttachments?: boolean;
	isUnread?: boolean;
	isStarred?: boolean;
}

/** A single hit from the search index (message / group / contact). */
export interface SearchResultItem {
	id: string;
	type: 'message' | 'group' | 'contact';
	score: number;
	data: ClassifiedMessage | EmailGroup | Contact;
}

/** Search-endpoint response envelope. */
export interface SearchResult {
	messages: ClassifiedMessage[];
	totalCount: number;
	query: string;
	executionTimeMs: number;
}

/** Structured search request. */
export interface SearchQuery {
	q: string;
	bucket?: StorageBucket;
	tags?: OverlayTag[];
	from?: string;
	to?: string;
	startDate?: string;
	endDate?: string;
	hasAttachments?: boolean;
	isRead?: boolean;
	limit?: number;
	offset?: number;
}

/** Facet counts for refining a search. */
export interface SearchFacets {
	buckets: Array<{ bucket: StorageBucket; count: number }>;
	tags: Array<{ tag: OverlayTag; count: number }>;
	senders: Array<{ email: string; count: number }>;
	dateRanges: Array<{ label: string; count: number }>;
}

export interface Contact {
	id: string;
	email: string;
	name?: string;
	avatarUrl?: string;
	messageCount: number;
}

// -------------------------------------------------------------------------
// API Response Types
// -------------------------------------------------------------------------

export interface ApiResponse<T> {
	success: boolean;
	data?: T;
	error?: string;
	message?: string;
}

export interface PaginatedResponse<T> {
	items: T[];
	total: number;
	page: number;
	perPage: number;
	hasMore: boolean;
}

// -------------------------------------------------------------------------
// User Types
// -------------------------------------------------------------------------

export interface UserProfile {
	id: string;
	email: string;
	name?: string;
	avatarUrl?: string;
	preferences?: UserPreferences;
	createdAt: string;
}

export interface UserPreferences {
	theme: 'light' | 'dark' | 'system';
	language: string;
	timezone: string;
	notificationSettings?: NotificationSettings;
}

export interface NotificationSettings {
	emailNotifications: boolean;
	pushNotifications: boolean;
	dailyDigest: boolean;
	urgentAlerts: boolean;
}

// -------------------------------------------------------------------------
// Daily Brief Types
// -------------------------------------------------------------------------

export interface DailyBriefData {
	date: string;
	totalProcessedToday: number;
	unreadCount: number;
	urgentCount: number;
	actionRequiredCount: number;
	waitingOnCount: number;
	bucketSummary: Record<string, { count: number; unread: number }>;
	triageQueueLength: number;
	lastUpdated: string;
}

// Aliases for backward compatibility
export type DailyBrief = DailyBriefData;
export type BucketSummary = { bucket: string; name: string; count: number; unread: number };

// Triage Types
export interface TriageItem {
	id: string;
	message: ClassifiedMessage;
	suggestedAction: string;
	confidence: number;
}

export interface TriageDecision {
	itemId: string;
	messageId?: string;
	action: 'accept' | 'reject' | 'skip';
	bucket?: string;
}

export interface TriageResult {
	success: boolean;
	processed?: number;
	messageId?: string;
	errors?: string[];
}

export interface BulkTriageRequest {
	decisions: TriageDecision[];
}

// Overlay Tags
export type OverlayTag = 
	| 'action-required'
	| 'action_required'
	| 'urgent'
	| 'waiting-on'
	| 'waiting_on'
	| 'delegate'
	| 'read-later'
	| 'fyi';

// Success Response
export interface SuccessResponse {
	success: boolean;
	message?: string;
}

// -------------------------------------------------------------------------
// Subscription API Types (richer shape used by endpoints/subscriptions.ts)
// -------------------------------------------------------------------------

export type SubscriptionStatus = 'pending' | 'review' | 'kept' | 'unsubscribed';
export type SubscriptionAction = 'keep' | 'review' | 'unsubscribe';

/** Subscription card as shown in the subscriptions UI / API. */
export interface SubscriptionCard extends Subscription {
	status: SubscriptionStatus;
	suggestedAction?: SubscriptionAction;
	messageCount?: number;
	senderDomain?: string;
}

export interface SubscriptionUpdate {
	status: SubscriptionStatus;
}

// -------------------------------------------------------------------------
// Generic request-helper types
// (ApiError class lives in $lib/api/client — it is coupled to HTTP logic.)
// -------------------------------------------------------------------------

export interface RequestOptions {
	params?: Record<string, unknown>;
	headers?: Record<string, string>;
	signal?: AbortSignal;
	retries?: number;
}
