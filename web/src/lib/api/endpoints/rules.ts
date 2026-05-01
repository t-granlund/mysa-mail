// Rules API Endpoints with Demo Mode Support
import { api, apiWithDemoFallback, mutationWithDemoFallback } from '../client';
import { demoRules } from '../demoData';
import type { Rule, RuleInput, RuleTestResult, SuccessResponse } from '$lib/types/api';

/** Get all rules */
export async function getRules(params?: {
	active?: boolean;
	sortBy?: 'priority' | 'name' | 'matchCount' | 'createdAt';
	sortOrder?: 'asc' | 'desc';
}): Promise<Rule[]> {
	console.log('[Rules API] getRules() called');
	return apiWithDemoFallback(
		async () => {
			console.log('[Rules API] Making API request to /rules...');
			const result = await api.get<Rule[]>('/rules', {
				params: {
					active: params?.active,
					sort_by: params?.sortBy ?? 'priority',
					sort_order: params?.sortOrder ?? 'asc'
				}
			});
			console.log('[Rules API] API response:', result?.length, 'rules');
			return result;
		},
		() => {
			console.log('[Rules API] Using demo data fallback');
			let rules = [...demoRules];
			if (params?.active !== undefined) {
				rules = rules.filter((r) => r.isActive === params.active);
			}
			return rules;
		}
	);
}

/** Get a single rule by ID */
export async function getRule(ruleId: string): Promise<Rule> {
	return apiWithDemoFallback(
		() => api.get(`/rules/${ruleId}`),
		() => demoRules.find((r) => r.id === ruleId) ?? demoRules[0]
	);
}

/** Create a new rule */
export async function createRule(rule: RuleInput): Promise<Rule> {
	const newRule: Rule = {
		id: `rule-${Date.now()}`,
		...rule,
		condition: rule.condition ?? { type: 'all' },
		action: rule.action ?? { type: 'archive' },
		matchingCriteria: rule.matchingCriteria ?? {},
		destination: rule.destination ?? { bucket: 'archive' },
		isActive: rule.isActive ?? true,
		priority: rule.priority ?? 100,
		matchCount: 0,
		lastMatchedAt: undefined,
		createdAt: new Date().toISOString(),
		updatedAt: new Date().toISOString()
	};
	return mutationWithDemoFallback(() => api.post('/rules', rule), newRule);
}

/** Update an existing rule */
export async function updateRule(ruleId: string, rule: Partial<RuleInput>): Promise<Rule> {
	const existing = demoRules.find((r) => r.id === ruleId) ?? demoRules[0];
	const updated: Rule = {
		...existing,
		...rule,
		updatedAt: new Date().toISOString()
	};
	return mutationWithDemoFallback(() => api.put(`/rules/${ruleId}`, rule), updated);
}

/** Delete a rule */
export async function deleteRule(ruleId: string): Promise<SuccessResponse> {
	return mutationWithDemoFallback(() => api.delete(`/rules/${ruleId}`), {
		success: true,
		message: 'Rule deleted'
	});
}

/** Toggle rule active status */
export async function toggleRuleActive(ruleId: string, isActive: boolean): Promise<Rule> {
	const existing = demoRules.find((r) => r.id === ruleId) ?? demoRules[0];
	return mutationWithDemoFallback(() => api.patch(`/rules/${ruleId}`, { isActive }), {
		...existing,
		isActive,
		updatedAt: new Date().toISOString()
	});
}

/** Update rule priority */
export async function updateRulePriority(ruleId: string, priority: number): Promise<Rule> {
	const existing = demoRules.find((r) => r.id === ruleId) ?? demoRules[0];
	return mutationWithDemoFallback(() => api.patch(`/rules/${ruleId}`, { priority }), {
		...existing,
		priority,
		updatedAt: new Date().toISOString()
	});
}

/** Reorder rules (bulk priority update) */
export async function reorderRules(ruleIds: string[]): Promise<SuccessResponse> {
	return mutationWithDemoFallback(() => api.post('/rules/reorder', { ruleIds }), {
		success: true,
		message: 'Rules reordered'
	});
}

/** Test a rule against a message */
export async function testRule(ruleId: string, messageId: string): Promise<RuleTestResult> {
	return apiWithDemoFallback(
		() => api.post(`/rules/${ruleId}/test`, { messageId }),
		() => ({
			ruleId,
			matched: true,
			matchCount: 1,
			sampleMatches: []
		})
	);
}

/** Test rule criteria without saving */
export async function testRuleCriteria(
	condition: RuleInput['condition'],
	messageId: string
): Promise<RuleTestResult> {
	return apiWithDemoFallback(
		() => api.post('/rules/test', { condition, messageId }),
		() => ({
			ruleId: 'test',
			matched: true,
			matchCount: 1,
			sampleMatches: []
		})
	);
}

/** Get rule match history */
export async function getRuleMatchHistory(
	ruleId: string,
	limit?: number
): Promise<{ messageId: string; matchedAt: string; subject: string }[]> {
	return apiWithDemoFallback(
		() => api.get(`/rules/${ruleId}/history`, { params: { limit: limit ?? 20 } }),
		() =>
			[
				{
					messageId: 'msg-1',
					matchedAt: new Date().toISOString(),
					subject: 'RE: Q4 Budget Discussion'
				},
				{
					messageId: 'msg-2',
					matchedAt: new Date(Date.now() - 86400000).toISOString(),
					subject: 'Weekly Report'
				},
				{
					messageId: 'msg-3',
					matchedAt: new Date(Date.now() - 172800000).toISOString(),
					subject: 'Meeting Follow-up'
				}
			].slice(0, limit ?? 20)
	);
}

/** Duplicate a rule */
export async function duplicateRule(ruleId: string): Promise<Rule> {
	const existing = demoRules.find((r) => r.id === ruleId) ?? demoRules[0];
	const duplicated: Rule = {
		...existing,
		id: `rule-${Date.now()}`,
		name: `${existing.name} (Copy)`,
		matchCount: 0,
		lastMatchedAt: undefined,
		createdAt: new Date().toISOString(),
		updatedAt: new Date().toISOString()
	};
	return mutationWithDemoFallback(() => api.post(`/rules/${ruleId}/duplicate`), duplicated);
}

/** Import rules from JSON */
export async function importRules(
	rules: RuleInput[]
): Promise<{ imported: number; failed: number }> {
	return mutationWithDemoFallback(() => api.post('/rules/import', { rules }), {
		imported: rules.length,
		failed: 0
	});
}

/** Export rules to JSON */
export async function exportRules(): Promise<Rule[]> {
	return apiWithDemoFallback(() => api.get('/rules/export'), demoRules);
}
