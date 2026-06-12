/**
 * Drafts API Endpoints
 *
 * Handles draft creation, updating, and sending with safety controls.
 * Supports new composition, reply, reply-all, and forward.
 */

import { api, mutationWithDemoFallback, apiWithDemoFallback } from '../client';
import type { SuccessResponse } from '$lib/types/api';

// =============================================================================
// Types
// =============================================================================

export type DraftType = 'new' | 'reply' | 'reply_all' | 'forward';
export type SendStatus = 'pending_approval' | 'approved' | 'sent' | 'failed' | 'cancelled';

export interface Recipient {
	email: string;
	name?: string;
}

export interface CreateDraftRequest {
	draftType?: DraftType;
	replyToMessageId?: string;
	subject: string;
	body: string;
	bodyType?: 'text' | 'html';
	toRecipients: Recipient[];
	ccRecipients?: Recipient[];
	bccRecipients?: Recipient[];
	importance?: 'low' | 'normal' | 'high';
}

export interface UpdateDraftRequest {
	subject?: string;
	body?: string;
	bodyType?: 'text' | 'html';
	toRecipients?: Recipient[];
	ccRecipients?: Recipient[];
	bccRecipients?: Recipient[];
	importance?: 'low' | 'normal' | 'high';
}

export interface Draft {
	id: string;
	webLink?: string;
	draftType: DraftType;
	replyToMessageId?: string;
	subject: string;
	bodyPreview: string;
	bodyType: 'text' | 'html';
	toRecipients: { email: string; name: string }[];
	ccRecipients: { email: string; name: string }[];
	bccRecipients: { email: string; name: string }[];
	importance: string;
	hasAttachments: boolean;
	createdAt?: string;
	modifiedAt?: string;
}

export interface DraftListResponse {
	drafts: Draft[];
	total: number;
}

export interface SendRequest {
	draftId: string;
	confirm: boolean;
	saveToSent?: boolean;
}

export interface SendResponse {
	status: SendStatus;
	messageId?: string;
	draftId: string;
	sentAt?: string;
	error?: string;
	requiresApproval: boolean;
	approvalToken?: string;
}

export interface Attachment {
	id: string;
	name: string;
	contentType: string;
	size: number;
	isInline: boolean;
}

export interface AttachmentUploadRequest {
	filename: string;
	contentType: string;
	contentBytes: string; // Base64 encoded
	isInline?: boolean;
}

// =============================================================================
// Demo Data
// =============================================================================

let demoDrafts: Draft[] = [];
let demoIdCounter = 1;

function createDemoDraft(request: CreateDraftRequest): Draft {
	const id = `demo-draft-${demoIdCounter++}`;
	const draft: Draft = {
		id,
		draftType: request.draftType || 'new',
		replyToMessageId: request.replyToMessageId,
		subject: request.subject,
		bodyPreview: request.body.slice(0, 200),
		bodyType: request.bodyType || 'html',
		toRecipients: request.toRecipients.map((r) => ({ email: r.email, name: r.name || r.email })),
		ccRecipients: (request.ccRecipients || []).map((r) => ({
			email: r.email,
			name: r.name || r.email
		})),
		bccRecipients: (request.bccRecipients || []).map((r) => ({
			email: r.email,
			name: r.name || r.email
		})),
		importance: request.importance || 'normal',
		hasAttachments: false,
		createdAt: new Date().toISOString(),
		modifiedAt: new Date().toISOString()
	};
	demoDrafts.push(draft);
	return draft;
}

// =============================================================================
// API Functions
// =============================================================================

/** List all drafts */
export async function listDrafts(params?: {
	limit?: number;
	skip?: number;
}): Promise<DraftListResponse> {
	return apiWithDemoFallback(
		() =>
			api.get('/drafts', {
				params: {
					limit: params?.limit ?? 25,
					skip: params?.skip ?? 0
				}
			}),
		() => ({ drafts: demoDrafts, total: demoDrafts.length })
	);
}

/** Get a specific draft */
export async function getDraft(draftId: string): Promise<Draft> {
	return apiWithDemoFallback(
		() => api.get(`/drafts/${draftId}`),
		() => {
			const draft = demoDrafts.find((d) => d.id === draftId);
			if (!draft) throw new Error('Draft not found');
			return draft;
		}
	);
}

/** Create a new draft */
export async function createDraft(request: CreateDraftRequest): Promise<Draft> {
	// Convert camelCase to snake_case for API
	const payload = {
		draft_type: request.draftType || 'new',
		reply_to_message_id: request.replyToMessageId,
		subject: request.subject,
		body: request.body,
		body_type: request.bodyType || 'html',
		to_recipients: request.toRecipients,
		cc_recipients: request.ccRecipients || [],
		bcc_recipients: request.bccRecipients || [],
		importance: request.importance || 'normal'
	};

	return apiWithDemoFallback(
		() => api.post('/drafts', payload),
		() => createDemoDraft(request)
	);
}

/** Update an existing draft */
export async function updateDraft(draftId: string, request: UpdateDraftRequest): Promise<Draft> {
	const payload: Record<string, unknown> = {};

	if (request.subject !== undefined) payload.subject = request.subject;
	if (request.body !== undefined) payload.body = request.body;
	if (request.bodyType !== undefined) payload.body_type = request.bodyType;
	if (request.toRecipients !== undefined) payload.to_recipients = request.toRecipients;
	if (request.ccRecipients !== undefined) payload.cc_recipients = request.ccRecipients;
	if (request.bccRecipients !== undefined) payload.bcc_recipients = request.bccRecipients;
	if (request.importance !== undefined) payload.importance = request.importance;

	return apiWithDemoFallback(
		() => api.patch(`/drafts/${draftId}`, payload),
		() => {
			const index = demoDrafts.findIndex((d) => d.id === draftId);
			if (index === -1) throw new Error('Draft not found');

			const draft = demoDrafts[index];
			if (request.subject !== undefined) draft.subject = request.subject;
			if (request.body !== undefined) draft.bodyPreview = request.body.slice(0, 200);
			if (request.toRecipients !== undefined) {
				draft.toRecipients = request.toRecipients.map((r) => ({
					email: r.email,
					name: r.name || r.email
				}));
			}
			draft.modifiedAt = new Date().toISOString();

			return draft;
		}
	);
}

/** Delete a draft */
export async function deleteDraft(draftId: string): Promise<SuccessResponse> {
	return mutationWithDemoFallback(() => api.delete(`/drafts/${draftId}`), {
		success: true,
		message: 'Draft deleted'
	});
}

/**
 * Send a draft
 *
 * ⚠️ SAFETY: Requires confirm=true to actually send.
 */
export async function sendDraft(request: SendRequest): Promise<SendResponse> {
	const payload = {
		draft_id: request.draftId,
		confirm: request.confirm,
		save_to_sent: request.saveToSent ?? true
	};

	return apiWithDemoFallback(
		() => api.post('/drafts/send', payload),
		() => {
			if (!request.confirm) {
				return {
					status: 'pending_approval' as SendStatus,
					draftId: request.draftId,
					requiresApproval: true,
					error: 'Demo mode: Set confirm=true to simulate sending'
				};
			}

			// Remove from demo drafts
			demoDrafts = demoDrafts.filter((d) => d.id !== request.draftId);

			return {
				status: 'sent' as SendStatus,
				draftId: request.draftId,
				sentAt: new Date().toISOString(),
				requiresApproval: false
			};
		}
	);
}

// =============================================================================
// Attachment Functions
// =============================================================================

/** Add attachment to draft */
export async function addAttachment(
	draftId: string,
	request: AttachmentUploadRequest
): Promise<Attachment> {
	const payload = {
		filename: request.filename,
		content_type: request.contentType,
		content_bytes: request.contentBytes,
		is_inline: request.isInline ?? false
	};

	return apiWithDemoFallback(
		() => api.post(`/drafts/${draftId}/attachments`, payload),
		() => ({
			id: `demo-att-${Date.now()}`,
			name: request.filename,
			contentType: request.contentType,
			size: Math.ceil(request.contentBytes.length * 0.75), // Base64 decode size estimate
			isInline: request.isInline ?? false
		})
	);
}

/** List attachments on a draft */
export async function listAttachments(draftId: string): Promise<Attachment[]> {
	return apiWithDemoFallback(
		() => api.get(`/drafts/${draftId}/attachments`),
		() => []
	);
}

/** Remove attachment from draft */
export async function removeAttachment(
	draftId: string,
	attachmentId: string
): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.delete(`/drafts/${draftId}/attachments/${attachmentId}`),
		{ success: true, message: 'Attachment removed' }
	);
}

// =============================================================================
// Helper Functions
// =============================================================================

/** Create a reply draft from an existing message */
export async function createReply(messageId: string, replyAll: boolean = false): Promise<Draft> {
	return createDraft({
		draftType: replyAll ? 'reply_all' : 'reply',
		replyToMessageId: messageId,
		subject: '', // Will be set by Graph API based on original
		body: '',
		toRecipients: [] // Will be set by Graph API based on original
	});
}

/** Create a forward draft from an existing message */
export async function createForward(messageId: string): Promise<Draft> {
	return createDraft({
		draftType: 'forward',
		replyToMessageId: messageId,
		subject: '', // Will be set by Graph API
		body: '',
		toRecipients: []
	});
}
