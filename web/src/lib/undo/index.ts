// Undo System - Central exports for undo functionality
// This is the main entry point for the undo system

// ============================================================================
// Core Undo Manager
// ============================================================================

export {
	undoManager,
	// Derived stores
	canUndo,
	canRedo,
	lastAction,
	lastRedoableAction,
	isUndoProcessing,
	undoStackSize,
	redoStackSize,
	timeSinceLastAction,
	showUndoIndicator,
	recentActions,
	undoStack,
	redoStack,
	undoError,
	// Utilities
	getActionTypeName,
	getActionTypeIcon,
	// Types
	type UndoableAction,
	type UndoableActionInput,
	type UndoActionType,
	type UndoManagerState
} from './undoManager';

// ============================================================================
// Triage Undo Actions
// ============================================================================

export {
	createTriageAcceptUndo,
	createTriageReclassifyUndo,
	createTriageDeferUndo,
	createBulkTriageAcceptUndo,
	createBulkTriageArchiveUndo,
	registerTriageUndoCallbacks,
	unregisterTriageUndoCallbacks,
	type TriageAcceptUndoData,
	type TriageReclassifyUndoData,
	type TriageDeferUndoData,
	type TriageUndoCallbacks
} from './actions/triageUndo';

// ============================================================================
// Move Undo Actions
// ============================================================================

export {
	createMessageMoveUndo,
	createMessageArchiveUndo,
	createMessageDeleteUndo,
	createBulkMoveUndo,
	createBulkArchiveUndo,
	createBulkDeleteUndo,
	registerMoveUndoCallbacks,
	unregisterMoveUndoCallbacks,
	type MessageMoveUndoData,
	type MessageArchiveUndoData,
	type MessageDeleteUndoData,
	type BulkMoveUndoData,
	type MoveUndoCallbacks
} from './actions/moveUndo';

// ============================================================================
// Rule Undo Actions
// ============================================================================

export {
	createRuleCreateUndo,
	createRuleUpdateUndo,
	createRuleDeleteUndo,
	createRuleToggleUndo,
	createRuleDuplicateUndo,
	registerRuleUndoCallbacks,
	unregisterRuleUndoCallbacks,
	type RuleCreateUndoData,
	type RuleUpdateUndoData,
	type RuleDeleteUndoData,
	type RuleToggleUndoData,
	type RuleUndoCallbacks
} from './actions/ruleUndo';

// ============================================================================
// Subscription Undo Actions
// ============================================================================

export {
	createSubscriptionKeepUndo,
	createSubscriptionUnsubscribeUndo,
	createSubscriptionReviewUndo,
	createBulkSubscriptionUpdateUndo,
	createBulkUnsubscribeUndo,
	registerSubscriptionUndoCallbacks,
	unregisterSubscriptionUndoCallbacks,
	type SubscriptionKeepUndoData,
	type SubscriptionUnsubscribeUndoData,
	type SubscriptionReviewUndoData,
	type BulkSubscriptionUpdateUndoData,
	type SubscriptionUndoCallbacks
} from './actions/subscriptionUndo';

// ============================================================================
// Helper: Setup global keyboard shortcut
// ============================================================================

import { undoManager } from './undoManager';
import { browser } from '$app/environment';

/**
 * Set up global Ctrl+Z / ⌘Z keyboard shortcut for undo
 * Call this once in your app's root layout
 * @returns cleanup function to remove the listener
 */
export function setupGlobalUndoShortcut(): () => void {
	if (!browser) return () => {};

	const handleKeydown = async (event: KeyboardEvent) => {
		// Check for Ctrl+Z or ⌘Z
		const isUndo = (event.ctrlKey || event.metaKey) && event.key === 'z' && !event.shiftKey;
		// Check for Ctrl+Shift+Z or ⌘Shift+Z (redo)
		const isRedo = (event.ctrlKey || event.metaKey) && event.key === 'z' && event.shiftKey;
		// Alternative: Ctrl+Y for redo on Windows
		const isRedoAlt = event.ctrlKey && event.key === 'y';

		// Don't trigger if user is typing in an input
		const target = event.target as HTMLElement;
		const isInputActive =
			target.tagName === 'INPUT' ||
			target.tagName === 'TEXTAREA' ||
			target.isContentEditable;

		if (isInputActive) return;

		if (isUndo) {
			event.preventDefault();
			await undoManager.undo();
		} else if (isRedo || isRedoAlt) {
			event.preventDefault();
			await undoManager.redo();
		}
	};

	window.addEventListener('keydown', handleKeydown);

	return () => {
		window.removeEventListener('keydown', handleKeydown);
	};
}
