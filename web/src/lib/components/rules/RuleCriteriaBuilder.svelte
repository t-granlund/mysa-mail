<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import type { RuleMatchingCriteria } from '$lib/types/api';

	export let criteria: RuleMatchingCriteria = {};

	type CriteriaType =
		| 'senderDomain'
		| 'senderContains'
		| 'isFrom'
		| 'subjectContains'
		| 'bodyContains';
	type Operator = 'contains' | 'equals' | 'startsWith' | 'regex';

	interface CriteriaRow {
		id: string;
		type: CriteriaType;
		operator: Operator;
		value: string;
	}

	const dispatch = createEventDispatcher<{
		change: RuleMatchingCriteria;
	}>();

	const criteriaTypeOptions: { id: CriteriaType; label: string }[] = [
		{ id: 'senderDomain', label: 'From Domain' },
		{ id: 'isFrom', label: 'From Address' },
		{ id: 'senderContains', label: 'Sender Contains' },
		{ id: 'subjectContains', label: 'Subject Contains' },
		{ id: 'bodyContains', label: 'Body Contains' }
	];

	const operatorOptions: { id: Operator; label: string }[] = [
		{ id: 'contains', label: 'Contains' },
		{ id: 'equals', label: 'Equals' },
		{ id: 'startsWith', label: 'Starts with' },
		{ id: 'regex', label: 'Regex' }
	];

	// Convert criteria to rows for editing
	let rows: CriteriaRow[] = initializeRows(criteria);

	function initializeRows(c: RuleMatchingCriteria): CriteriaRow[] {
		const result: CriteriaRow[] = [];

		if (c.senderDomain) {
			c.senderDomain.forEach((v) => {
				result.push({
					id: crypto.randomUUID(),
					type: 'senderDomain',
					operator: 'equals',
					value: v
				});
			});
		}
		if (c.isFrom) {
			c.isFrom.forEach((v) => {
				result.push({ id: crypto.randomUUID(), type: 'isFrom', operator: 'equals', value: v });
			});
		}
		if (c.senderContains) {
			c.senderContains.forEach((v) => {
				result.push({
					id: crypto.randomUUID(),
					type: 'senderContains',
					operator: 'contains',
					value: v
				});
			});
		}
		if (c.subjectContains) {
			c.subjectContains.forEach((v) => {
				result.push({
					id: crypto.randomUUID(),
					type: 'subjectContains',
					operator: 'contains',
					value: v
				});
			});
		}
		if (c.bodyContains) {
			c.bodyContains.forEach((v) => {
				result.push({
					id: crypto.randomUUID(),
					type: 'bodyContains',
					operator: 'contains',
					value: v
				});
			});
		}

		return result.length > 0 ? result : [createEmptyRow()];
	}

	function createEmptyRow(): CriteriaRow {
		return {
			id: crypto.randomUUID(),
			type: 'senderDomain',
			operator: 'equals',
			value: ''
		};
	}

	function addRow() {
		rows = [...rows, createEmptyRow()];
	}

	function removeRow(id: string) {
		if (rows.length > 1) {
			rows = rows.filter((r) => r.id !== id);
			updateCriteria();
		}
	}

	function updateRow(id: string, field: keyof CriteriaRow, value: string) {
		rows = rows.map((r) => (r.id === id ? { ...r, [field]: value } : r));
		updateCriteria();
	}

	function updateCriteria() {
		const newCriteria: RuleMatchingCriteria = {};

		rows.forEach((row) => {
			if (!row.value.trim()) return;

			const val = row.value.trim();

			switch (row.type) {
				case 'senderDomain':
					newCriteria.senderDomain = [...(newCriteria.senderDomain || []), val];
					break;
				case 'isFrom':
					newCriteria.isFrom = [...(newCriteria.isFrom || []), val];
					break;
				case 'senderContains':
					newCriteria.senderContains = [...(newCriteria.senderContains || []), val];
					break;
				case 'subjectContains':
					newCriteria.subjectContains = [...(newCriteria.subjectContains || []), val];
					break;
				case 'bodyContains':
					newCriteria.bodyContains = [...(newCriteria.bodyContains || []), val];
					break;
			}
		});

		dispatch('change', newCriteria);
	}

	// Collapsed sections
	let expandedSections: Set<string> = new Set(['criteria']);

	function toggleSection(section: string) {
		if (expandedSections.has(section)) {
			expandedSections.delete(section);
		} else {
			expandedSections.add(section);
		}
		expandedSections = expandedSections;
	}
</script>

<div class="space-y-4">
	<!-- Section header -->
	<button
		type="button"
		on:click={() => toggleSection('criteria')}
		class="w-full flex items-center justify-between py-2 text-left"
	>
		<h3 class="text-sm font-semibold text-text-primary flex items-center gap-2">
			<span>Match Criteria</span>
			<span class="text-xs font-normal text-text-muted">
				({rows.filter((r) => r.value.trim()).length} conditions)
			</span>
		</h3>
		<svg
			class="w-4 h-4 text-text-muted transition-transform
				   {expandedSections.has('criteria') ? 'rotate-180' : ''}"
			fill="none"
			stroke="currentColor"
			viewBox="0 0 24 24"
		>
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
		</svg>
	</button>

	{#if expandedSections.has('criteria')}
		<div class="space-y-3">
			{#each rows as row (row.id)}
				<div class="flex items-center gap-2 p-3 bg-bg-secondary rounded-lg">
					<!-- Type selector -->
					<select
						value={row.type}
						on:change={(e) => updateRow(row.id, 'type', e.currentTarget.value)}
						class="px-3 py-2 bg-white dark:bg-dark-surface-tertiary border border-bg-tertiary dark:border-dark-border rounded-lg text-sm
							   text-text-primary focus:outline-none focus:border-accent-blue
							   focus:ring-2 focus:ring-accent-blue/20"
					>
						{#each criteriaTypeOptions as option}
							<option value={option.id}>{option.label}</option>
						{/each}
					</select>

					<!-- Operator selector -->
					<select
						value={row.operator}
						on:change={(e) => updateRow(row.id, 'operator', e.currentTarget.value)}
						class="px-3 py-2 bg-white dark:bg-dark-surface-tertiary border border-bg-tertiary dark:border-dark-border rounded-lg text-sm
							   text-text-primary focus:outline-none focus:border-accent-blue
							   focus:ring-2 focus:ring-accent-blue/20"
					>
						{#each operatorOptions as option}
							<option value={option.id}>{option.label}</option>
						{/each}
					</select>

					<!-- Value input -->
					<input
						type="text"
						value={row.value}
						on:input={(e) => updateRow(row.id, 'value', e.currentTarget.value)}
						placeholder={row.type === 'senderDomain' ? 'example.com' : 'Enter value...'}
						class="flex-1 px-3 py-2 bg-white dark:bg-dark-surface-tertiary border border-bg-tertiary dark:border-dark-border rounded-lg text-sm
							   text-text-primary placeholder:text-text-muted
							   focus:outline-none focus:border-accent-blue focus:ring-2 focus:ring-accent-blue/20"
					/>

					<!-- Remove button -->
					<button
						type="button"
						on:click={() => removeRow(row.id)}
						disabled={rows.length <= 1}
						class="p-2 text-text-muted hover:text-accent-red hover:bg-accent-red/10
							   rounded-lg transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
						title="Remove condition"
					>
						<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M6 18L18 6M6 6l12 12"
							/>
						</svg>
					</button>
				</div>
			{/each}

			<!-- Add button -->
			<button
				type="button"
				on:click={addRow}
				class="w-full py-2 border-2 border-dashed border-bg-tertiary rounded-lg
					   text-text-muted hover:border-accent-blue hover:text-accent-blue
					   transition-colors flex items-center justify-center gap-2"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M12 4v16m8-8H4"
					/>
				</svg>
				Add Condition
			</button>

			<!-- Helper text -->
			<p class="text-xs text-text-muted">
				Multiple conditions are matched with AND logic. Add multiple values of the same type for OR
				logic.
			</p>
		</div>
	{/if}
</div>
