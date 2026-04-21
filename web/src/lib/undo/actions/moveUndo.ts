// Move Undo Actions - Undo handlers for message move operations
import { undoManager, type UndoableActionInput } from '../undoManager';
import * as messagesApi from '$lib/api/endpoints/messages';
import type { StorageBucket, ClassifiedMessage } from '$lib/types/api';

// ============================================================================
// Types
// ============================================================================

/** Data stored for message move undo */
export interface MessageMoveUndoData {
	messageId: string;
	subject: string;
	originalBucket: StorageBucket;
	newBucket: StorageBucket;
}

/** Data stored for message archive undo */
export interface MessageArchiveUndoData {
	messageId: string;
	subject: string;
	originalBucket: StorageBucket;
}

/** Data stored for message delete undo */
export interface MessageDeleteUndoData {
	messageId: string;
	subject: string;
	originalBucket: StorageBucket;
	/** Stored message data for restore */
	messageSnapshot?: ClassifiedMessage;
}

/** Data stored for bulk move undo */
export interface BulkMoveUndoData {
	messages: Array<{
		messageId: string;
		subject: string;
		originalBucket: StorageBucket;
	}>;
	newBucket: StorageBucket;
	count: number;
}

/** Callbacks for local state updates */
export interface MoveUndoCallbacks {
	/** Called after moving a message */
	onMessageMoved?: (messageId: string, fromBucket: StorageBucket, toBucket: StorageBucket) => void;
	/** Called after archiving a message */
	onMessageArchived?: (messageId: string) => void;
	/** Called after restoring a message */
	onMessageRestored?: (messageId: string, toBucket: StorageBucket) => void;
	/** Called after deleting a message */
	onMessageDeleted?: (messageId: string) => void;
}

// ============================================================================
// Global callback registry
// ============================================================================

let moveCallbacks: MoveUndoCallbacks = {};

/** Register callbacks for move undo operations */
export function registerMoveUndoCallbacks(callbacks: MoveUndoCallbacks): void {
	moveCallbacks = { ...moveCallbacks, ...callbacks };
}

/** Unregister all callbacks */
export function unregisterMoveUndoCallbacks(): void {
	moveCallbacks = {};
}

// ============================================================================
// Undo Action Creators
// ============================================================================

/**
 * Create an undoable action for moving a message to a different bucket
 */
export function createMessageMoveUndo(data: MessageMoveUndoData): string {
	const action: UndoableActionInput = {
		type: 'message_move',
		description: `Moved "${truncateSubject(data.subject)}" to ${formatBucket(data.newBucket)}`,
		data,
		entityIds: [data.messageId],

		// Undo: Move message back to original bucket
		undo: async () => {
			await messagesApi.moveMessage(data.messageId, data.originalBucket);

			if (moveCallbacks.onMessageMoved) {
				moveCallbacks.onMessageMoved(data.messageId, data.newBucket, data.originalBucket);
			}
		},

		// Redo: Move message to new bucket again
		execute: async () => {
			await messagesApi.moveMessage(data.messageId, data.newBucket);

			if (moveCallbacks.onMessageMoved) {
				moveCallbacks.onMessageMoved(data.messageId, data.originalBucket, data.newBucket);
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for archiving a message
 */
export function createMessageArchiveUndo(data: MessageArchiveUndoData): string {
	const action: UndoableActionInput = {
		type: 'message_archive',
		description: `Archived "${truncateSubject(data.subject)}"`,
		data,
		entityIds: [data.messageId],

		// Undo: Move message back to original bucket
		undo: async () => {
			await messagesApi.moveMessage(data.messageId, data.originalBucket);

			if (moveCallbacks.onMessageRestored) {
				moveCallbacks.onMessageRestored(data.messageId, data.originalBucket);
			}
		},

		// Redo: Archive message again
		execute: async () => {
			await messagesApi.moveMessage(data.messageId, 'archive');

			if (moveCallbacks.onMessageArchived) {
				moveCallbacks.onMessageArchived(data.messageId);
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for deleting a message (soft delete to trash)
 */
export function createMessageDeleteUndo(data: MessageDeleteUndoData): string {
	const action: UndoableActionInput = {
		type: 'message_delete',
		description: `Deleted "${truncateSubject(data.subject)}"`,
		data,
		entityIds: [data.messageId],

		// Undo: Restore message from trash
		undo: async () => {
			// Move from trash back to original bucket
			await messagesApi.moveMessage(data.messageId, data.originalBucket);

			if (moveCallbacks.onMessageRestored) {
				moveCallbacks.onMessageRestored(data.messageId, data.originalBucket);
			}
		},

		// Redo: Delete message again (soft delete to archive)
		execute: async () => {
			await messagesApi.archiveMessage(data.messageId);

			if (moveCallbacks.onMessageDeleted) {
				moveCallbacks.onMessageDeleted(data.messageId);
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for bulk moving messages
 */
export function createBulkMoveUndo(data: BulkMoveUndoData): string {
	const messageIds = data.messages.map((m) => m.messageId);

	const action: UndoableActionInput = {
		type: 'bulk_action',
		description: `Moved ${data.count} message${data.count !== 1 ? 's' : ''} to ${formatBucket(data.newBucket)}`,
		data,
		entityIds: messageIds,

		// Undo: Move each message back to its original bucket
		undo: async () => {
			for (const msg of data.messages) {
				await messagesApi.moveMessage(msg.messageId, msg.originalBucket);

				if (moveCallbacks.onMessageMoved) {
					moveCallbacks.onMessageMoved(msg.messageId, data.newBucket, msg.originalBucket);
				}
			}
		},

		// Redo: Move all messages to new bucket again
		execute: async () => {
			for (const msg of data.messages) {
				await messagesApi.moveMessage(msg.messageId, data.newBucket);

				if (moveCallbacks.onMessageMoved) {
					moveCallbacks.onMessageMoved(msg.messageId, msg.originalBucket, data.newBucket);
				}
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for bulk archiving messages
 */
export function createBulkArchiveUndo(
	messages: Array<{ messageId: string; subject: string; originalBucket: StorageBucket }>
): string {
	const messageIds = messages.map((m) => m.messageId);
	const count = messages.length;

	const action: UndoableActionInput = {
		type: 'bulk_action',
		description: `Archived ${count} message${count !== 1 ? 's' : ''}`,
		data: { messages, count },
		entityIds: messageIds,

		// Undo: Restore each message to its original bucket
		undo: async () => {
			for (const msg of messages) {
				await messagesApi.moveMessage(msg.messageId, msg.originalBucket);

				if (moveCallbacks.onMessageRestored) {
					moveCallbacks.onMessageRestored(msg.messageId, msg.originalBucket);
				}
			}
		},

		// Redo: Archive all messages again
		execute: async () => {
			for (const msg of messages) {
				await messagesApi.moveMessage(msg.messageId, 'archive');

				if (moveCallbacks.onMessageArchived) {
					moveCallbacks.onMessageArchived(msg.messageId);
				}
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for bulk deleting messages
 */
export function createBulkDeleteUndo(
	messages: Array<{ messageId: string; subject: string; originalBucket: StorageBucket }>
): string {
	const messageIds = messages.map((m) => m.messageId);
	const count = messages.length;

	const action: UndoableActionInput = {
		type: 'bulk_action',
		description: `Deleted ${count} message${count !== 1 ? 's' : ''}`,
		data: { messages, count },
		entityIds: messageIds,

		// Undo: Restore each message to its original bucket
		undo: async () => {
			for (const msg of messages) {
				await messagesApi.moveMessage(msg.messageId, msg.originalBucket);

				if (moveCallbacks.onMessageRestored) {
					moveCallbacks.onMessageRestored(msg.messageId, msg.originalBucket);
				}
			}
		},

		// Redo: Delete all messages again (soft delete to archive)
		execute: async () => {
			for (const msg of messages) {
				await messagesApi.archiveMessage(msg.messageId);

				if (moveCallbacks.onMessageDeleted) {
					moveCallbacks.onMessageDeleted(msg.messageId);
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
