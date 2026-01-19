<script lang="ts">
	import { goto } from '$app/navigation';
	import { Card, Badge, Button, Icon, Tabs } from '$lib/components/ui';
	import { toast } from '$lib/stores/toasts';
	import { isAuthenticated } from '$lib/stores';
	import { isDemoMode } from '$lib/api/client';
	import { DemoModeBanner } from '$lib/components/error';
	import {
		demoAutomationsNeedsReview,
		demoAutomationsLowPriority,
		demoAutomationStats
	} from '$lib/api/demoData';
	import { archiveMessage } from '$lib/api/endpoints/messages';
	import { formatRelativeTime } from '$lib/utils';
	import type { ClassifiedMessage } from '$lib/types/api';
	import type { AutomationsPageData } from './+page';
	import { hasAlertKeywords } from './+page';

	export let data: AutomationsPageData;

	// Demo mode detection
	$: shouldUseDemoData = $isDemoMode || !$isAuthenticated;

	// Use demo data when in demo mode or if API returned empty data
	$: needsReviewMessages = shouldUseDemoData
		? demoAutomationsNeedsReview
		: data.needsReviewMessages;
	$: lowPriorityMessages = shouldUseDemoData
		? demoAutomationsLowPriority
		: data.lowPriorityMessages;
	$: stats = shouldUseDemoData ? demoAutomationStats : data.stats;

	// Tab configuration
	type TabId = 'needs_review' | 'low_priority';
	let activeTab: TabId = 'needs_review';

	$: tabs = [
		{
			id: 'needs_review',
			label: 'Needs Review',
			badge: needsReviewMessages.length,
			icon: '⚠️'
		},
		{
			id: 'low_priority',
			label: 'Low Priority',
			badge: lowPriorityMessages.length,
			icon: '✓'
		}
	];

	// Get messages for current tab
	$: currentMessages = activeTab === 'needs_review'
		? needsReviewMessages
		: lowPriorityMessages;

	// Stats display helpers
	function formatTimeSaved(minutes: number): string {
		if (minutes < 60) return `${minutes} min`;
		const hours = Math.floor(minutes / 60);
		const remainingMins = minutes % 60;
		return remainingMins > 0 ? `${hours}h ${remainingMins}m` : `${hours}h`;
	}

	// Avatar helpers
	function getInitials(name: string): string {
		return name
			.split(' ')
			.map(n => n[0])
			.slice(0, 2)
			.join('')
			.toUpperCase();
	}

	function getAvatarColor(email: string): string {
		const colors = [
			'bg-bucket-automations',
			'bg-accent-blue',
			'bg-accent-green',
			'bg-accent-amber',
			'bg-bucket-httBrands',
			'bg-bucket-frenchies'
		];
		let hash = 0;
		for (let i = 0; i < email.length; i++) {
			hash = email.charCodeAt(i) + ((hash << 5) - hash);
		}
		return colors[Math.abs(hash) % colors.length];
	}

	// Truncate subject for display
	function truncateSubject(subject: string, maxLength = 60): string {
		if (!subject) return '(No subject)';
		return subject.length > maxLength
			? subject.slice(0, maxLength) + '...'
			: subject;
	}

	// Action handlers
	function handleView(message: ClassifiedMessage) {
		goto(`/messages/${message.id}`);
	}

	async function handleArchive(message: ClassifiedMessage) {
		// In demo mode, just show a toast
		if (shouldUseDemoData) {
			toast.info('Demo mode', {
				description: 'Archive is disabled in demo mode'
			});
			return;
		}

		try {
			await archiveMessage(message.id);

			// Remove from local data
			if (activeTab === 'needs_review') {
				data.needsReviewMessages = data.needsReviewMessages.filter(m => m.id !== message.id);
			} else {
				data.lowPriorityMessages = data.lowPriorityMessages.filter(m => m.id !== message.id);
			}
			data.stats.totalAutomated--;

			toast.success('Email archived', {
				description: 'The email has been moved to archive'
			});
		} catch (error) {
			console.error('Failed to archive:', error);
			toast.error('Failed to archive email');
		}
	}

	function handleCreateRule(message: ClassifiedMessage) {
		// Navigate to rules page with pre-filled data
		const sender = message.from?.emailAddress?.address || '';
		toast.info('Rule creation coming soon!', {
			description: `Would create rule for: ${sender}`
		});
		// TODO: goto(`/rules/new?sender=${encodeURIComponent(sender)}`);
	}

	function handleTabChange(event: CustomEvent<string>) {
		activeTab = event.detail as TabId;
	}
</script>

<svelte:head>
	<title>Automations | Mysa Mail</title>
</svelte:head>

<!-- Demo Mode Banner -->
{#if shouldUseDemoData}
	<DemoModeBanner />
{/if}

<div class="p-6 space-y-6">
	<!-- Page Header -->
	<div class="flex items-center justify-between">
		<div>
			<h1 class="text-2xl font-bold text-text-primary dark:text-dark-text-primary">
				Automations
			</h1>
			<p class="text-text-secondary dark:text-dark-text-secondary mt-1">
				Auto-routed emails and system notifications. Review alerts or let routine messages flow.
			</p>
		</div>
		<div class="text-bucket-automations">
			<Icon name="Bot" size={48} />
		</div>
	</div>

	<!-- Error State -->
	{#if data.error}
		<Card class="border-accent-red/30 bg-accent-red/5">
			<div class="flex items-center gap-3 p-4">
				<Icon name="AlertCircle" size={20} class="text-accent-red" />
				<p class="text-text-primary dark:text-dark-text-primary">{data.error}</p>
			</div>
		</Card>
	{/if}

	<!-- Stats Cards -->
	<div class="grid grid-cols-1 md:grid-cols-3 gap-4">
		<!-- Total Automated -->
		<Card>
			<div class="p-4">
				<div class="flex items-center justify-between">
					<div>
						<p class="text-sm text-text-secondary dark:text-dark-text-secondary">
							Total Automated
						</p>
						<p class="text-2xl font-bold text-text-primary dark:text-dark-text-primary mt-1">
							{stats.totalAutomated}
						</p>
					</div>
					<div class="w-10 h-10 rounded-full bg-bucket-automations/10 flex items-center justify-center">
						<Icon name="Mail" size={20} class="text-bucket-automations" />
					</div>
				</div>
				<p class="text-xs text-text-muted dark:text-dark-text-muted mt-2">
					Emails auto-processed
				</p>
			</div>
		</Card>

		<!-- Routed Today -->
		<Card>
			<div class="p-4">
				<div class="flex items-center justify-between">
					<div>
						<p class="text-sm text-text-secondary dark:text-dark-text-secondary">
							Routed Today
						</p>
						<p class="text-2xl font-bold text-text-primary dark:text-dark-text-primary mt-1">
							{stats.routedToday}
						</p>
					</div>
					<div class="w-10 h-10 rounded-full bg-accent-green/10 flex items-center justify-center">
						<Icon name="ArrowRightCircle" size={20} class="text-accent-green" />
					</div>
				</div>
				<p class="text-xs text-text-muted dark:text-dark-text-muted mt-2">
					Auto-sorted in last 24h
				</p>
			</div>
		</Card>

		<!-- Time Saved -->
		<Card>
			<div class="p-4">
				<div class="flex items-center justify-between">
					<div>
						<p class="text-sm text-text-secondary dark:text-dark-text-secondary">
							Time Saved
						</p>
						<p class="text-2xl font-bold text-text-primary dark:text-dark-text-primary mt-1">
							{formatTimeSaved(stats.timeSavedMinutes)}
						</p>
					</div>
					<div class="w-10 h-10 rounded-full bg-accent-amber/10 flex items-center justify-center">
						<Icon name="Clock" size={20} class="text-accent-amber" />
					</div>
				</div>
				<p class="text-xs text-text-muted dark:text-dark-text-muted mt-2">
					Estimated @ 30s per email
				</p>
			</div>
		</Card>
	</div>

	<!-- Tabs & Email List -->
	<Tabs {tabs} {activeTab} on:change={handleTabChange}>
		<!-- Tab Content -->
		{#if currentMessages.length === 0}
			<!-- Empty States -->
			<Card>
				<div class="text-center py-12">
					{#if activeTab === 'needs_review'}
						<div class="text-accent-green mb-4">
							<Icon name="CheckCircle" size={48} />
						</div>
						<h3 class="text-lg font-semibold text-text-primary dark:text-dark-text-primary mb-2">
							All clear!
						</h3>
						<p class="text-text-secondary dark:text-dark-text-secondary">
							No automated emails need your attention.
						</p>
					{:else}
						<div class="text-text-muted dark:text-dark-text-muted mb-4">
							<Icon name="Inbox" size={48} />
						</div>
						<h3 class="text-lg font-semibold text-text-primary dark:text-dark-text-primary mb-2">
							No low-priority automations
						</h3>
						<p class="text-text-secondary dark:text-dark-text-secondary">
							Routine notifications will appear here when auto-routed.
						</p>
					{/if}
				</div>
			</Card>
		{:else}
			<!-- Email List -->
			<Card class="overflow-hidden">
				<div class="divide-y divide-bg-tertiary dark:divide-dark-border">
					{#each currentMessages as message (message.id)}
						{@const sender = message.from?.emailAddress?.name || message.from?.emailAddress?.address || 'Unknown'}
						{@const senderEmail = message.from?.emailAddress?.address || ''}
						{@const initials = getInitials(sender)}
						{@const avatarColor = getAvatarColor(senderEmail)}
						{@const timeAgo = formatRelativeTime(new Date(message.receivedDateTime))}
						{@const showAlert = hasAlertKeywords(message)}
						{@const isUnread = !message.isRead}

						<div
							class="group flex items-center gap-3 md:gap-4 px-4 py-3 transition-colors
								   hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary cursor-pointer
								   {isUnread ? 'bg-white dark:bg-dark-surface-secondary' : 'bg-bg-secondary/30 dark:bg-dark-surface/50'}"
							role="button"
							tabindex="0"
							on:click={() => handleView(message)}
							on:keydown={(e) => e.key === 'Enter' && handleView(message)}
						>
							<!-- Unread Indicator -->
							{#if isUnread}
								<div class="w-2 h-2 rounded-full bg-bucket-automations flex-shrink-0" />
							{:else}
								<div class="w-2 flex-shrink-0" />
							{/if}

							<!-- Avatar -->
							<div
								class="w-10 h-10 rounded-full {avatarColor} flex items-center justify-center text-white text-sm font-medium flex-shrink-0"
							>
								{initials}
							</div>

							<!-- Content -->
							<div class="flex-1 min-w-0">
								<div class="flex items-center gap-2 mb-0.5">
									<span class="font-medium text-text-primary dark:text-dark-text-primary truncate {isUnread ? 'font-semibold' : ''}">
										{sender}
									</span>
									{#if senderEmail && senderEmail !== sender}
										<span class="text-xs text-text-muted dark:text-dark-text-muted truncate hidden sm:inline">
											&lt;{senderEmail}&gt;
										</span>
									{/if}
									{#if showAlert}
										<Badge variant="urgent" size="sm">
											<Icon name="AlertTriangle" size={12} class="mr-1" />
											Alert
										</Badge>
									{/if}
								</div>
								<p class="text-sm text-text-primary dark:text-dark-text-primary truncate {isUnread ? 'font-medium' : ''}">
									{truncateSubject(message.subject)}
								</p>
								<p class="text-sm text-text-muted dark:text-dark-text-muted truncate">
									{message.bodyPreview || ''}
								</p>
							</div>

							<!-- Time & Actions -->
							<div class="flex items-center gap-2 flex-shrink-0">
								<span class="text-xs text-text-muted dark:text-dark-text-muted whitespace-nowrap">
									{timeAgo}
								</span>

								<!-- Quick Actions (visible on hover) -->
								<div class="hidden md:flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
									<button
										type="button"
										on:click|stopPropagation={() => handleView(message)}
										class="p-1.5 min-w-[44px] min-h-[44px] flex items-center justify-center rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary transition-colors"
										title="View email"
										aria-label="View email: {message.subject}"
									>
										<Icon name="Eye" size={16} />
									</button>
									<button
										type="button"
										on:click|stopPropagation={() => handleArchive(message)}
										class="p-1.5 min-w-[44px] min-h-[44px] flex items-center justify-center rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary transition-colors"
										title="Archive"
										aria-label="Archive email: {message.subject}"
									>
										<Icon name="Archive" size={16} />
									</button>
									<button
										type="button"
										on:click|stopPropagation={() => handleCreateRule(message)}
										class="p-1.5 min-w-[44px] min-h-[44px] flex items-center justify-center rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary transition-colors"
										title="Create rule"
										aria-label="Create rule for {sender}"
									>
										<Icon name="Wand2" size={16} />
									</button>
								</div>
							</div>
						</div>
					{/each}
				</div>
			</Card>
		{/if}
	</Tabs>

	<!-- Keyboard hints -->
	<div class="flex items-center justify-center gap-4 text-xs text-text-muted dark:text-dark-text-muted">
		<span>
			<kbd class="px-1.5 py-0.5 bg-white dark:bg-dark-surface-tertiary rounded border border-bg-tertiary dark:border-dark-border font-mono">Enter</kbd>
			view
		</span>
		<span>
			<kbd class="px-1.5 py-0.5 bg-white dark:bg-dark-surface-tertiary rounded border border-bg-tertiary dark:border-dark-border font-mono">e</kbd>
			archive
		</span>
	</div>
</div>
