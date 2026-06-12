import type { PageLoad } from './$types';
import { getGroup, getGroupMessages, getGroupParticipants } from '$lib/api/endpoints/groups';
import type { EmailGroup, ClassifiedMessage } from '$lib/types/api';
import type { GroupParticipant } from '$lib/stores/groups';

export interface GroupDetailPageData {
	group: EmailGroup | null;
	messages: ClassifiedMessage[];
	participants: GroupParticipant[];
	error: string | null;
}

export const load: PageLoad = async ({ params }): Promise<GroupDetailPageData> => {
	const { id } = params;

	try {
		// Fetch group, messages, and participants in parallel
		const [group, messagesResponse, participants] = await Promise.all([
			getGroup(id),
			getGroupMessages(id, { page: 1, pageSize: 100 }),
			getGroupParticipants(id).catch(() => []) // Participants are optional
		]);

		return {
			group,
			messages: messagesResponse.items,
			participants,
			error: null
		};
	} catch (error) {
		console.error('Failed to load group:', error);
		return {
			group: null,
			messages: [],
			participants: [],
			error: error instanceof Error ? error.message : 'Failed to load group'
		};
	}
};
