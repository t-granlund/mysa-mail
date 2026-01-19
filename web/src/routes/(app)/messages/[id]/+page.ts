// Message Detail Page Load Function
import type { PageLoad } from './$types';
import type { ClassifiedMessage } from '$lib/types/api';
import * as messagesApi from '$lib/api/endpoints/messages';

export interface MessagePageData {
	messageId: string;
	title: string;
	initialMessage?: ClassifiedMessage | null;
	errorMessage?: string;
}

export const load: PageLoad = async ({ params, parent }): Promise<MessagePageData> => {
	await parent();

	const messageId = params.id;

	try {
		// Attempt to fetch message data during SSR/load
		// This will be caught and handled gracefully if API isn't available
		const message = await messagesApi.getMessage(messageId);
		
		return {
			messageId,
			title: message?.subject || 'Message',
			initialMessage: message
		};
	} catch (error) {
		// If fetch fails, let the page component handle it with its own fetch/mock
		return {
			messageId,
			title: 'Message',
			initialMessage: null,
			errorMessage: error instanceof Error ? error.message : 'Failed to load message'
		};
	}
};
