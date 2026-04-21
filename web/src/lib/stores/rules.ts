/**
 * Rules Store
 * 
 * Manages email automation rules.
 */

import { writable, derived } from 'svelte/store';

export interface Rule {
	id: string;
	name: string;
	description?: string;
	condition: string;
	action: string;
	isActive: boolean;
	priority: number;
	createdAt: string;
}

interface RulesState {
	rules: Rule[];
	loading: boolean;
	selectedRuleId: string | null;
}

function createRulesStore() {
	const { subscribe, set, update } = writable<RulesState>({
		rules: [],
		loading: false,
		selectedRuleId: null
	});

	return {
		subscribe,
		setRules: (rules: Rule[]) => update(s => ({ ...s, rules, loading: false })),
		setLoading: (loading: boolean) => update(s => ({ ...s, loading })),
		selectRule: (id: string | null) => update(s => ({ ...s, selectedRuleId: id })),
		addRule: (rule: Rule) => update(s => ({ ...s, rules: [...s.rules, rule] })),
		updateRule: (id: string, updates: Partial<Rule>) => update(s => ({
			...s,
			rules: s.rules.map(r => r.id === id ? { ...r, ...updates } : r)
		})),
		deleteRule: (id: string) => update(s => ({
			...s,
			rules: s.rules.filter(r => r.id !== id)
		})),
		clear: () => set({ rules: [], loading: false, selectedRuleId: null })
	};
}

export const rulesStore = createRulesStore();

// Derived stores
export const rulesLoading = derived(rulesStore, $s => $s.loading);
export const selectedRule = derived(rulesStore, $s => 
	$s.rules.find(r => r.id === $s.selectedRuleId) || null
);
export const activeRules = derived(rulesStore, $s => 
	$s.rules.filter(r => r.isActive)
);
