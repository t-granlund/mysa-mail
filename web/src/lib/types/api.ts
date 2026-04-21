// API Type Definitions - Matches Mysa Mail backend contracts

// =============================================================================
// ENUMS & CONSTANTS
// =============================================================================

/** Storage bucket types - where emails are categorized */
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

/** Overlay tags that can be applied to any email */
export type OverlayTag =
	| 'action_required'
	| 'urgent'
	| 'waiting_on'
	| 'delegate'
	| 'read_later'
	| 'fyi'
	| 'smart_reply'
	| 'meeting_request';

/** Email importance levels */
export type Importance = 'low' | 'normal' | 'high';

/** Email flag status */
export interface EmailFlag {
	flagStatus: 'notFlagged' | 'flagged' | 'complete';
	completedDateTime?: string;
	dueDateTime?: string;
}

/** Subscription status */
export type SubscriptionStatus = 'pending' | 'kept' | 'unsubscribed' | 'review';

/** Subscription frequency */
export type SubscriptionFrequency = 'daily' | 'weekly' | 'monthly' | 'sporadic' | 'unknown';

/** Suggested subscription action */
export type SubscriptionAction = 'keep' | 'unsubscribe' | 'review';

/** Triage action types */
export type TriageAction = 'accept' | 'reclassify' | 'defer' | 'skip';

// =============================================================================
// EMAIL MESSAGES
// =============================================================================

/** Email address with display name */
export interface EmailAddress {
	name?: string;
	address: string;
}

/** Recipient wrapper */
export interface Recipient {
	emailAddress: EmailAddress;
}

/** Core email message */
export interface EmailMessage {
	id: string;
	conversationId: string;
	subject: string;
	bodyPreview: string;
	body?: {
		contentType: 'text' | 'html';
		content: string;
	};
	from: Recipient;
	toRecipients: Recipient[];
	ccRecipients: Recipient[];
	bccRecipients?: Recipient[];
	receivedDateTime: string;
	sentDateTime?: string;
	isRead: boolean;
	isDraft?: boolean;
	hasAttachments: boolean;
	importance: Importance;
	flag: EmailFlag;
	webLink?: string;
	parentFolderId?: string;
}

/** Attachment metadata */
export interface Attachment {
	id: string;
	name: string;
	contentType: string;
	size: number;
	isInline: boolean;
}

// =============================================================================
// CLASSIFICATION
// =============================================================================

/** Classification signals used for decision */
export interface ClassificationSignals {
	senderDomain?: string;
	senderEmail?: string;
	subjectKeywords?: string[];
	bodyKeywords?: string[];
	hasAttachments?: boolean;
	isReply?: boolean;
	isForward?: boolean;
	threadLength?: number;
	matchedPatterns?: string[];
}

/** Classification result */
export interface Classification {
	bucket: StorageBucket;
	overlayTags: OverlayTag[];
	confidence: number;
	reasonCode: string;
	reasonText: string;
	signals: ClassificationSignals;
	matchedRules: string[];
}

/** Email with classification data */
export interface ClassifiedMessage extends EmailMessage {
	classification: Classification;
}

// =============================================================================
// TRIAGE
// =============================================================================

/** Alternative bucket suggestion */
export interface AlternativeBucket {
	bucket: StorageBucket;
	confidence: number;
	reason: string;
}

/** Triage queue item */
export interface TriageItem {
	message: ClassifiedMessage;
	suggestedAction: TriageAction;
	alternativeBuckets: AlternativeBucket[];
	queuedAt: string;
	priority: number;
}

/** User's triage decision */
export interface TriageDecision {
	messageId: string;
	action: TriageAction;
	newBucket?: StorageBucket;
	newTags?: OverlayTag[];
	notes?: string;
}

/** Bulk triage submission */
export interface BulkTriageRequest {
	decisions: TriageDecision[];
}

/** Triage result */
export interface TriageResult {
	messageId: string;
	success: boolean;
	error?: string;
}

// =============================================================================
// DAILY BRIEF
// =============================================================================

/** Bucket summary for brief */
export interface BucketSummary {
	bucket: StorageBucket;
	totalCount: number;
	unreadCount: number;
	oldestUnread?: string;
	topSenders: { email: string; count: number }[];
}

/** Daily brief data */
export interface DailyBrief {
	date: string;
	urgent: ClassifiedMessage[];
	actionRequired: ClassifiedMessage[];
	waitingOn: ClassifiedMessage[];
	bucketSummary: BucketSummary[];
	totalUnread: number;
	totalProcessedToday: number;
	insights?: string[];
}

// =============================================================================
// RULES
// =============================================================================

/** Rule matching criteria */
export interface RuleMatchingCriteria {
	senderContains?: string[];
	senderDomain?: string[];
	subjectContains?: string[];
	bodyContains?: string[];
	hasAttachment?: boolean;
	importance?: Importance;
	isFrom?: string[];
	isTo?: string[];
}

/** Rule destination */
export interface RuleDestination {
	bucket: StorageBucket;
	tags?: OverlayTag[];
	markAsRead?: boolean;
}

/** Rule exceptions */
export interface RuleExceptions {
	excludeSenders?: string[];
	excludeDomains?: string[];
	excludeSubjects?: string[];
}

/** Email routing rule */
export interface Rule {
	id: string;
	name: string;
	description?: string;
	matchingCriteria: RuleMatchingCriteria;
	destination: RuleDestination;
	exceptions?: RuleExceptions;
	isActive: boolean;
	priority: number;
	matchCount: number;
	lastMatchedAt?: string;
	createdAt: string;
	updatedAt: string;
}

/** Rule creation/update payload */
export interface RuleInput {
	name: string;
	description?: string;
	matchingCriteria: RuleMatchingCriteria;
	destination: RuleDestination;
	exceptions?: RuleExceptions;
	isActive?: boolean;
	priority?: number;
}

/** Rule test result */
export interface RuleTestResult {
	matches: boolean;
	matchedCriteria: string[];
	appliedExceptions: string[];
	resultingBucket: StorageBucket | null;
	resultingTags: OverlayTag[];
}

// =============================================================================
// SUBSCRIPTIONS
// =============================================================================

/** Subscription/newsletter card */
export interface SubscriptionCard {
	id: string;
	sender: string;
	senderEmail: string;
	domain: string;
	frequency: SubscriptionFrequency;
	lastReceived: string;
	messageCount: number;
	suggestedAction: SubscriptionAction;
	status: SubscriptionStatus;
	unsubscribeLink?: string;
	exampleSubjects: string[];
}

/** Subscription update payload */
export interface SubscriptionUpdate {
	status: SubscriptionStatus;
	notes?: string;
}

// =============================================================================
// EMAIL GROUPS (Conversations/Threads)
// =============================================================================

/** Email group/thread */
export interface EmailGroup {
	id: string;
	name: string;
	members: EmailAddress[];
	messageCount: number;
	latestMessage: string;
	oldestMessage: string;
	participantCount: number;
	subject: string;
}

// =============================================================================
// SEARCH
// =============================================================================

/** Search query */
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

/** Search result */
export interface SearchResult {
	messages: ClassifiedMessage[];
	totalCount: number;
	query: string;
	executionTimeMs: number;
}

/** Advanced search facets */
export interface SearchFacets {
	buckets: { bucket: StorageBucket; count: number }[];
	tags: { tag: OverlayTag; count: number }[];
	senders: { email: string; count: number }[];
	dateRanges: { label: string; count: number }[];
}

// =============================================================================
// PAGINATION
// =============================================================================

/** Paginated response wrapper */
export interface PaginatedResponse<T> {
	items: T[];
	total: number;
	page: number;
	pageSize: number;
	hasMore: boolean;
}

/** Pagination params */
export interface PaginationParams {
	page?: number;
	pageSize?: number;
	sortBy?: string;
	sortOrder?: 'asc' | 'desc';
}

// =============================================================================
// API RESPONSES
// =============================================================================

/** Generic success response */
export interface SuccessResponse {
	success: boolean;
	message?: string;
}

/** Health check response */
export interface HealthResponse {
	status: 'healthy' | 'degraded' | 'unhealthy';
	version: string;
	uptime: number;
	services: Record<string, boolean>;
}
