// Endpoint Exports

// Accounts
export {
	listAccounts,
	getMicrosoftOAuthUrl,
	getGoogleOAuthUrl,
	addMicrosoftAccount,
	addGoogleAccount,
	addAppleAccount,
	removeAccount,
	setDefaultAccount,
	verifyAccount,
	getUnifiedInbox,
	unifiedSearch,
	type AccountsListResponse,
	type OAuthUrlResponse,
	type AccountResponse,
	type AddMicrosoftAccountRequest,
	type AddGoogleAccountRequest,
	type AddAppleAccountRequest,
	type UnifiedInboxResponse
} from './accounts';

// AI
export {
	generateReplies,
	summarizeMessage,
	summarizeThread,
	getActionItems,
	analyzeMessage,
	type ReplySuggestion,
	type GenerateRepliesRequest,
	type GenerateRepliesResponse,
	type EmailSummary,
	type ThreadSummary,
	type ActionItem,
	type EmailAnalysis
} from './ai';

// Brief
export * from './brief';
export * from './personalBriefing';

// Calendar
export {
	getCalendars,
	getEvents,
	getEvent,
	createEvent,
	updateEvent,
	deleteEvent,
	acceptEvent,
	declineEvent,
	tentativeEvent,
	type GetEventsParams,
	type CreateEventRequest,
	type UpdateEventRequest
} from './calendar';

// Drafts (excludes Attachment to avoid conflicts)
export {
	createDraft,
	updateDraft,
	deleteDraft,
	sendDraft,
	listDrafts,
	getDraft,
	addAttachment,
	removeAttachment,
	createReply,
	createForward
} from './drafts';

// Groups
export * from './groups';

// Messages
export {
	getMessages,
	getMessage,
	deleteMessage,
	markAsRead,
	markAsUnread,
	moveMessage,
	archiveMessage,
	toggleFlag
} from './messages';

// Rules
export * from './rules';

// Search
export * from './search';

// Subscriptions
export * from './subscriptions';

// Triage
export * from './triage';
