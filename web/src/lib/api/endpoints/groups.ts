// Email Groups/Threads API Endpoints with Demo Mode Support
import { api, apiWithDemoFallback } from '../client';
import { demoGroups, demoEmails } from '../demoData';
import type { EmailGroup, ClassifiedMessage, PaginatedResponse } from '$lib/types/api';

/** Get all email groups/threads */
export async function getGroups(params?: {
	page?: number;
	pageSize?: number;
	sortBy?: 'latestMessage' | 'messageCount' | 'participantCount';
	sortOrder?: 'asc' | 'desc';
}): Promise<PaginatedResponse<EmailGroup>> {
	return apiWithDemoFallback(
		() =>
			api.get('/groups', {
				params: {
					page: params?.page ?? 1,
					page_size: params?.pageSize ?? 20,
					sort_by: params?.sortBy ?? 'latestMessage',
					sort_order: params?.sortOrder ?? 'desc'
				}
			}),
		() => ({
			items: demoGroups,
			total: demoGroups.length,
			page: params?.page ?? 1,
			perPage: params?.pageSize ?? 20,
			hasMore: false
		})
	);
}

/** Get a single group by ID */
export async function getGroup(groupId: string): Promise<EmailGroup> {
	return apiWithDemoFallback(
		() => api.get(`/groups/${groupId}`),
		() => demoGroups.find((g) => g.id === groupId) ?? demoGroups[0]
	);
}

/** Get messages in a group */
export async function getGroupMessages(
	groupId: string,
	params?: {
		page?: number;
		pageSize?: number;
	}
): Promise<PaginatedResponse<ClassifiedMessage>> {
	return apiWithDemoFallback(
		() =>
			api.get(`/groups/${groupId}/messages`, {
				params: {
					page: params?.page ?? 1,
					page_size: params?.pageSize ?? 50
				}
			}),
		() => ({
			items: demoEmails.slice(0, 3), // Return a few sample messages
			total: 3,
			page: 1,
			perPage: 50,
			hasMore: false
		})
	);
}

/** Get group participants */
export async function getGroupParticipants(
	groupId: string
): Promise<{ email: string; name?: string; messageCount: number }[]> {
	return apiWithDemoFallback(
		() => api.get(`/groups/${groupId}/participants`),
		() => {
			const group = demoGroups.find((g) => g.id === groupId) ?? demoGroups[0];
			return group.participants.map((p) => ({
				email: p,
				messageCount: Math.floor(Math.random() * 5) + 1
			}));
		}
	);
}

/** Get groups by participant email */
export async function getGroupsByParticipant(email: string, limit?: number): Promise<EmailGroup[]> {
	return apiWithDemoFallback(
		() =>
			api.get('/groups/by-participant', {
				params: { email, limit: limit ?? 10 }
			}),
		() =>
			demoGroups
				.filter((g) => g.participants.some((p) => p.toLowerCase().includes(email.toLowerCase())))
				.slice(0, limit ?? 10)
	);
}

/** Get recent groups with activity */
export async function getRecentGroups(limit?: number): Promise<EmailGroup[]> {
	return apiWithDemoFallback(
		() =>
			api.get('/groups/recent', {
				params: { limit: limit ?? 10 }
			}),
		() => demoGroups.slice(0, limit ?? 10)
	);
}

/** Get group statistics */
export async function getGroupStats(): Promise<{
	totalGroups: number;
	averageMessageCount: number;
	averageParticipantCount: number;
	largestGroup: EmailGroup;
}> {
	return apiWithDemoFallback(
		() => api.get('/groups/stats'),
		() => ({
			totalGroups: demoGroups.length,
			averageMessageCount: Math.round(
				demoGroups.reduce((acc, g) => acc + g.messageCount, 0) / demoGroups.length
			),
			averageParticipantCount: Math.round(
				demoGroups.reduce((acc, g) => acc + g.participantCount, 0) / demoGroups.length
			),
			largestGroup: demoGroups.reduce(
				(max, g) => (g.messageCount > max.messageCount ? g : max),
				demoGroups[0]
			)
		})
	);
}
