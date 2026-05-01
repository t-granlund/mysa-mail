// Subscriptions API Endpoints with Demo Mode Support
import { api, apiWithDemoFallback, mutationWithDemoFallback } from '../client';
import { demoSubscriptions, demoSubscriptionStats } from '../demoData';
import type {
	SubscriptionCard,
	SubscriptionUpdate,
	SubscriptionStatus,
	SubscriptionAction,
	SuccessResponse
} from '$lib/types/api';

/** Get all subscriptions/newsletters */
export async function getSubscriptions(params?: {
	status?: SubscriptionStatus;
	suggestedAction?: SubscriptionAction;
	sortBy?: 'frequency' | 'lastReceived' | 'messageCount' | 'sender';
	sortOrder?: 'asc' | 'desc';
}): Promise<SubscriptionCard[]> {
	return apiWithDemoFallback(
		() =>
			api.get('/subscriptions', {
				params: {
					status: params?.status,
					suggested_action: params?.suggestedAction,
					sort_by: params?.sortBy ?? 'lastReceived',
					sort_order: params?.sortOrder ?? 'desc'
				}
			}),
		() => {
			let subs = [...demoSubscriptions];
			if (params?.status) {
				subs = subs.filter((s) => s.status === params.status);
			}
			if (params?.suggestedAction) {
				subs = subs.filter((s) => s.suggestedAction === params.suggestedAction);
			}
			return subs;
		}
	);
}

/** Get a single subscription by ID */
export async function getSubscription(subscriptionId: string): Promise<SubscriptionCard> {
	return apiWithDemoFallback(
		() => api.get(`/subscriptions/${subscriptionId}`),
		() => demoSubscriptions.find((s) => s.id === subscriptionId) ?? demoSubscriptions[0]
	);
}

/** Update subscription status */
export async function updateSubscription(
	subscriptionId: string,
	update: SubscriptionUpdate
): Promise<SubscriptionCard> {
	const existing = demoSubscriptions.find((s) => s.id === subscriptionId) ?? demoSubscriptions[0];
	return mutationWithDemoFallback(() => api.patch(`/subscriptions/${subscriptionId}`, update), {
		...existing,
		status: update.status
	});
}

/** Mark subscription as kept */
export async function keepSubscription(subscriptionId: string): Promise<SubscriptionCard> {
	const existing = demoSubscriptions.find((s) => s.id === subscriptionId) ?? demoSubscriptions[0];
	return mutationWithDemoFallback(
		() => api.patch(`/subscriptions/${subscriptionId}`, { status: 'kept' }),
		{ ...existing, status: 'kept' }
	);
}

/** Mark subscription for review */
export async function reviewSubscription(subscriptionId: string): Promise<SubscriptionCard> {
	const existing = demoSubscriptions.find((s) => s.id === subscriptionId) ?? demoSubscriptions[0];
	return mutationWithDemoFallback(
		() => api.patch(`/subscriptions/${subscriptionId}`, { status: 'review' }),
		{ ...existing, status: 'review' }
	);
}

/** Unsubscribe from a subscription */
export async function unsubscribe(subscriptionId: string): Promise<SuccessResponse> {
	return mutationWithDemoFallback(() => api.post(`/subscriptions/${subscriptionId}/unsubscribe`), {
		success: true,
		message: 'Unsubscribed successfully'
	});
}

/** Bulk update subscriptions */
export async function bulkUpdateSubscriptions(
	subscriptionIds: string[],
	status: SubscriptionStatus
): Promise<SuccessResponse> {
	return mutationWithDemoFallback(
		() => api.post('/subscriptions/bulk-update', { subscriptionIds, status }),
		{ success: true, message: `${subscriptionIds.length} subscriptions updated` }
	);
}

/** Get subscription statistics */
export async function getSubscriptionStats(): Promise<{
	total: number;
	kept: number;
	unsubscribed: number;
	pending: number;
	review: number;
	frequencyBreakdown: Record<string, number>;
}> {
	return apiWithDemoFallback(() => api.get('/subscriptions/stats'), demoSubscriptionStats);
}

/** Refresh subscription detection */
export async function refreshSubscriptions(): Promise<{ newDetected: number }> {
	return mutationWithDemoFallback(() => api.post('/subscriptions/refresh'), { newDetected: 0 });
}

/** Get messages from a subscription */
export async function getSubscriptionMessages(
	subscriptionId: string,
	limit?: number
): Promise<{ messages: { id: string; subject: string; receivedDateTime: string }[] }> {
	const sub = demoSubscriptions.find((s) => s.id === subscriptionId) ?? demoSubscriptions[0];
	return apiWithDemoFallback(
		() =>
			api.get(`/subscriptions/${subscriptionId}/messages`, {
				params: { limit: limit ?? 10 }
			}),
		() => ({
			messages:
				(sub?.messageCount ?? 0) > 0
					? Array.from({ length: Math.min(sub?.messageCount ?? 0, limit ?? 10) }, (_, i) => ({
							id: `msg-${subscriptionId}-${i}`,
							subject: `${sub?.name ?? 'Subscription'} update`,
							receivedDateTime: new Date(Date.now() - i * 86400000 * 7).toISOString()
						}))
					: []
		})
	);
}
