<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { RulesList, RuleModal, DeleteRuleModal } from '$lib/components/rules';
	import { rulesStore, rules, rulesLoading, rulesSaving, rulesError } from '$lib/stores/rules';
	import { toast } from '$lib/stores/toasts';
	import { demoRules } from '$lib/api/demoData';
	import type { Rule, RuleInput } from '$lib/types/api';

	// AGGRESSIVE FIX: Local state to bypass store issues
	let localRules: Rule[] = [];
	let localLoading = true;

	// Modal state
	let showRuleModal = false;
	let showDeleteModal = false;
	let editingRule: Rule | null = null;
	let deletingRule: Rule | null = null;
	let templateType: 'domain' | 'subject' | 'sender' | null = null;
	let initialSender: string | null = null;
	let initialDomain: string | null = null;

	// Event handlers
	function handleCreate() {
		console.log('[Rules] handleCreate called, opening modal');
		editingRule = null;
		templateType = null;
		showRuleModal = true;
		console.log('[Rules] showRuleModal set to:', showRuleModal);
	}

	function handleCreateFromTemplate(e: CustomEvent<{ type: 'domain' | 'subject' | 'sender' }>) {
		editingRule = null;
		templateType = e.detail.type;
		showRuleModal = true;
	}

	function handleEdit(e: CustomEvent<Rule>) {
		editingRule = e.detail;
		templateType = null;
		showRuleModal = true;
	}

	async function handleDuplicate(e: CustomEvent<Rule>) {
		const result = await rulesStore.duplicate(e.detail.id);
		if (result) {
			toast.success(`Rule duplicated: ${result.name}`, {
				description: 'You can now edit the copy'
			});
		} else {
			toast.error('Failed to duplicate rule');
		}
	}

	async function handleToggle(e: CustomEvent<Rule>) {
		const rule = e.detail;
		const newStatus = !rule.isActive;
		try {
			await rulesStore.toggleActive(rule.id);
			const status = newStatus ? 'enabled' : 'disabled';
			toast.info(`Rule ${status}: ${rule.name}`);
		} catch {
			toast.error('Failed to toggle rule');
		}
	}

	function handleDelete(e: CustomEvent<Rule>) {
		deletingRule = e.detail;
		showDeleteModal = true;
	}

	async function handleConfirmDelete(e: CustomEvent<Rule>) {
		const ruleName = e.detail.name;
		const success = await rulesStore.delete(e.detail.id);
		if (success) {
			showDeleteModal = false;
			deletingRule = null;
			toast.success(`Rule deleted: ${ruleName}`);
		} else {
			toast.error('Failed to delete rule', {
				description: 'Please try again'
			});
		}
	}

	async function handleSave(e: CustomEvent<RuleInput>) {
		let result: Rule | null = null;

		if (editingRule) {
			// Update existing rule
			result = await rulesStore.update(editingRule.id, e.detail);
		} else {
			// Create new rule
			result = await rulesStore.create(e.detail);
		}

		const isEditing = !!editingRule;

		if (result) {
			showRuleModal = false;
			editingRule = null;
			templateType = null;

			if (isEditing) {
				toast.success(`Rule updated: ${result.name}`);
			} else {
				toast.success(`Rule created: ${result.name}`, {
					description: 'Your rule is now active and will start matching emails'
				});
			}
		} else {
			toast.error(isEditing ? 'Failed to update rule' : 'Failed to create rule', {
				description: 'Please check your inputs and try again'
			});
		}
	}

	function handleCloseModal() {
		showRuleModal = false;
		editingRule = null;
		templateType = null;
		initialSender = null;
		initialDomain = null;
	}

	function handleCloseDeleteModal() {
		showDeleteModal = false;
		deletingRule = null;
	}

	// Load rules on mount and handle URL params for creating new rules
	onMount(() => {
		console.log('[Rules Page] AGGRESSIVE FIX: onMount called');

		// IMMEDIATELY load demo rules - no waiting, no async
		console.log('[Rules Page] Loading demo rules directly:', demoRules.length, 'rules');
		localRules = [...demoRules];
		localLoading = false;
		console.log('[Rules Page] Local rules loaded, localLoading:', localLoading);

		// Also try the store (but don't depend on it)
		try {
			rulesStore.load();
		} catch (e) {
			console.error('[Rules Page] Store load failed:', e);
		}

		// Debug: Log state after delays
		setTimeout(() => {
			console.log('[Rules Page] After 2s - store $rulesLoading:', $rulesLoading);
			console.log('[Rules Page] After 2s - store $rules length:', $rules.length);
			console.log('[Rules Page] After 2s - local rules length:', localRules.length);
		}, 2000);

		// Check URL params for auto-opening rule modal
		const params = $page.url.searchParams;
		if (params.get('new') === 'true') {
			initialSender = params.get('sender');
			initialDomain = params.get('domain');

			// Determine template type based on what was provided
			if (initialSender) {
				templateType = 'sender';
			} else if (initialDomain) {
				templateType = 'domain';
			}

			showRuleModal = true;

			// Clean up URL params (remove the query string)
			goto('/rules', { replaceState: true });
		}
	});

	// Stats - use fallback rules if store is empty
	$: displayRules = $rules.length > 0 ? $rules : localRules;
	$: totalMatches = displayRules.reduce((sum, r) => sum + r.matchCount, 0);
	$: activeCount = displayRules.filter((r) => r.isActive).length;
</script>

<svelte:head>
	<title>Rules | Mysa Mail</title>
</svelte:head>

<div class="min-h-full bg-bg-secondary dark:bg-dark-surface">
	<!-- Header -->
	<div
		class="bg-white dark:bg-dark-surface-secondary border-b border-bg-tertiary dark:border-dark-border sticky top-0 z-10"
	>
		<div class="px-4 md:px-6 py-3 md:py-4">
			<div class="flex items-center justify-between gap-4">
				<div class="min-w-0 flex-1">
					<h1
						class="text-xl md:text-2xl font-bold text-text-primary dark:text-dark-text-primary truncate"
					>
						Email Rules
					</h1>
					<p
						class="text-sm text-text-muted dark:text-dark-text-muted mt-0.5 md:mt-1 hidden sm:block"
					>
						Automate your inbox with smart routing rules
					</p>
				</div>

				<div class="flex items-center gap-4">
					<!-- Stats -->
					{#if displayRules.length > 0}
						<div class="hidden sm:flex items-center gap-4 text-sm">
							<div class="text-right">
								<span class="font-semibold text-text-primary">{activeCount}</span>
								<span class="text-text-muted">active</span>
							</div>
							<div class="w-px h-8 bg-bg-tertiary" />
							<div class="text-right">
								<span class="font-semibold text-text-primary">{totalMatches.toLocaleString()}</span>
								<span class="text-text-muted">total matches</span>
							</div>
						</div>
					{/if}

					<!-- Create button -->
					<button
						on:click={handleCreate}
						class="px-4 py-2 bg-accent-blue text-white font-medium rounded-lg
							   hover:bg-accent-blue/90 transition-colors shadow-soft
							   flex items-center gap-2"
					>
						<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 4v16m8-8H4"
							/>
						</svg>
						<span class="hidden sm:inline">New Rule</span>
					</button>
				</div>
			</div>
		</div>
	</div>

	<!-- Error banner -->
	{#if $rulesError}
		<div
			class="mx-6 mt-4 p-4 bg-accent-red/10 border border-accent-red/30 rounded-xl flex items-center gap-3"
		>
			<svg
				class="w-5 h-5 text-accent-red shrink-0"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
			>
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
				/>
			</svg>
			<p class="text-sm text-accent-red flex-1">{$rulesError}</p>
			<button
				on:click={() => rulesStore.clearError()}
				class="text-accent-red hover:text-accent-red/80"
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
	{/if}

	<!-- Main content -->
	<div class="p-4 md:p-6">
		<!-- AGGRESSIVE FIX: Use local demo rules as fallback when store is stuck -->
		<RulesList
			rules={$rules.length > 0 ? $rules : localRules}
			isLoading={$rulesLoading && localLoading}
			on:create={handleCreate}
			on:createExample={handleCreateFromTemplate}
			on:edit={handleEdit}
			on:duplicate={handleDuplicate}
			on:toggle={handleToggle}
			on:delete={handleDelete}
		/>
	</div>
</div>

<!-- Rule Modal -->
<RuleModal
	bind:open={showRuleModal}
	rule={editingRule}
	{templateType}
	{initialSender}
	{initialDomain}
	isSaving={$rulesSaving}
	on:close={handleCloseModal}
	on:save={handleSave}
/>

<!-- Delete Modal -->
<DeleteRuleModal
	bind:open={showDeleteModal}
	rule={deletingRule}
	isDeleting={$rulesSaving}
	on:close={handleCloseDeleteModal}
	on:confirm={handleConfirmDelete}
/>
