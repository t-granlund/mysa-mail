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
	
	// Alias for Microsoft Graph compatibility
	emailAddress?: string;
	address?: string;
}

export interface EmailAttachment {
	id: string;
	filename: string;
	contentType: string;
	size: number;
	url?: string;
}

export interface ClassifiedMessage {
	id: string;
	thread_id?: string;
	threadId?: string;
	subject: string;
	body?: string;
	bodyPreview?: string;
	preview?: string;
	from: EmailAddress;
	to: EmailAddress[];
	cc?: EmailAddress[];
	bcc?: EmailAddress[];
	received_at: string;
	receivedDateTime?: string;
	sent_at?: string;
	sentDateTime?: string;
	is_read: boolean;
	isRead?: boolean;
	is_starred: boolean;
	isStarred?: boolean;
	is_archived: boolean;
	isArchived?: boolean;
	labels?: string[];
	attachments?: EmailAttachment[];
	hasAttachments?: boolean;
	urgency?: 'urgent' | 'normal' | 'low';
	action_required?: boolean;
	actionRequired?: boolean;
	waiting_on?: boolean;
	waitingOn?: boolean;
	category?: string;
	classification?: any;
	confidence_score?: number;
	confidenceScore?: number;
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

export interface SearchResult {
	id: string;
	type: 'message' | 'group' | 'contact';
	score: number;
	data: ClassifiedMessage | EmailGroup | Contact;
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
	action: 'accept' | 'reject' | 'skip';
	bucket?: string;
}

export interface TriageResult {
	success: boolean;
	processed: number;
	errors?: string[];
}

export interface BulkTriageRequest {
	decisions: TriageDecision[];
}

// Overlay Tags
export type OverlayTag = 
	| 'action-required'
	| 'urgent'
	| 'waiting-on'
	| 'delegate'
	| 'read-later'
	| 'fyi';

// Success Response
export interface SuccessResponse {
	success: boolean;
	message?: string;
}
