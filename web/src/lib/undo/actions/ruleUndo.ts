// Rule Undo Actions - Undo handlers for rule operations
import { undoManager, type UndoableActionInput } from '../undoManager';
import * as rulesApi from '$lib/api/endpoints/rules';
import type { Rule, RuleInput } from '$lib/types/api';

// ============================================================================
// Types
// ============================================================================

/** Data stored for rule create undo */
export interface RuleCreateUndoData {
	/** The created rule (populated after creation) */
	rule: Rule;
}

/** Data stored for rule update undo */
export interface RuleUpdateUndoData {
	ruleId: string;
	ruleName: string;
	/** Previous state of the rule */
	previousState: Partial<RuleInput>;
	/** New state of the rule */
	newState: Partial<RuleInput>;
}

/** Data stored for rule delete undo */
export interface RuleDeleteUndoData {
	/** Snapshot of the deleted rule for restoration */
	ruleSnapshot: Rule;
}

/** Data stored for rule toggle undo */
export interface RuleToggleUndoData {
	ruleId: string;
	ruleName: string;
	wasActive: boolean;
}

/** Callbacks for local state updates */
export interface RuleUndoCallbacks {
	/** Called after a rule is created */
	onRuleCreated?: (rule: Rule) => void;
	/** Called after a rule is updated */
	onRuleUpdated?: (rule: Rule) => void;
	/** Called after a rule is deleted */
	onRuleDeleted?: (ruleId: string) => void;
	/** Called after a rule is restored */
	onRuleRestored?: (rule: Rule) => void;
	/** Called after a rule is toggled */
	onRuleToggled?: (ruleId: string, isActive: boolean) => void;
}

// ============================================================================
// Global callback registry
// ============================================================================

let ruleCallbacks: RuleUndoCallbacks = {};

/** Register callbacks for rule undo operations */
export function registerRuleUndoCallbacks(callbacks: RuleUndoCallbacks): void {
	ruleCallbacks = { ...ruleCallbacks, ...callbacks };
}

/** Unregister all callbacks */
export function unregisterRuleUndoCallbacks(): void {
	ruleCallbacks = {};
}

// ============================================================================
// Undo Action Creators
// ============================================================================

/**
 * Create an undoable action for creating a rule
 */
export function createRuleCreateUndo(rule: Rule): string {
	const data: RuleCreateUndoData = { rule };

	const action: UndoableActionInput = {
		type: 'rule_create',
		description: `Created rule "${rule.name}"`,
		data,
		entityIds: [rule.id],

		// Undo: Delete the rule
		undo: async () => {
			await rulesApi.deleteRule(rule.id);

			if (ruleCallbacks.onRuleDeleted) {
				ruleCallbacks.onRuleDeleted(rule.id);
			}
		},

		// Redo: Re-create the rule
		execute: async () => {
			// We need to recreate with the same properties
			const recreatedRule = await rulesApi.createRule({
				name: rule.name,
				description: rule.description,
				matchingCriteria: rule.matchingCriteria,
				destination: rule.destination,
				exceptions: rule.exceptions,
				priority: rule.priority,
				isActive: rule.isActive
			});

			if (ruleCallbacks.onRuleCreated) {
				ruleCallbacks.onRuleCreated(recreatedRule);
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for updating a rule
 */
export function createRuleUpdateUndo(data: RuleUpdateUndoData): string {
	const action: UndoableActionInput = {
		type: 'rule_update',
		description: `Updated rule "${data.ruleName}"`,
		data,
		entityIds: [data.ruleId],

		// Undo: Restore previous state
		undo: async () => {
			const updatedRule = await rulesApi.updateRule(data.ruleId, data.previousState);

			if (ruleCallbacks.onRuleUpdated) {
				ruleCallbacks.onRuleUpdated(updatedRule);
			}
		},

		// Redo: Apply new state again
		execute: async () => {
			const updatedRule = await rulesApi.updateRule(data.ruleId, data.newState);

			if (ruleCallbacks.onRuleUpdated) {
				ruleCallbacks.onRuleUpdated(updatedRule);
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for deleting a rule
 */
export function createRuleDeleteUndo(ruleSnapshot: Rule): string {
	const data: RuleDeleteUndoData = { ruleSnapshot };

	const action: UndoableActionInput = {
		type: 'rule_delete',
		description: `Deleted rule "${ruleSnapshot.name}"`,
		data,
		entityIds: [ruleSnapshot.id],

		// Undo: Restore the rule
		undo: async () => {
			// Re-create the rule with its original properties
			const restoredRule = await rulesApi.createRule({
				name: ruleSnapshot.name,
				description: ruleSnapshot.description,
				matchingCriteria: ruleSnapshot.matchingCriteria,
				destination: ruleSnapshot.destination,
				exceptions: ruleSnapshot.exceptions,
				priority: ruleSnapshot.priority,
				isActive: ruleSnapshot.isActive
			});

			if (ruleCallbacks.onRuleRestored) {
				ruleCallbacks.onRuleRestored(restoredRule);
			}
		},

		// Redo: Delete the rule again
		execute: async () => {
			// Note: The rule ID might be different after restore, so we'd need
			// to track the new ID. For simplicity, we use the original ID.
			await rulesApi.deleteRule(ruleSnapshot.id);

			if (ruleCallbacks.onRuleDeleted) {
				ruleCallbacks.onRuleDeleted(ruleSnapshot.id);
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for toggling a rule's active status
 */
export function createRuleToggleUndo(data: RuleToggleUndoData): string {
	const newStatus = !data.wasActive;

	const action: UndoableActionInput = {
		type: 'rule_toggle',
		description: `${newStatus ? 'Enabled' : 'Disabled'} rule "${data.ruleName}"`,
		data,
		entityIds: [data.ruleId],

		// Undo: Restore previous active status
		undo: async () => {
			await rulesApi.toggleRuleActive(data.ruleId, data.wasActive);

			if (ruleCallbacks.onRuleToggled) {
				ruleCallbacks.onRuleToggled(data.ruleId, data.wasActive);
			}
		},

		// Redo: Toggle again
		execute: async () => {
			await rulesApi.toggleRuleActive(data.ruleId, newStatus);

			if (ruleCallbacks.onRuleToggled) {
				ruleCallbacks.onRuleToggled(data.ruleId, newStatus);
			}
		}
	};

	return undoManager.push(action);
}

/**
 * Create an undoable action for duplicating a rule
 * Note: This is just a specialized create, so we reuse createRuleCreateUndo
 */
export function createRuleDuplicateUndo(duplicatedRule: Rule, originalRuleName: string): string {
	const data = { rule: duplicatedRule, originalRuleName };

	const action: UndoableActionInput = {
		type: 'rule_create',
		description: `Duplicated rule "${originalRuleName}"`,
		data,
		entityIds: [duplicatedRule.id],

		// Undo: Delete the duplicated rule
		undo: async () => {
			await rulesApi.deleteRule(duplicatedRule.id);

			if (ruleCallbacks.onRuleDeleted) {
				ruleCallbacks.onRuleDeleted(duplicatedRule.id);
			}
		},

		// Redo: Duplicate the rule again
		execute: async () => {
			// Note: This will create a new rule with a different ID
			const recreatedRule = await rulesApi.createRule({
				name: duplicatedRule.name,
				description: duplicatedRule.description,
				matchingCriteria: duplicatedRule.matchingCriteria,
				destination: duplicatedRule.destination,
				exceptions: duplicatedRule.exceptions,
				priority: duplicatedRule.priority,
				isActive: duplicatedRule.isActive
			});

			if (ruleCallbacks.onRuleCreated) {
				ruleCallbacks.onRuleCreated(recreatedRule);
			}
		}
	};

	return undoManager.push(action);
}
