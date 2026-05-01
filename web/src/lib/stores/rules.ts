/**
 * Rules Store
 *
 * Manages email automation rules and provides a compatibility facade for the
 * rules page/components.
 */

import { derived, get, writable } from 'svelte/store';
import * as rulesApi from '$lib/api/endpoints/rules';
import type { Rule, RuleInput } from '$lib/types/api';

interface RulesState {
	rules: Rule[];
	loading: boolean;
	saving: boolean;
	error: string | null;
	selectedRuleId: string | null;
}

const initialState: RulesState = {
	rules: [],
	loading: false,
	saving: false,
	error: null,
	selectedRuleId: null
};

function createRulesStore() {
	const { subscribe, set, update } = writable<RulesState>(initialState);

	function fail(error: unknown): null {
		const message = error instanceof Error ? error.message : 'Rule operation failed';
		update((s) => ({ ...s, loading: false, saving: false, error: message }));
		return null;
	}

	return {
		subscribe,
		setRules: (rules: Rule[]) => update((s) => ({ ...s, rules, loading: false, error: null })),
		setLoading: (loading: boolean) => update((s) => ({ ...s, loading })),
		setSaving: (saving: boolean) => update((s) => ({ ...s, saving })),
		setError: (error: string | null) =>
			update((s) => ({ ...s, error, loading: false, saving: false })),
		clearError: () => update((s) => ({ ...s, error: null })),
		selectRule: (id: string | null) => update((s) => ({ ...s, selectedRuleId: id })),
		addRule: (rule: Rule) => update((s) => ({ ...s, rules: [...s.rules, rule] })),
		updateRule: (id: string, updates: Partial<Rule>) =>
			update((s) => ({
				...s,
				rules: s.rules.map((r) => (r.id === id ? { ...r, ...updates } : r))
			})),
		deleteRule: (id: string) =>
			update((s) => ({ ...s, rules: s.rules.filter((r) => r.id !== id) })),
		load: async () => {
			update((s) => ({ ...s, loading: true, error: null }));
			try {
				const loaded = await rulesApi.getRules();
				update((s) => ({ ...s, rules: loaded, loading: false }));
				return loaded;
			} catch (error) {
				fail(error);
				return [];
			}
		},
		create: async (input: RuleInput) => {
			update((s) => ({ ...s, saving: true, error: null }));
			try {
				const created = await rulesApi.createRule(input);
				update((s) => ({ ...s, rules: [...s.rules, created], saving: false }));
				return created;
			} catch (error) {
				return fail(error);
			}
		},
		update: async (id: string, input: Partial<RuleInput>) => {
			update((s) => ({ ...s, saving: true, error: null }));
			try {
				const updated = await rulesApi.updateRule(id, input);
				update((s) => ({
					...s,
					rules: s.rules.map((rule) => (rule.id === id ? updated : rule)),
					saving: false
				}));
				return updated;
			} catch (error) {
				return fail(error);
			}
		},
		delete: async (id: string) => {
			update((s) => ({ ...s, saving: true, error: null }));
			try {
				await rulesApi.deleteRule(id);
				update((s) => ({
					...s,
					rules: s.rules.filter((rule) => rule.id !== id),
					saving: false
				}));
				return true;
			} catch (error) {
				fail(error);
				return false;
			}
		},
		toggleActive: async (id: string) => {
			const rule = get({ subscribe }).rules.find((item) => item.id === id);
			if (!rule) return null;
			return await rulesApi
				.toggleRuleActive(id, !rule.isActive)
				.then((updated) => {
					update((s) => ({ ...s, rules: s.rules.map((r) => (r.id === id ? updated : r)) }));
					return updated;
				})
				.catch(fail);
		},
		duplicate: async (id: string) => {
			try {
				const duplicated = await rulesApi.duplicateRule(id);
				update((s) => ({ ...s, rules: [...s.rules, duplicated] }));
				return duplicated;
			} catch (error) {
				return fail(error);
			}
		},
		clear: () => set(initialState)
	};
}

export const rulesStore = createRulesStore();

export const rules = derived(rulesStore, ($s) => $s.rules);
export const rulesLoading = derived(rulesStore, ($s) => $s.loading);
export const rulesSaving = derived(rulesStore, ($s) => $s.saving);
export const rulesError = derived(rulesStore, ($s) => $s.error);
export const selectedRule = derived(
	rulesStore,
	($s) => $s.rules.find((rule) => rule.id === $s.selectedRuleId) || null
);
export const activeRules = derived(rulesStore, ($s) => $s.rules.filter((rule) => rule.isActive));
