// Messages API Endpoints with Demo Mode Support
import { api, apiWithDemoFallback, mutationWithDemoFallback } from '../client';
import { getDemoMessages, getDemoMessage, demoEmails } from '../demoData';
import type {
	ClassifiedMessage,
	StorageBucket,
	OverlayTag,
	PaginatedResponse,
	SuccessResponse
} from '$lib/types/api';

/** Get messages list with optional filters */
export async function getMessages(params?: {
	bucket?: StorageBucket;
	tags?: OverlayTag[];
	isRead?: boolean;
	page?: number;
	pageSize?: number;
	sortBy?: string;
	sortOrder?: 'asc' | 'desc';
}): Promise<PaginatedResponse<ClassifiedMessage>> {
	return apiWithDemoFallback(
		() => api.get('/messages', {
			params: {
				bucket: params?.bucket,
				tags: params?.tags?.join(','),
				is_read: params?.isRead,
				page: params?.page ?? 1,
				page_size: params?.pageSize ?? 50,
				sort_by: params?.sortBy ?? 'receivedDateTime',
				sort_order: params?.sortOrder ?? 'desc'
			}
		}),
		() => getDemoMessages(params?.bucket, params?.page ?? 1, params?.pageSize ?? 50)
	);
}

/** Get single message by ID */
export async function getMessage(messageId: string): Promise<ClassifiedMessage> {
	return apiWithDemoFallback(
		() => api.get(`/messages/${messageId}`),
		() => getDemoMessage(messageId) ?? demoEmails[0]
	);
}

/** Get message body (full content) */
export async function getMessageBody(messageId: string): Promise<{ body: string; contentType: 'text' | 'html' }> {
	return apiWithDemoFallback(
		() => api.get(`/messages/${messageId}/body`),
		() => {
			const msg = getDemoMessage(messageId);
			return {
				body: `<div style="font-family: system-ui; line-height: 1.6;">
					<p>Hi Tyler,</p>
					<p>${msg?.bodyPreview ?? 'This is a demo message body. The actual content would appear here when connected to the backend API.'}</p>
					<p>Best regards,<br>${msg?.from.emailAddress.name ?? 'Sender'}</p>
				</div>`,
				contentType: 'html'
			};
		}
	);
}

/** Mark message as read */
export async function markAsRead(messageId: string): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.patch(`/messages/${messageId}`, { isRead: true }),
		{ success: true, message: 'Message marked as read' }
	);
}

/** Mark message as unread */
export async function markAsUnread(messageId: string): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.patch(`/messages/${messageId}`, { isRead: false }),
		{ success: true, message: 'Message marked as unread' }
	);
}

/** Mark multiple messages as read */
export async function markMultipleAsRead(messageIds: string[]): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.post('/messages/mark-read', { messageIds }),
		{ success: true, message: `${messageIds.length} messages marked as read` }
	);
}

/** Move message to a different bucket */
export async function moveMessage(
	messageId: string,
	bucket: StorageBucket,
	tags?: OverlayTag[]
): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.post(`/messages/${messageId}/move`, { bucket, tags }),
		{ success: true, message: `Message moved to ${bucket}` }
	);
}

/** Move multiple messages to a bucket */
export async function moveMultipleMessages(
	messageIds: string[],
	bucket: StorageBucket
): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.post('/messages/move', { messageIds, bucket }),
		{ success: true, message: `${messageIds.length} messages moved` }
	);
}

/** Archive a message */
export async function archiveMessage(messageId: string): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.post(`/messages/${messageId}/archive`),
		{ success: true, message: 'Message archived' }
	);
}

/** Archive multiple messages */
export async function archiveMultipleMessages(messageIds: string[]): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.post('/messages/archive', { messageIds }),
		{ success: true, message: `${messageIds.length} messages archived` }
	);
}

/** Delete a message (move to Deleted Items - soft delete) */
export async function deleteMessage(messageId: string): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.delete(`/messages/${messageId}`),
		{ success: true, message: 'Message deleted' }
	);
}

/** Delete multiple messages */
export async function deleteMultipleMessages(messageIds: string[]): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.post('/messages/batch', { 
			message_ids: messageIds, 
			action: 'delete' 
		}),
		{ success: true, message: `${messageIds.length} messages deleted` }
	);
}

/** Update message tags */
export async function updateTags(
	messageId: string,
	tags: OverlayTag[]
): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.patch(`/messages/${messageId}/tags`, { tags }),
		{ success: true, message: 'Tags updated' }
	);
}

/** Add a tag to message */
export async function addTag(messageId: string, tag: OverlayTag): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.post(`/messages/${messageId}/tags`, { tag }),
		{ success: true, message: `Tag '${tag}' added` }
	);
}

/** Remove a tag from message */
export async function removeTag(messageId: string, tag: OverlayTag): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.delete(`/messages/${messageId}/tags/${tag}`),
		{ success: true, message: `Tag '${tag}' removed` }
	);
}

/** Flag/unflag a message */
export async function toggleFlag(messageId: string, flagged: boolean): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.patch(`/messages/${messageId}`, { flag: { flagStatus: flagged ? 'flagged' : 'notFlagged' } }),
		{ success: true, message: flagged ? 'Message flagged' : 'Flag removed' }
	);
}

/** Get messages by conversation ID */
export async function getConversation(conversationId: string): Promise<ClassifiedMessage[]> {
	return apiWithDemoFallback(
		() => api.get(`/messages/conversation/${conversationId}`),
		() => demoEmails.filter(e => e.conversationId === conversationId).length > 0
			? demoEmails.filter(e => e.conversationId === conversationId)
			: [demoEmails[0]] // Return at least one message
	);
}

/** Attachment type */
export interface Attachment {
	id: string;
	name: string;
	contentType: string;
	size: number;
	isInline: boolean;
}

/** Get attachments for a message */
export async function getAttachments(messageId: string): Promise<Attachment[]> {
	return apiWithDemoFallback(
		() => api.get(`/messages/${messageId}/attachments`),
		() => [] // Demo mode returns no attachments
	);
}

/** Get thread messages for a message (all messages in the conversation) */
export async function getThreadMessages(messageId: string): Promise<ClassifiedMessage[]> {
	return apiWithDemoFallback(
		() => api.get(`/messages/${messageId}/thread`),
		() => {
			// Demo mode: return the message itself as a single-message thread
			const msg = getDemoMessage(messageId);
			return msg ? [msg] : [demoEmails[0]];
		}
	);
}
