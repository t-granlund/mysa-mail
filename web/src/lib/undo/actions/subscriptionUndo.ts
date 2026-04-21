// Subscription Undo Actions - Undo handlers for subscription operations
import { undoManager, type UndoableActionInput } from '../undoManager';
import * as subscriptionsApi from '$lib/api/endpoints/subscriptions';
import type { SubscriptionCard, SubscriptionStatus } from '$lib/types/api';

// ============================================================================
// Types
// ============================================================================

/** Data stored for subscription keep undo */
export interface SubscriptionKeepUndoData {
	subscriptionId: string;
	senderName: string;
	previousStatus: SubscriptionStatus;
}

/** Data stored for subscription unsubscribe undo */
export interface SubscriptionUnsubscribeUndoData {
	subscriptionId: string;
	senderName: string;
	previousStatus: SubscriptionStatus;
	/** Full subscription snapshot for restoration */
	subscriptionSnapshot?: SubscriptionCard;
}

/** Data stored for subscription review undo */
export interface SubscriptionReviewUndoData {
	subscriptionId: string;
	senderName: string;
	previousStatus: SubscriptionStatus;
}

/** Data stored for bulk subscription update undo */
export interface BulkSubscriptionUpdateUndoData {
	subscriptions: Array<{
		subscriptionId: string;
		senderName: string;
		previousStatus: SubscriptionStatus;
	}>;
	newStatus: SubscriptionStatus;
	count: number;
}

/** Callbacks for local state updates */
export interface SubscriptionUndoCallbacks {
	/** Called after a subscription status is updated */
	onStatusUpdated?: (subscriptionId: string, status: SubscriptionStatus) => void;
	/** Called after a subscription is restored */
	onSubscriptionRestored?: (subscription: SubscriptionCard) => void;
	/** Called after a subscription is unsubscribed */
	onUnsubscribed?: (subscriptionId: string) => void;
}

// ============================================================================
// Global callback registry
// ============================================================================

let subscriptionCallbacks: SubscriptionUndoCallbacks = {};

/** Register callbacks for subscription undo operations */
export function registerSubscriptionUndoCallbacks(callbacks: SubscriptionUndoCallbacks): void {
	subscriptionCallbacks = { ...subscriptionCallbacks, ...callbacks };
}

/** Unregister all callbacks */
export function unregisterSubscriptionUndoCallbacks(): void {
	subscriptionCallbacks = {};
}

// ============================================================================
// Undo Action Creators
// ============================================================================

/**
 * Create an undoable action for keeping a subscription
 */
export function createSubscriptionKeepUndo(data: SubscriptionKeepUndoData): string {
	const action: UndoableActionInput = {
		type: 'subscription_keep',
		description: `Kept subscription from "${truncateName(data.senderName)}"`,
		data,
		entityIds: [data.subscriptionId],

		// Undo: Restore previous status
		undo: async () => {
			await subscriptionsApi.updateSubscription(data.subscriptionId, {
				status: data.previousStatus
			});

			if (subscriptionCallbacks.onStatusUpdated) {
				subscriptionCallbacks.onStatusUpdated(data.subscriptionId, data.previousStatus);
			}
		},

		// Redo: Keep the subscription again
		execute: async () => {
			await subscriptionsApi.keepSubscription(data.subscriptionId);

			if (subscriptionCallbacks.onStatusUpdated) {
				subscriptionCallbacks.onStatusUpdated(data.subscriptionId, 'kept');
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for unsubscribing
 */
export function createSubscriptionUnsubscribeUndo(data: SubscriptionUnsubscribeUndoData): string {
	const action: UndoableActionInput = {
		type: 'subscription_unsubscribe',
		description: `Unsubscribed from "${truncateName(data.senderName)}"`,
		data,
		entityIds: [data.subscriptionId],

		// Undo: Restore previous status (re-subscribe essentially)
		undo: async () => {
			// Update status back to previous state
			await subscriptionsApi.updateSubscription(data.subscriptionId, {
				status: data.previousStatus
			});

			if (subscriptionCallbacks.onStatusUpdated) {
				subscriptionCallbacks.onStatusUpdated(data.subscriptionId, data.previousStatus);
			}

			if (data.subscriptionSnapshot && subscriptionCallbacks.onSubscriptionRestored) {
				subscriptionCallbacks.onSubscriptionRestored(data.subscriptionSnapshot);
			}
		},

		// Redo: Unsubscribe again
		execute: async () => {
			await subscriptionsApi.unsubscribe(data.subscriptionId);

			if (subscriptionCallbacks.onUnsubscribed) {
				subscriptionCallbacks.onUnsubscribed(data.subscriptionId);
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for marking a subscription for review
 */
export function createSubscriptionReviewUndo(data: SubscriptionReviewUndoData): string {
	const action: UndoableActionInput = {
		type: 'subscription_review',
		description: `Marked "${truncateName(data.senderName)}" for review`,
		data,
		entityIds: [data.subscriptionId],

		// Undo: Restore previous status
		undo: async () => {
			await subscriptionsApi.updateSubscription(data.subscriptionId, {
				status: data.previousStatus
			});

			if (subscriptionCallbacks.onStatusUpdated) {
				subscriptionCallbacks.onStatusUpdated(data.subscriptionId, data.previousStatus);
			}
		},

		// Redo: Mark for review again
		execute: async () => {
			await subscriptionsApi.reviewSubscription(data.subscriptionId);

			if (subscriptionCallbacks.onStatusUpdated) {
				subscriptionCallbacks.onStatusUpdated(data.subscriptionId, 'review');
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for bulk subscription update
 */
export function createBulkSubscriptionUpdateUndo(data: BulkSubscriptionUpdateUndoData): string {
	const subscriptionIds = data.subscriptions.map((s) => s.subscriptionId);

	const actionDescription = getStatusActionDescription(data.newStatus, data.count);

	const action: UndoableActionInput = {
		type: 'bulk_action',
		description: actionDescription,
		data,
		entityIds: subscriptionIds,

		// Undo: Restore each subscription to its previous status
		undo: async () => {
			for (const sub of data.subscriptions) {
				await subscriptionsApi.updateSubscription(sub.subscriptionId, {
					status: sub.previousStatus
				});

				if (subscriptionCallbacks.onStatusUpdated) {
					subscriptionCallbacks.onStatusUpdated(sub.subscriptionId, sub.previousStatus);
				}
			}
		},

		// Redo: Update all subscriptions to new status
		execute: async () => {
			await subscriptionsApi.bulkUpdateSubscriptions(subscriptionIds, data.newStatus);

			for (const sub of data.subscriptions) {
				if (subscriptionCallbacks.onStatusUpdated) {
					subscriptionCallbacks.onStatusUpdated(sub.subscriptionId, data.newStatus);
				}
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for bulk unsubscribe
 */
export function createBulkUnsubscribeUndo(
	subscriptions: Array<{
		subscriptionId: string;
		senderName: string;
		previousStatus: SubscriptionStatus;
	}>
): string {
	const subscriptionIds = subscriptions.map((s) => s.subscriptionId);
	const count = subscriptions.length;

	const action: UndoableActionInput = {
		type: 'bulk_action',
		description: `Unsubscribed from ${count} sender${count !== 1 ? 's' : ''}`,
		data: { subscriptions, count },
		entityIds: subscriptionIds,

		// Undo: Restore each subscription to its previous status
		undo: async () => {
			for (const sub of subscriptions) {
				await subscriptionsApi.updateSubscription(sub.subscriptionId, {
					status: sub.previousStatus
				});

				if (subscriptionCallbacks.onStatusUpdated) {
					subscriptionCallbacks.onStatusUpdated(sub.subscriptionId, sub.previousStatus);
				}
			}
		},

		// Redo: Unsubscribe from all
		execute: async () => {
			for (const sub of subscriptions) {
				await subscriptionsApi.unsubscribe(sub.subscriptionId);

				if (subscriptionCallbacks.onUnsubscribed) {
					subscriptionCallbacks.onUnsubscribed(sub.subscriptionId);
				}
			}
		}
	};

	return undoManager.push(action);
}

// ============================================================================
// Helpers
// ============================================================================

/** Truncate sender name for display */
function truncateName(name: string, maxLength: number = 30): string {
	if (name.length <= maxLength) return name;
	return name.substring(0, maxLength - 3) + '...';
}

/** Get action description based on status */
function getStatusActionDescription(status: SubscriptionStatus, count: number): string {
	const plural = count !== 1 ? 's' : '';

	switch (status) {
		case 'kept':
			return `Kept ${count} subscription${plural}`;
		case 'unsubscribed':
			return `Unsubscribed from ${count} sender${plural}`;
		case 'review':
			return `Marked ${count} subscription${plural} for review`;
		case 'pending':
			return `Reset ${count} subscription${plural} to pending`;
		default:
			return `Updated ${count} subscription${plural}`;
	}
}
