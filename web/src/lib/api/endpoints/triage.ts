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
		() => api.get('/triage/queue', {
			params: {
				limit: params?.limit ?? 20,
				priority_threshold: params?.priorityThreshold
			}
		}),
		() => demoTriageQueue.slice(0, params?.limit ?? 20)
	);
}

/** Get triage queue count */
export async function getTriageQueueCount(): Promise<{ count: number; urgent: number }> {
	return apiWithDemoFallback(
		() => api.get('/triage/queue/count'),
		demoTriageQueueCount
	);
}

/** Submit a single triage decision */
export async function submitDecision(decision: TriageDecision): Promise<TriageResult> {
	return mutationWithDemoFallback(
		() => api.post('/triage/decide', decision),
		{ messageId: decision.messageId, success: true }
	);
}

/** Submit multiple triage decisions */
export async function submitBulkDecisions(request: BulkTriageRequest): Promise<TriageResult[]> {
	return mutationWithDemoFallback(
		() => api.post('/triage/decide/bulk', request),
		request.decisions.map(d => ({ messageId: d.messageId, success: true }))
	);
}

/** Accept the suggested classification */
export async function acceptSuggestion(messageId: string): Promise<TriageResult> {
	return mutationWithDemoFallback(
		() => api.post('/triage/decide', { messageId, action: 'accept' }),
		{ messageId, success: true }
	);
}

/** Reclassify to a different bucket */
export async function reclassify(
	messageId: string,
	newBucket: StorageBucket,
	newTags?: OverlayTag[]
): Promise<TriageResult> {
	return mutationWithDemoFallback(
		() => api.post('/triage/decide', {
			messageId,
			action: 'reclassify',
			newBucket,
			newTags
		}),
		{ messageId, success: true }
	);
}

/** Defer the message for later review */
export async function deferMessage(messageId: string, notes?: string): Promise<TriageResult> {
	return mutationWithDemoFallback(
		() => api.post('/triage/decide', { messageId, action: 'defer', notes }),
		{ messageId, success: true }
	);
}

/** Skip the message (remove from queue without action) */
export async function skipMessage(messageId: string): Promise<TriageResult> {
	return mutationWithDemoFallback(
		() => api.post('/triage/decide', { messageId, action: 'skip' }),
		{ messageId, success: true }
	);
}

/** Undo the last triage decision */
export async function undoLastDecision(): Promise<TriageResult> {
	return mutationWithDemoFallback(
		() => api.post('/triage/undo'),
		{ messageId: '', success: true }
	);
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
		demoTriageStats
	);
}
