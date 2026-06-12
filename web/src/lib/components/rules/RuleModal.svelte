<script lang="ts">
	import { createEventDispatcher, onMount } from 'svelte';
	import Modal from '$lib/components/ui/Modal.svelte';
	import RuleCriteriaBuilder from './RuleCriteriaBuilder.svelte';
	import RulePreview from './RulePreview.svelte';
	import type {
		Rule,
		RuleInput,
		RuleMatchingCriteria,
		RuleDestination,
		RuleExceptions,
		StorageBucket,
		OverlayTag
	} from '$lib/types/api';

	export let open = false;
	export let rule: Rule | null = null; // null = creating new, otherwise editing
	export let isSaving = false;
	export let templateType: 'domain' | 'subject' | 'sender' | null = null;
	export let initialSender: string | null = null; // Pre-fill sender email for new rules
	export let initialDomain: string | null = null; // Pre-fill domain for new rules

	const dispatch = createEventDispatcher<{
		close: void;
		save: RuleInput;
	}>();

	// Form state
	let name = '';
	let description = '';
	let matchingCriteria: RuleMatchingCriteria = {};
	let destination: RuleDestination = { bucket: 'archive' };
	let exceptions: RuleExceptions = {};
	let isActive = true;

	// Exceptions input
	let excludeSendersText = '';

	// Validation
	let errors: { name?: string; criteria?: string; destination?: string } = {};

	// Available buckets
	const bucketOptions: { id: StorageBucket; label: string }[] = [
		{ id: 'work_primary', label: 'Work Primary' },
		{ id: 'work_brand_a', label: 'Work Brand A' },
		{ id: 'work_brand_b', label: 'Lash Lounge' },
		{ id: 'work_brand_c', label: 'Work Brand C' },
		{ id: 'subscriptions_review', label: 'Subscriptions (Review)' },
		{ id: 'subscriptions_kept', label: 'Subscriptions (Kept)' },
		{ id: 'automations_low_priority', label: 'Automations (Low)' },
		{ id: 'automations_needs_review', label: 'Automations (Review)' },
		{ id: 'receipts_invoices', label: 'Receipts & Invoices' },
		{ id: 'reference', label: 'Reference' },
		{ id: 'archive', label: 'Archive' }
	];

	// Available overlay tags
	const tagOptions: { id: OverlayTag; label: string; color: string }[] = [
		{ id: 'action_required', label: 'Action Required', color: 'bg-accent-red' },
		{ id: 'urgent', label: 'Urgent', color: 'bg-accent-red' },
		{ id: 'waiting_on', label: 'Waiting On', color: 'bg-accent-yellow' },
		{ id: 'delegate', label: 'Delegate', color: 'bg-accent-blue' },
		{ id: 'read_later', label: 'Read Later', color: 'bg-text-muted' },
		{ id: 'fyi', label: 'FYI', color: 'bg-accent-green' }
	];

	let selectedTags: OverlayTag[] = [];

	// Initialize form when rule changes or modal opens
	$: if (open) {
		initializeForm();
	}

	function initializeForm() {
		if (rule) {
			// Editing existing rule
			name = rule.name;
			description = rule.description ?? '';
			matchingCriteria = { ...rule.matchingCriteria };
			destination = { ...rule.destination };
			exceptions = rule.exceptions ? { ...rule.exceptions } : {};
			isActive = rule.isActive;
			selectedTags = [...(rule.destination.tags ?? [])];
			excludeSendersText = (rule.exceptions?.excludeSenders ?? []).join('\n');
		} else if (templateType) {
			// Creating from template
			resetForm();
			applyTemplate(templateType);
		} else {
			// Creating new
			resetForm();
		}
		errors = {};
	}

	function resetForm() {
		name = '';
		description = '';
		matchingCriteria = {};
		destination = { bucket: 'archive' };
		exceptions = {};
		isActive = true;
		selectedTags = [];
		excludeSendersText = '';
	}

	function applyTemplate(type: 'domain' | 'subject' | 'sender') {
		switch (type) {
			case 'domain':
				name = initialDomain ? `Rule for ${initialDomain}` : 'New Domain Rule';
				matchingCriteria = { senderDomain: [initialDomain ?? ''] };
				break;
			case 'subject':
				name = 'New Subject Rule';
				matchingCriteria = { subjectContains: [''] };
				break;
			case 'sender':
				name = initialSender ? `Rule for ${initialSender}` : 'New Sender Rule';
				matchingCriteria = { isFrom: [initialSender ?? ''] };
				break;
		}
	}

	function handleCriteriaChange(e: CustomEvent<RuleMatchingCriteria>) {
		matchingCriteria = e.detail;
	}

	function toggleTag(tag: OverlayTag) {
		if (selectedTags.includes(tag)) {
			selectedTags = selectedTags.filter((t) => t !== tag);
		} else {
			selectedTags = [...selectedTags, tag];
		}
	}

	function validate(): boolean {
		errors = {};

		if (!name.trim()) {
			errors.name = 'Rule name is required';
		}

		const hasCriteria = !!(
			matchingCriteria.senderDomain?.some((v) => v.trim()) ||
			matchingCriteria.senderContains?.some((v) => v.trim()) ||
			matchingCriteria.isFrom?.some((v) => v.trim()) ||
			matchingCriteria.subjectContains?.some((v) => v.trim()) ||
			matchingCriteria.bodyContains?.some((v) => v.trim()) ||
			matchingCriteria.hasAttachment !== undefined
		);

		if (!hasCriteria) {
			errors.criteria = 'At least one matching criteria is required';
		}

		return Object.keys(errors).length === 0;
	}

	function handleClose() {
		if (!isSaving) {
			dispatch('close');
		}
	}

	function handleSave() {
		if (!validate() || isSaving) return;

		// Parse exceptions
		const parsedExceptions: RuleExceptions = {};
		if (excludeSendersText.trim()) {
			parsedExceptions.excludeSenders = excludeSendersText
				.split('\n')
				.map((s) => s.trim())
				.filter(Boolean);
		}

		const ruleInput: RuleInput = {
			name: name.trim(),
			description: description.trim() || undefined,
			matchingCriteria,
			destination: {
				...destination,
				tags: selectedTags.length > 0 ? selectedTags : undefined
			},
			exceptions: Object.keys(parsedExceptions).length > 0 ? parsedExceptions : undefined,
			isActive
		};

		dispatch('save', ruleInput);
	}

	// Expanded sections
	let expandedSections: Set<string> = new Set(['basic', 'criteria', 'destination']);

	function toggleSection(section: string) {
		if (expandedSections.has(section)) {
			expandedSections.delete(section);
		} else {
			expandedSections.add(section);
		}
		expandedSections = expandedSections;
	}
</script>

<Modal {open} title={rule ? 'Edit Rule' : 'Create Rule'} on:close={handleClose}>
	<div class="space-y-6 max-h-[60vh] overflow-y-auto pr-2">
		<!-- Basic Info Section -->
		<section>
			<button
				type="button"
				on:click={() => toggleSection('basic')}
				class="w-full flex items-center justify-between py-2 text-left"
			>
				<h3 class="text-sm font-semibold text-text-primary">Basic Info</h3>
				<svg
					class="w-4 h-4 text-text-muted transition-transform
						   {expandedSections.has('basic') ? 'rotate-180' : ''}"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M19 9l-7 7-7-7"
					/>
				</svg>
			</button>

			{#if expandedSections.has('basic')}
				<div class="space-y-4 mt-2">
					<!-- Name -->
					<div>
						<label for="rule-name" class="block text-sm font-medium text-text-secondary mb-1">
							Rule Name <span class="text-accent-red">*</span>
						</label>
						<input
							id="rule-name"
							type="text"
							bind:value={name}
							placeholder="e.g., Newsletter from Example.com"
							class="w-full px-3 py-2 border rounded-lg text-text-primary
								   placeholder:text-text-muted focus:outline-none focus:ring-2
								   {errors.name
								? 'border-accent-red focus:ring-accent-red/20'
								: 'border-bg-tertiary focus:border-accent-blue focus:ring-accent-blue/20'}"
						/>
						{#if errors.name}
							<p class="text-xs text-accent-red mt-1">{errors.name}</p>
						{/if}
					</div>

					<!-- Description -->
					<div>
						<label for="rule-desc" class="block text-sm font-medium text-text-secondary mb-1">
							Description <span class="text-text-muted">(optional)</span>
						</label>
						<input
							id="rule-desc"
							type="text"
							bind:value={description}
							placeholder="A short description of what this rule does"
							class="w-full px-3 py-2 border border-bg-tertiary rounded-lg
								   text-text-primary placeholder:text-text-muted
								   focus:outline-none focus:border-accent-blue focus:ring-2 focus:ring-accent-blue/20"
						/>
					</div>

					<!-- Active toggle -->
					<label class="flex items-center gap-3 cursor-pointer">
						<input
							type="checkbox"
							bind:checked={isActive}
							class="w-4 h-4 text-accent-blue rounded border-bg-tertiary
								   focus:ring-accent-blue focus:ring-offset-0"
						/>
						<span class="text-sm text-text-secondary">Rule is active</span>
					</label>
				</div>
			{/if}
		</section>

		<hr class="border-bg-tertiary" />

		<!-- Criteria Section -->
		<section>
			<RuleCriteriaBuilder criteria={matchingCriteria} on:change={handleCriteriaChange} />
			{#if errors.criteria}
				<p class="text-xs text-accent-red mt-2">{errors.criteria}</p>
			{/if}
		</section>

		<hr class="border-bg-tertiary" />

		<!-- Destination Section -->
		<section>
			<button
				type="button"
				on:click={() => toggleSection('destination')}
				class="w-full flex items-center justify-between py-2 text-left"
			>
				<h3 class="text-sm font-semibold text-text-primary">Destination</h3>
				<svg
					class="w-4 h-4 text-text-muted transition-transform
						   {expandedSections.has('destination') ? 'rotate-180' : ''}"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M19 9l-7 7-7-7"
					/>
				</svg>
			</button>

			{#if expandedSections.has('destination')}
				<div class="space-y-4 mt-2">
					<!-- Bucket -->
					<div>
						<label for="dest-bucket" class="block text-sm font-medium text-text-secondary mb-1">
							Bucket
						</label>
						<select
							id="dest-bucket"
							bind:value={destination.bucket}
							class="w-full px-3 py-2 border border-bg-tertiary dark:border-dark-border rounded-lg
								   text-text-primary bg-white dark:bg-dark-surface-tertiary
								   focus:outline-none focus:border-accent-blue focus:ring-2 focus:ring-accent-blue/20"
						>
							{#each bucketOptions as bucket}
								<option value={bucket.id}>{bucket.label}</option>
							{/each}
						</select>
					</div>

					<!-- Overlay Tags -->
					<div>
						<div class="block text-sm font-medium text-text-secondary mb-2" id="overlay-tags-label">
							Overlay Tags <span class="text-text-muted">(optional)</span>
						</div>
						<div class="flex flex-wrap gap-2" role="group" aria-labelledby="overlay-tags-label">
							{#each tagOptions as tag}
								<button
									type="button"
									on:click={() => toggleTag(tag.id)}
									class="px-3 py-1.5 text-sm rounded-lg border transition-all
										   {selectedTags.includes(tag.id)
										? `${tag.color} text-white border-transparent`
										: 'bg-white dark:bg-dark-surface-secondary text-text-secondary border-bg-tertiary dark:border-dark-border hover:border-text-muted'}"
								>
									{tag.label}
								</button>
							{/each}
						</div>
					</div>

					<!-- Mark as read -->
					<label class="flex items-center gap-3 cursor-pointer">
						<input
							type="checkbox"
							bind:checked={destination.markAsRead}
							class="w-4 h-4 text-accent-blue rounded border-bg-tertiary
								   focus:ring-accent-blue focus:ring-offset-0"
						/>
						<span class="text-sm text-text-secondary">Mark matching emails as read</span>
					</label>
				</div>
			{/if}
		</section>

		<hr class="border-bg-tertiary" />

		<!-- Exceptions Section -->
		<section>
			<button
				type="button"
				on:click={() => toggleSection('exceptions')}
				class="w-full flex items-center justify-between py-2 text-left"
			>
				<h3 class="text-sm font-semibold text-text-primary flex items-center gap-2">
					Exceptions
					<span class="text-xs font-normal text-text-muted">(optional)</span>
				</h3>
				<svg
					class="w-4 h-4 text-text-muted transition-transform
						   {expandedSections.has('exceptions') ? 'rotate-180' : ''}"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M19 9l-7 7-7-7"
					/>
				</svg>
			</button>

			{#if expandedSections.has('exceptions')}
				<div class="space-y-4 mt-2">
					<div>
						<label for="exclude-senders" class="block text-sm font-medium text-text-secondary mb-1">
							Exclude Senders
						</label>
						<textarea
							id="exclude-senders"
							bind:value={excludeSendersText}
							placeholder="Enter email addresses to exclude (one per line)"
							rows="3"
							class="w-full px-3 py-2 border border-bg-tertiary rounded-lg
								   text-text-primary placeholder:text-text-muted text-sm
								   focus:outline-none focus:border-accent-blue focus:ring-2 focus:ring-accent-blue/20
								   resize-none"
						/>
						<p class="text-xs text-text-muted mt-1">
							Emails from these addresses won't match this rule.
						</p>
					</div>
				</div>
			{/if}
		</section>

		<hr class="border-bg-tertiary" />

		<!-- Preview Section -->
		<section>
			<RulePreview criteria={matchingCriteria} />
		</section>
	</div>

	<svelte:fragment slot="footer">
		<button
			on:click={handleClose}
			disabled={isSaving}
			class="px-4 py-2 text-text-secondary hover:text-text-primary
				   hover:bg-bg-secondary rounded-lg transition-colors
				   disabled:opacity-50 disabled:cursor-not-allowed"
		>
			Cancel
		</button>
		<button
			on:click={handleSave}
			disabled={isSaving}
			class="px-4 py-2 bg-accent-blue text-white font-medium rounded-lg
				   hover:bg-accent-blue/90 transition-colors
				   disabled:opacity-50 disabled:cursor-not-allowed
				   flex items-center gap-2"
		>
			{#if isSaving}
				<svg class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
					<circle
						class="opacity-25"
						cx="12"
						cy="12"
						r="10"
						stroke="currentColor"
						stroke-width="4"
					/>
					<path
						class="opacity-75"
						fill="currentColor"
						d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
					/>
				</svg>
				Saving...
			{:else}
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M5 13l4 4L19 7"
					/>
				</svg>
				{rule ? 'Save Changes' : 'Create Rule'}
			{/if}
		</button>
	</svelte:fragment>
</Modal>
