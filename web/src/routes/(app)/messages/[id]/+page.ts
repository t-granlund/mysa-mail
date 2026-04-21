// Message Detail Page Load Function
import type { PageLoad } from './$types';
import type { ClassifiedMessage } from '$lib/types/api';
import type { AIFeatureStatus } from '$lib/types/privacy';
import * as messagesApi from '$lib/api/endpoints/messages';

export interface MessagePageData {
	messageId: string;
	title: string;
	initialMessage?: ClassifiedMessage | null;
	errorMessage?: string;
	/** AI feature availability status (includes GPC check) */
	aiStatus?: AIFeatureStatus;
	/** Whether to show smart reply based on message labels */
	shouldShowSmartReply: boolean;
}

function shouldShowSmartReplyForMessage(message: ClassifiedMessage | null): boolean {
	if (!message?.classification?.overlayTags) return false;
	const tags = message.classification.overlayTags;
	// Show smart reply for action-required messages or explicitly tagged
	return tags.includes('smart_reply') || 
	       tags.includes('action_required') ||
	       tags.includes('meeting_request');
}

export const load: PageLoad = async ({ params, parent, fetch }): Promise<MessagePageData> => {
	await parent();

	const messageId = params.id;

	try {
		// Attempt to fetch message data during SSR/load
		// This will be caught and handled gracefully if API isn't available
		const message = await messagesApi.getMessage(messageId);
		
		// Check AI availability via server-side header detection
		// The server can detect GPC from headers and return status
		let aiStatus: AIFeatureStatus = { available: true, blockedByGPC: false };
		try {
			// Fetch AI status from server (includes GPC header check)
			const response = await fetch('/api/v1/ai/status');
			if (response.ok) {
				const data = await response.json();
				aiStatus = data.status ?? aiStatus;
			}
		} catch {
			// Fallback: assume AI is available, client-side will re-check
			aiStatus = { available: true, blockedByGPC: false };
		}
		
		return {
			messageId,
			title: message?.subject || 'Message',
			initialMessage: message,
			shouldShowSmartReply: shouldShowSmartReplyForMessage(message),
			aiStatus
		};
	} catch (error) {
		// If fetch fails, let the page component handle it with its own fetch/mock
		return {
			messageId,
			title: 'Message',
			initialMessage: null,
			errorMessage: error instanceof Error ? error.message : 'Failed to load message',
			shouldShowSmartReply: false,
			aiStatus: { available: true, blockedByGPC: false }
		};
	}
};
