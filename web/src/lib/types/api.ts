/**
 * API Types for Mysa Mail
 * 
 * Shared type definitions for API responses and data models.
 */

// -------------------------------------------------------------------------
// Core Message Types
// -------------------------------------------------------------------------

export interface EmailAddress {
	email: string;
	name?: string;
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
	urgency?: 'urgent' | 'normal' | 'low';
	action_required?: boolean;
	waiting_on?: boolean;
	category?: string;
	confidence_score?: number;
}

// -------------------------------------------------------------------------
// Bucket Types
// -------------------------------------------------------------------------

export type StorageBucket = 
	| 'htt-brands'
	| 'frenchies'
	| 'the-lash-lounge'
	| 'bishops'
	| 'subscriptions-review'
	| 'subscriptions-kept'
	| 'automations-low-priority'
	| 'automations-needs-review'
	| 'receipts-invoices'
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
