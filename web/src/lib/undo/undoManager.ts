// Undo Manager - Central undo/redo system for the Mysa Mail app
import { writable, derived, get } from 'svelte/store';
import { toast } from '$lib/stores/toasts';

// ============================================================================
// Types
// ============================================================================

/** Represents an action that can be undone */
export interface UndoableAction {
	/** Unique identifier for this action */
	id: string;
	/** Type of action for categorization */
	type: UndoActionType;
	/** Human-readable description */
	description: string;
	/** When the action was performed */
	timestamp: Date;
	/** Re-execute the action (for redo) */
	execute: () => Promise<void>;
	/** Reverse the action */
	undo: () => Promise<void>;
	/** Original data needed for undo (type-safe payload) */
	data: unknown;
	/** Whether this action has been undone */
	isUndone: boolean;
	/** Optional: related entity IDs */
	entityIds?: string[];
}

/** Types of undoable actions */
export type UndoActionType =
	| 'triage_accept'
	| 'triage_reclassify'
	| 'triage_defer'
	| 'triage_skip'
	| 'message_move'
	| 'message_archive'
	| 'message_delete'
	| 'message_restore'
	| 'rule_create'
	| 'rule_update'
	| 'rule_delete'
	| 'rule_toggle'
	| 'subscription_keep'
	| 'subscription_unsubscribe'
	| 'subscription_review'
	| 'bulk_action'
	| 'tag_add'
	| 'tag_remove';

/** Input for creating an undoable action (without auto-generated fields) */
export interface UndoableActionInput {
	type: UndoActionType;
	description: string;
	execute: () => Promise<void>;
	undo: () => Promise<void>;
	data: unknown;
	entityIds?: string[];
}

/** State shape for the undo manager */
export interface UndoManagerState {
	/** Stack of undoable actions (most recent first) */
	undoStack: UndoableAction[];
	/** Stack of redoable actions (most recent first) */
	redoStack: UndoableAction[];
	/** Maximum number of actions to keep */
	maxStackSize: number;
	/** Whether an undo/redo operation is in progress */
	isProcessing: boolean;
	/** Last error message */
	error: string | null;
	/** Timestamp of last action */
	lastActionTime: Date | null;
}

// ============================================================================
// Configuration
// ============================================================================

const MAX_STACK_SIZE = 20;
const UNDO_INDICATOR_DISPLAY_MS = 5000;

// ============================================================================
// Utilities
// ============================================================================

/** Generate unique ID for actions */
function generateActionId(): string {
	return `undo-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
}

/** Get human-readable action type name */
export function getActionTypeName(type: UndoActionType): string {
	const names: Record<UndoActionType, string> = {
		triage_accept: 'Accept Classification',
		triage_reclassify: 'Reclassify',
		triage_defer: 'Defer',
		triage_skip: 'Skip',
		message_move: 'Move Message',
		message_archive: 'Archive',
		message_delete: 'Delete',
		message_restore: 'Restore',
		rule_create: 'Create Rule',
		rule_update: 'Update Rule',
		rule_delete: 'Delete Rule',
		rule_toggle: 'Toggle Rule',
		subscription_keep: 'Keep Subscription',
		subscription_unsubscribe: 'Unsubscribe',
		subscription_review: 'Review Later',
		bulk_action: 'Bulk Action',
		tag_add: 'Add Tag',
		tag_remove: 'Remove Tag'
	};
	return names[type] || 'Unknown Action';
}

/** Get icon for action type */
export function getActionTypeIcon(type: UndoActionType): string {
	const icons: Record<UndoActionType, string> = {
		triage_accept: 'Check',
		triage_reclassify: 'RefreshCw',
		triage_defer: 'Clock',
		triage_skip: 'SkipForward',
		message_move: 'FolderInput',
		message_archive: 'Archive',
		message_delete: 'Trash2',
		message_restore: 'RotateCcw',
		rule_create: 'FilePlus',
		rule_update: 'FileEdit',
		rule_delete: 'Trash2',
		rule_toggle: 'ToggleLeft',
		subscription_keep: 'Heart',
		subscription_unsubscribe: 'BellOff',
		subscription_review: 'Eye',
		bulk_action: 'Layers',
		tag_add: 'Tag',
		tag_remove: 'Tag'
	};
	return icons[type] || 'Circle';
}

// ============================================================================
// Store Implementation
// ============================================================================

const initialState: UndoManagerState = {
	undoStack: [],
	redoStack: [],
	maxStackSize: MAX_STACK_SIZE,
	isProcessing: false,
	error: null,
	lastActionTime: null
};

function createUndoManager() {
	const { subscribe, set, update } = writable<UndoManagerState>(initialState);

	/** Get current state */
	const getState = () => get({ subscribe });

	return {
		subscribe,

		/**
		 * Push a new undoable action onto the stack
		 * This is called after an action is performed
		 */
		push(input: UndoableActionInput): string {
			const action: UndoableAction = {
				...input,
				id: generateActionId(),
				timestamp: new Date(),
				isUndone: false
			};

			update((state) => {
				// Clear redo stack when new action is pushed (standard undo/redo behavior)
				const newUndoStack = [action, ...state.undoStack].slice(0, state.maxStackSize);
				return {
					...state,
					undoStack: newUndoStack,
					redoStack: [], // Clear redo stack
					lastActionTime: action.timestamp,
					error: null
				};
			});

			return action.id;
		},

		/**
		 * Undo the last action
		 * Returns true if successful, false otherwise
		 */
		async undo(): Promise<{ success: boolean; action: UndoableAction | null }> {
			const state = getState();

			if (state.undoStack.length === 0) {
				return { success: false, action: null };
			}

			if (state.isProcessing) {
				return { success: false, action: null };
			}

			const actionToUndo = state.undoStack[0];

			update((s) => ({ ...s, isProcessing: true, error: null }));

			try {
				// Execute the undo callback
				await actionToUndo.undo();

				// Move action from undo stack to redo stack
				update((s) => {
					const [undoneAction, ...remainingUndo] = s.undoStack;
					const updatedAction = { ...undoneAction, isUndone: true };
					return {
						...s,
						undoStack: remainingUndo,
						redoStack: [updatedAction, ...s.redoStack].slice(0, s.maxStackSize),
						isProcessing: false
					};
				});

				// Show success toast
				toast.success(`Undone: ${actionToUndo.description}`, {
					duration: 3000
				});

				return { success: true, action: actionToUndo };
			} catch (error) {
				const errorMessage = error instanceof Error ? error.message : 'Failed to undo action';

				update((s) => ({
					...s,
					isProcessing: false,
					error: errorMessage
				}));

				toast.error(`Failed to undo: ${errorMessage}`);

				return { success: false, action: null };
			}
		},

		/**
		 * Redo the last undone action
		 * Returns true if successful, false otherwise
		 */
		async redo(): Promise<{ success: boolean; action: UndoableAction | null }> {
			const state = getState();

			if (state.redoStack.length === 0) {
				return { success: false, action: null };
			}

			if (state.isProcessing) {
				return { success: false, action: null };
			}

			const actionToRedo = state.redoStack[0];

			update((s) => ({ ...s, isProcessing: true, error: null }));

			try {
				// Execute the action again
				await actionToRedo.execute();

				// Move action from redo stack back to undo stack
				update((s) => {
					const [redoneAction, ...remainingRedo] = s.redoStack;
					const updatedAction = { ...redoneAction, isUndone: false, timestamp: new Date() };
					return {
						...s,
						undoStack: [updatedAction, ...s.undoStack].slice(0, s.maxStackSize),
						redoStack: remainingRedo,
						isProcessing: false,
						lastActionTime: new Date()
					};
				});

				// Show success toast
				toast.success(`Redone: ${actionToRedo.description}`, {
					duration: 3000
				});

				return { success: true, action: actionToRedo };
			} catch (error) {
				const errorMessage = error instanceof Error ? error.message : 'Failed to redo action';

				update((s) => ({
					...s,
					isProcessing: false,
					error: errorMessage
				}));

				toast.error(`Failed to redo: ${errorMessage}`);

				return { success: false, action: null };
			}
		},

		/**
		 * Undo a specific action by ID
		 */
		async undoById(actionId: string): Promise<{ success: boolean; action: UndoableAction | null }> {
			const state = getState();
			const actionIndex = state.undoStack.findIndex((a) => a.id === actionId);

			if (actionIndex === -1) {
				return { success: false, action: null };
			}

			// For simplicity, we undo all actions up to and including this one
			// This maintains chronological consistency
			const actionsToUndo = state.undoStack.slice(0, actionIndex + 1);

			for (const action of actionsToUndo) {
				const result = await this.undo();
				if (!result.success) {
					return result;
				}
			}

			return { success: true, action: actionsToUndo[actionsToUndo.length - 1] };
		},

		/**
		 * Get the last undoable action (for display)
		 */
		getLastAction(): UndoableAction | null {
			const state = getState();
			return state.undoStack[0] ?? null;
		},

		/**
		 * Check if there are actions to undo
		 */
		canUndo(): boolean {
			return getState().undoStack.length > 0;
		},

		/**
		 * Check if there are actions to redo
		 */
		canRedo(): boolean {
			return getState().redoStack.length > 0;
		},

		/**
		 * Clear undo history for a specific entity
		 */
		clearForEntity(entityId: string): void {
			update((state) => ({
				...state,
				undoStack: state.undoStack.filter(
					(a) => !a.entityIds?.includes(entityId)
				),
				redoStack: state.redoStack.filter(
					(a) => !a.entityIds?.includes(entityId)
				)
			}));
		},

		/**
		 * Clear all undo/redo history
		 */
		clear(): void {
			update((state) => ({
				...state,
				undoStack: [],
				redoStack: [],
				error: null
			}));
		},

		/**
		 * Reset to initial state
		 */
		reset(): void {
			set(initialState);
		}
	};
}

export const undoManager = createUndoManager();

// ============================================================================
// Derived Stores
// ============================================================================

/** Whether there are actions that can be undone */
export const canUndo = derived(undoManager, ($state) => $state.undoStack.length > 0);

/** Whether there are actions that can be redone */
export const canRedo = derived(undoManager, ($state) => $state.redoStack.length > 0);

/** The last undoable action */
export const lastAction = derived(undoManager, ($state) => $state.undoStack[0] ?? null);

/** The last redoable action */
export const lastRedoableAction = derived(undoManager, ($state) => $state.redoStack[0] ?? null);

/** Whether an undo/redo operation is in progress */
export const isUndoProcessing = derived(undoManager, ($state) => $state.isProcessing);

/** Number of actions in the undo stack */
export const undoStackSize = derived(undoManager, ($state) => $state.undoStack.length);

/** Number of actions in the redo stack */
export const redoStackSize = derived(undoManager, ($state) => $state.redoStack.length);

/** Time since last action (for indicator display) */
export const timeSinceLastAction = derived(undoManager, ($state) => {
	if (!$state.lastActionTime) return null;
	return Date.now() - $state.lastActionTime.getTime();
});

/** Whether to show the undo indicator */
export const showUndoIndicator = derived(
	[canUndo, timeSinceLastAction],
	([$canUndo, $time]) => $canUndo && $time !== null && $time < UNDO_INDICATOR_DISPLAY_MS
);

/** Recent actions for display (last 5) */
export const recentActions = derived(undoManager, ($state) => $state.undoStack.slice(0, 5));

/** All undoable actions */
export const undoStack = derived(undoManager, ($state) => $state.undoStack);

/** All redoable actions */
export const redoStack = derived(undoManager, ($state) => $state.redoStack);

/** Current error state */
export const undoError = derived(undoManager, ($state) => $state.error);
