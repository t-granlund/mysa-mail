// Triage API Endpoints with Demo Mode Support
import { api, apiWithDemoFallback, mutationWithDemoFallback } from '../client';
import { demoTriageQueue, demoTriageStats, demoTriageQueueCount } from '../demoData';
import type {
	TriageItem,
	TriageDecision,
	TriageResult,
	BulkTriageRequest,
	StorageBucket,
	OverlayTag
} from '$lib/types/api';

/** Get the triage queue */
export async function getTriageQueue(params?: {
	limit?: number;
	priorityThreshold?: number;
}): Promise<TriageItem[]> {
	return apiWithDemoFallback(
		() =>
			api.get('/triage/queue', {
				params: {
					limit: params?.limit ?? 20,
					priority_threshold: params?.priorityThreshold
				}
			}),
		() => demoTriageQueue.slice(0, params?.limit ?? 20) as unknown as TriageItem[]
	);
}

/** Get triage queue count */
export async function getTriageQueueCount(): Promise<{ count: number; urgent: number }> {
	return apiWithDemoFallback(() => api.get('/triage/queue/count'), {
		count: demoTriageQueueCount.count,
		urgent: 0
	});
}

/** Submit a single triage decision */
export async function submitDecision(decision: TriageDecision): Promise<TriageResult> {
	return mutationWithDemoFallback(() => api.post('/triage/decide', decision), {
		success: true,
		messageId: decision.messageId ?? decision.itemId
	});
}

/** Submit multiple triage decisions */
export async function submitBulkDecisions(request: BulkTriageRequest): Promise<TriageResult[]> {
	return mutationWithDemoFallback(
		() => api.post('/triage/decide/bulk', request),
		() => request.decisions.map((d) => ({ success: true, messageId: d.messageId ?? d.itemId }))
	);
}

/** Accept the suggested classification */
export async function acceptSuggestion(messageId: string): Promise<TriageResult> {
	return mutationWithDemoFallback(
		() => api.post('/triage/decide', { messageId, action: 'accept' }),
		{ success: true, messageId }
	);
}

/** Reclassify to a different bucket */
export async function reclassify(
	messageId: string,
	newBucket: StorageBucket,
	newTags?: OverlayTag[]
): Promise<TriageResult> {
	return mutationWithDemoFallback(
		() =>
			api.post('/triage/decide', {
				messageId,
				action: 'reclassify',
				newBucket,
				newTags
			}),
		{ success: true, messageId }
	);
}

/** Defer the message for later review */
export async function deferMessage(messageId: string, notes?: string): Promise<TriageResult> {
	return mutationWithDemoFallback(
		() => api.post('/triage/decide', { messageId, action: 'defer', notes }),
		{ success: true, messageId }
	);
}

/** Skip the message (remove from queue without action) */
export async function skipMessage(messageId: string): Promise<TriageResult> {
	return mutationWithDemoFallback(() => api.post('/triage/decide', { messageId, action: 'skip' }), {
		success: true,
		messageId
	});
}

/** Undo the last triage decision */
export async function undoLastDecision(): Promise<TriageResult> {
	return mutationWithDemoFallback(() => api.post('/triage/undo'), { success: true });
}

/** Get triage statistics */
export async function getTriageStats(): Promise<{
	totalProcessed: number;
	accepted: number;
	reclassified: number;
	deferred: number;
	accuracyRate: number;
}> {
	return apiWithDemoFallback(
		() => api.get('/triage/stats'),
		() => ({
			totalProcessed: demoTriageStats.total,
			accepted: Math.round(demoTriageStats.total * 0.7),
			reclassified: Math.round(demoTriageStats.total * 0.2),
			deferred: Math.round(demoTriageStats.total * 0.1),
			accuracyRate: 0.85
		})
	);
}
