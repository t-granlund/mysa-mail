// Triage Undo Actions - Undo handlers for triage operations
import { undoManager, type UndoableActionInput, type UndoActionType } from '../undoManager';
import * as triageApi from '$lib/api/endpoints/triage';
import type { TriageItem, StorageBucket, OverlayTag } from '$lib/types/api';

// ============================================================================
// Types
// ============================================================================

/** Data stored for triage accept undo */
export interface TriageAcceptUndoData {
	messageId: string;
	subject: string;
	originalBucket: StorageBucket;
	item: TriageItem;
	queueIndex: number;
}

/** Data stored for triage reclassify undo */
export interface TriageReclassifyUndoData {
	messageId: string;
	subject: string;
	originalBucket: StorageBucket;
	newBucket: StorageBucket;
	originalTags?: OverlayTag[];
	newTags?: OverlayTag[];
	item: TriageItem;
	queueIndex: number;
}

/** Data stored for triage defer undo */
export interface TriageDeferUndoData {
	messageId: string;
	subject: string;
	notes?: string;
	item: TriageItem;
	queueIndex: number;
}

/** Callbacks for local state updates (to sync with triage store) */
export interface TriageUndoCallbacks {
	/** Called to restore item to queue after undo */
	onRestoreToQueue?: (item: TriageItem, index: number) => void;
	/** Called to remove item from queue after redo */
	onRemoveFromQueue?: (messageId: string) => void;
}

// ============================================================================
// Global callback registry
// ============================================================================

let triageCallbacks: TriageUndoCallbacks = {};

/** Register callbacks for triage undo operations */
export function registerTriageUndoCallbacks(callbacks: TriageUndoCallbacks): void {
	triageCallbacks = { ...triageCallbacks, ...callbacks };
}

/** Unregister all callbacks */
export function unregisterTriageUndoCallbacks(): void {
	triageCallbacks = {};
}

// ============================================================================
// Undo Action Creators
// ============================================================================

/**
 * Create an undoable action for accepting a triage classification
 */
export function createTriageAcceptUndo(data: TriageAcceptUndoData): string {
	const action: UndoableActionInput = {
		type: 'triage_accept',
		description: `Accepted "${truncateSubject(data.subject)}" → ${formatBucket(data.originalBucket)}`,
		data,
		entityIds: [data.messageId],

		// Undo: Move message back to triage queue
		undo: async () => {
			// Call API to undo the accept (move back to triage)
			await triageApi.undoLastDecision();

			// Notify local store to restore the item
			if (triageCallbacks.onRestoreToQueue) {
				triageCallbacks.onRestoreToQueue(data.item, data.queueIndex);
			}
		},

		// Redo: Accept the classification again
		execute: async () => {
			await triageApi.acceptSuggestion(data.messageId);

			// Notify local store to remove the item
			if (triageCallbacks.onRemoveFromQueue) {
				triageCallbacks.onRemoveFromQueue(data.messageId);
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for reclassifying a triage item
 */
export function createTriageReclassifyUndo(data: TriageReclassifyUndoData): string {
	const action: UndoableActionInput = {
		type: 'triage_reclassify',
		description: `Reclassified "${truncateSubject(data.subject)}" to ${formatBucket(data.newBucket)}`,
		data,
		entityIds: [data.messageId],

		// Undo: Restore original bucket
		undo: async () => {
			// Call API to reclassify back to original bucket
			await triageApi.reclassify(data.messageId, data.originalBucket, data.originalTags);

			// Notify local store to restore the item
			if (triageCallbacks.onRestoreToQueue) {
				triageCallbacks.onRestoreToQueue(data.item, data.queueIndex);
			}
		},

		// Redo: Reclassify again to the new bucket
		execute: async () => {
			await triageApi.reclassify(data.messageId, data.newBucket, data.newTags);

			// Notify local store to remove the item
			if (triageCallbacks.onRemoveFromQueue) {
				triageCallbacks.onRemoveFromQueue(data.messageId);
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for deferring a triage item
 */
export function createTriageDeferUndo(data: TriageDeferUndoData): string {
	const action: UndoableActionInput = {
		type: 'triage_defer',
		description: `Deferred "${truncateSubject(data.subject)}"`,
		data,
		entityIds: [data.messageId],

		// Undo: Restore to triage queue
		undo: async () => {
			// Call API to undo defer (this might need a specific endpoint)
			await triageApi.undoLastDecision();

			// Notify local store to restore the item
			if (triageCallbacks.onRestoreToQueue) {
				triageCallbacks.onRestoreToQueue(data.item, data.queueIndex);
			}
		},

		// Redo: Defer again
		execute: async () => {
			await triageApi.deferMessage(data.messageId, data.notes);

			// Notify local store to remove the item
			if (triageCallbacks.onRemoveFromQueue) {
				triageCallbacks.onRemoveFromQueue(data.messageId);
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for bulk triage accept
 */
export function createBulkTriageAcceptUndo(items: TriageItem[]): string {
	const messageIds = items.map((i) => i.message.id);
	const data = {
		items,
		messageIds,
		count: items.length
	};

	const action: UndoableActionInput = {
		type: 'bulk_action',
		description: `Accepted ${items.length} classification${items.length !== 1 ? 's' : ''}`,
		data,
		entityIds: messageIds,

		// Undo: This would need a bulk undo endpoint
		undo: async () => {
			// For now, we'll just call individual undos (not ideal, but works)
			for (const item of items) {
				await triageApi.undoLastDecision();
				if (triageCallbacks.onRestoreToQueue) {
					triageCallbacks.onRestoreToQueue(item, 0);
				}
			}
		},

		// Redo: Accept all again
		execute: async () => {
			for (const item of items) {
				await triageApi.acceptSuggestion(item.message.id);
				if (triageCallbacks.onRemoveFromQueue) {
					triageCallbacks.onRemoveFromQueue(item.message.id);
				}
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for bulk triage archive
 */
export function createBulkTriageArchiveUndo(items: TriageItem[]): string {
	const messageIds = items.map((i) => i.message.id);
	const originalBuckets = items.map((i) => ({
		messageId: i.message.id,
		bucket: i.message.classification?.bucket
	}));

	const data = {
		items,
		messageIds,
		originalBuckets,
		count: items.length
	};

	const action: UndoableActionInput = {
		type: 'bulk_action',
		description: `Archived ${items.length} message${items.length !== 1 ? 's' : ''}`,
		data,
		entityIds: messageIds,

		// Undo: Restore to original buckets
		undo: async () => {
			for (const item of items) {
				await triageApi.reclassify(
					item.message.id,
					item.message.classification?.bucket ?? 'archive'
				);
				if (triageCallbacks.onRestoreToQueue) {
					triageCallbacks.onRestoreToQueue(item, 0);
				}
			}
		},

		// Redo: Archive all again
		execute: async () => {
			for (const item of items) {
				await triageApi.reclassify(item.message.id, 'archive');
				if (triageCallbacks.onRemoveFromQueue) {
					triageCallbacks.onRemoveFromQueue(item.message.id);
				}
			}
		}
	};

	return undoManager.push(action);
}

// ============================================================================
// Helpers
// ============================================================================

/** Truncate subject for display */
function truncateSubject(subject: string, maxLength: number = 40): string {
	if (subject.length <= maxLength) return subject;
	return subject.substring(0, maxLength - 3) + '...';
}

/** Format bucket name for display */
function formatBucket(bucket: StorageBucket): string {
	return bucket
		.replace(/_/g, ' ')
		.replace(/\b\w/g, (c) => c.toUpperCase());
}
