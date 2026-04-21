// Rules Store - Reactive state for email routing rules
import { writable, derived, get } from 'svelte/store';
import * as rulesApi from '$lib/api/endpoints/rules';
import { demoRules } from '$lib/api/demoData';
import type { Rule, RuleInput } from '$lib/types/api';

/** Rules state shape */
export interface RulesState {
	rules: Rule[];
	editingRule: Rule | null;
	isLoading: boolean;
	isSaving: boolean;
	error: string | null;
}

const initialState: RulesState = {
	rules: [],
	editingRule: null,
	isLoading: false,
	isSaving: false,
	error: null
};

function createRulesStore() {
	const { subscribe, set, update } = writable<RulesState>(initialState);

	return {
		subscribe,

		/** Load all rules */
		async load() {
			console.log('[Rules Store] load() called');
			update((s) => ({ ...s, isLoading: true, error: null }));

			try {
				console.log('[Rules Store] Starting API call with 5s timeout...');
				
				// Add a timeout - if API doesn't respond in 5 seconds, use demo data
				const timeoutPromise = new Promise<never>((_, reject) => {
					setTimeout(() => {
						console.log('[Rules Store] Timeout fired!');
						reject(new Error('Request timeout'));
					}, 5000);
				});
				
				const rules = await Promise.race([
					rulesApi.getRules(),
					timeoutPromise
				]);
				
				console.log('[Rules Store] API returned:', rules?.length, 'rules');
				
				// CRITICAL: Fall back to demo data if API returns empty
				if (!rules || rules.length === 0) {
					console.info('[Rules Store] API returned empty, using demo data');
					update((s) => ({ ...s, rules: demoRules, isLoading: false }));
					return;
				}
				
				console.log('[Rules Store] Using API data');
				update((s) => ({ ...s, rules, isLoading: false }));
			} catch (error) {
				// This now catches timeouts AND other errors
				console.warn('[Rules Store] API failed or timed out, using demo data:', error);
				update((s) => ({
					...s,
					rules: demoRules,
					isLoading: false,
					error: null // Clear error since we have demo data
				}));
			}
		},

		/** Force demo data - emergency fallback */
		forceDemo() {
			console.log('[Rules Store] forceDemo() called - forcing demo data');
			update((s) => ({
				...s,
				rules: demoRules,
				isLoading: false,
				error: null
			}));
		},

		/** Create a new rule */
		async create(rule: RuleInput): Promise<Rule | null> {
			update((s) => ({ ...s, isSaving: true, error: null }));

			try {
				const newRule = await rulesApi.createRule(rule);
				update((s) => ({
					...s,
					rules: [...s.rules, newRule].sort((a, b) => a.priority - b.priority),
					isSaving: false
				}));
				return newRule;
			} catch (error) {
				update((s) => ({
					...s,
					isSaving: false,
					error: error instanceof Error ? error.message : 'Failed to create rule'
				}));
				return null;
			}
		},

		/** Update an existing rule */
		async update(ruleId: string, updates: Partial<RuleInput>): Promise<Rule | null> {
			update((s) => ({ ...s, isSaving: true, error: null }));

			try {
				const updatedRule = await rulesApi.updateRule(ruleId, updates);
				update((s) => ({
					...s,
					rules: s.rules.map((r) => (r.id === ruleId ? updatedRule : r)),
					editingRule: s.editingRule?.id === ruleId ? updatedRule : s.editingRule,
					isSaving: false
				}));
				return updatedRule;
			} catch (error) {
				update((s) => ({
					...s,
					isSaving: false,
					error: error instanceof Error ? error.message : 'Failed to update rule'
				}));
				return null;
			}
		},

		/** Delete a rule */
		async delete(ruleId: string): Promise<boolean> {
			const state = get({ subscribe });
			const ruleToDelete = state.rules.find((r) => r.id === ruleId);

			// Optimistic delete
			update((s) => ({
				...s,
				rules: s.rules.filter((r) => r.id !== ruleId)
			}));

			try {
				await rulesApi.deleteRule(ruleId);
				return true;
			} catch (error) {
				// Rollback
				if (ruleToDelete) {
					update((s) => ({
						...s,
						rules: [...s.rules, ruleToDelete].sort((a, b) => a.priority - b.priority),
						error: error instanceof Error ? error.message : 'Failed to delete rule'
					}));
				}
				return false;
			}
		},

		/** Toggle rule active status */
		async toggleActive(ruleId: string): Promise<void> {
			const state = get({ subscribe });
			const rule = state.rules.find((r) => r.id === ruleId);
			if (!rule) return;

			// Optimistic update
			update((s) => ({
				...s,
				rules: s.rules.map((r) =>
					r.id === ruleId ? { ...r, isActive: !r.isActive } : r
				)
			}));

			try {
				await rulesApi.toggleRuleActive(ruleId, !rule.isActive);
			} catch (error) {
				// Rollback
				update((s) => ({
					...s,
					rules: s.rules.map((r) =>
						r.id === ruleId ? { ...r, isActive: rule.isActive } : r
					),
					error: error instanceof Error ? error.message : 'Failed to toggle rule'
				}));
			}
		},

		/** Duplicate a rule */
		async duplicate(ruleId: string): Promise<Rule | null> {
			try {
				const newRule = await rulesApi.duplicateRule(ruleId);
				update((s) => ({
					...s,
					rules: [...s.rules, newRule].sort((a, b) => a.priority - b.priority)
				}));
				return newRule;
			} catch (error) {
				update((s) => ({
					...s,
					error: error instanceof Error ? error.message : 'Failed to duplicate rule'
				}));
				return null;
			}
		},

		/** Set rule being edited */
		setEditingRule(rule: Rule | null) {
			update((s) => ({ ...s, editingRule: rule }));
		},

		/** Clear error */
		clearError() {
			update((s) => ({ ...s, error: null }));
		},

		/** Reset store */
		reset() {
			set(initialState);
		}
	};
}

export const rulesStore = createRulesStore();

// Derived stores
export const rules = derived(rulesStore, ($s) => $s.rules);
export const activeRules = derived(rulesStore, ($s) => $s.rules.filter((r) => r.isActive));
export const editingRule = derived(rulesStore, ($s) => $s.editingRule);
export const rulesLoading = derived(rulesStore, ($s) => $s.isLoading);
export const rulesSaving = derived(rulesStore, ($s) => $s.isSaving);
export const rulesError = derived(rulesStore, ($s) => $s.error);
