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
	address: string;
	/** Legacy Graph-shaped access used by older components. */
	emailAddress: {
		address: string;
		name?: string;
	};
}

export interface EmailAttachment {
	id: string;
	filename: string;
	name: string;
	contentType: string;
	size: number;
	url?: string;
}

export type Attachment = EmailAttachment;

// ---------------------------------------------------------------------------
// Message Classification (from the backend orchestrator)
// ---------------------------------------------------------------------------

export interface ClassificationSignals {
	keywords?: string[];
	bodyKeywords?: string[];
	subjectKeywords?: string[];
	senderDomain?: string;
	senderEmail?: string;
	senderReputation?: number;
	urgency?: number;
	isReply?: boolean;
	isForward?: boolean;
	threadLength?: number;
	hasAttachments?: boolean;
	[key: string]: string | string[] | number | boolean | undefined;
}

export interface AlternativeBucket {
	bucket: StorageBucket;
	confidence: number;
	reason?: string;
}

export interface MessageClassification {
	bucket: StorageBucket;
	overlayTags: OverlayTag[];
	confidence: number;
	reasons: string[];
	signals?: ClassificationSignals;
	matchedRules?: string[];
	reasonText?: string;
	reasonCode?: string;
	alternativeBuckets?: AlternativeBucket[];
}

export type Classification = MessageClassification;

export interface ClassifiedMessage {
	id: string;
	thread_id?: string;
	subject: string;
	body?: string | { content: string; contentType: 'text' | 'html' };
	preview?: string;
	from: EmailAddress;
	to: EmailAddress[];
	cc?: EmailAddress[];
	bcc?: EmailAddress[];
	received_at: string;
	receivedDateTime: string;
	sent_at?: string;
	is_read: boolean;
	isRead?: boolean;
	is_starred: boolean;
	is_archived: boolean;
	labels?: string[];
	attachments?: EmailAttachment[];
	hasAttachments?: boolean;
	bodyPreview: string;
	webLink?: string;
	toRecipients?: EmailAddress[];
	ccRecipients?: EmailAddress[];
	urgency?: 'urgent' | 'normal' | 'low';
	action_required?: boolean;
	waiting_on?: boolean;
	category?: string;
	/** Classification result from the backend orchestrator. */
	classification?: MessageClassification;
	confidence_score?: number;
	conversationId?: string;
	importance?: 'low' | 'normal' | 'high';
	flag?: { flagStatus?: string; dueDateTime?: unknown };
}

// -------------------------------------------------------------------------
// Bucket Types
// -------------------------------------------------------------------------

/**
 * Storage bucket identifiers.
 *
 * These values are the canonical enum values produced by the backend's
 * StorageBucket StrEnum (snake_case, lowercase). Do NOT hyphenate — URL
 * paths that use hyphens (e.g. `/buckets/work-primary`) are a separate
 * presentation concern handled at the route layer.
 */
export type StorageBucket =
	| 'work_primary'
	| 'work_brand_a'
	| 'work_brand_b'
	| 'work_brand_c'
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
	frequency: SubscriptionFrequency;
	lastReceived: string;
	unsubscribeLink?: string;
	isKept: boolean;
	isReviewed: boolean;
}

// -------------------------------------------------------------------------
// Group Types
// -------------------------------------------------------------------------

export interface GroupMember {
	email: string;
	address: string;
	name?: string;
	messageCount: number;
}

export interface GroupMessageSummary {
	id?: string;
	subject?: string;
	receivedDateTime?: string;
	received_at?: string;
	from?: EmailAddress;
}

export interface EmailGroup {
	id: string;
	name?: string;
	subject: string;
	participants: string[];
	members: GroupMember[];
	latestMessage?: GroupMessageSummary;
	oldestMessage?: GroupMessageSummary;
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
export interface RuleMatchingCriteria {
	senders?: string[];
	subjects?: string[];
	keywords?: string[];
	domains?: string[];
	senderDomain?: string[];
	isFrom?: string[];
	senderContains?: string[];
	subjectContains?: string[];
	bodyContains?: string[];
	hasAttachment?: boolean;
	[key: string]: string[] | boolean | undefined;
}

export interface RuleDestination {
	bucket: StorageBucket | string;
	label?: string;
	tags?: OverlayTag[];
	markAsRead?: boolean;
	[key: string]: string | boolean | OverlayTag[] | undefined;
}

export interface RuleExceptions {
	senders?: string[];
	keywords?: string[];
	[key: string]: string[] | undefined;
}

export interface Rule extends AutomationRule {
	matchCount: number;
	lastMatchedAt?: string;
	matchingCriteria: RuleMatchingCriteria;
	destination: RuleDestination;
	exceptions?: RuleExceptions;
}

/** Rule creation/update payload — omits server-managed fields. */
export type RuleInput = Partial<
	Omit<Rule, 'id' | 'matchCount' | 'lastMatchedAt' | 'createdAt' | 'updatedAt'>
> & {
	name: string;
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
// Personal Intelligence Briefing Types
// -------------------------------------------------------------------------

export type BriefingSlot = 'morning' | 'afternoon' | 'evening';
export type BriefingPriority = 'high' | 'medium' | 'low' | 'info';

export interface PersonalBriefingItem {
	headline: string;
	summary?: string | null;
	why_it_matters?: string | null;
	recommended_action?: string | null;
	priority: BriefingPriority;
	is_new: boolean;
	metadata: Record<string, unknown>;
}

export interface PersonalBriefingSection {
	id: string;
	title: string;
	icon: string;
	items: PersonalBriefingItem[];
	collapsed_by_default: boolean;
	metadata: Record<string, unknown>;
}

export interface PersonalBriefingWarning {
	source: string;
	message: string;
	error_code?: string | null;
	details: Record<string, unknown>;
}

export interface PersonalBriefing {
	schema_version: string;
	user_id: string;
	briefing_date: string;
	slot: BriefingSlot;
	generated_at: string;
	title: string;
	sections: PersonalBriefingSection[];
	warnings: PersonalBriefingWarning[];
	metadata: Record<string, unknown>;
	idempotency_key: string;
	item_count: number;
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
export type BucketSummary = {
	bucket: StorageBucket;
	name: string;
	count: number;
	totalCount: number;
	unread: number;
	unreadCount: number;
};

// Triage Types
export interface TriageItem {
	id: string;
	message: ClassifiedMessage;
	suggestedAction: string;
	confidence: number;
	alternativeBuckets?: AlternativeBucket[];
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
	| 'read_later'
	| 'smart_reply'
	| 'meeting_request'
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
export type SubscriptionFrequency = 'daily' | 'weekly' | 'monthly' | 'sporadic' | 'unknown';

/** Subscription card as shown in the subscriptions UI / API. */
export interface SubscriptionCard extends Subscription {
	status: SubscriptionStatus;
	suggestedAction: SubscriptionAction;
	messageCount: number;
	senderDomain?: string;
	senderEmail: string;
	sender: string;
	domain: string;
	exampleSubjects: string[];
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
