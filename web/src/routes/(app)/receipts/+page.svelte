<script lang="ts">
	import { goto } from '$app/navigation';
	import { Card, Icon } from '$lib/components/ui';
	import { isAuthenticated } from '$lib/stores';
	import { isDemoMode } from '$lib/api/client';
	import { DemoModeBanner } from '$lib/components/error';
	import { demoReceiptMessages, demoReceiptStats } from '$lib/api/demoData';
	import type { ReceiptsPageData, ReceiptData } from './+page';
	import { extractMerchant, extractAmount } from './+page';

	export let data: ReceiptsPageData;

	// Demo mode detection
	$: shouldUseDemoData = $isDemoMode || !$isAuthenticated;

	// Process demo receipts into ReceiptData format
	function processDemoReceipts(): ReceiptData[] {
		return demoReceiptMessages.map((message) => {
			const senderEmail = message.from.emailAddress.address;
			const merchant = extractMerchant(senderEmail);
			const amount = extractAmount(message.subject) ?? extractAmount(message.bodyPreview);
			return {
				message,
				merchantName: merchant.name,
				merchantDomain: merchant.domain,
				amount
			};
		});
	}

	// Use demo data when in demo mode
	$: receipts = shouldUseDemoData ? processDemoReceipts() : data.receipts;
	$: stats = shouldUseDemoData ? demoReceiptStats : data.stats;

	// Filter state
	let searchQuery = '';
	let dateRange: 'week' | 'month' | '3months' | 'all' = 'all';

	// Date range options
	const dateRangeOptions = [
		{ value: 'week', label: 'This week' },
		{ value: 'month', label: 'This month' },
		{ value: '3months', label: 'Last 3 months' },
		{ value: 'all', label: 'All time' }
	] as const;

	// Filter receipts based on search and date range
	$: filteredReceipts = filterReceipts(receipts, searchQuery, dateRange);

	function filterReceipts(
		receipts: ReceiptData[],
		query: string,
		range: typeof dateRange
	): ReceiptData[] {
		let result = receipts;

		// Filter by date range
		if (range !== 'all') {
			const now = new Date();
			let startDate: Date;

			switch (range) {
				case 'week':
					startDate = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
					break;
				case 'month':
					startDate = new Date(now.getFullYear(), now.getMonth(), 1);
					break;
				case '3months':
					startDate = new Date(now.getFullYear(), now.getMonth() - 3, 1);
					break;
				default:
					startDate = new Date(0);
			}

			result = result.filter((r) => new Date(r.message.receivedDateTime) >= startDate);
		}

		// Filter by search query
		if (query.trim()) {
			const q = query.toLowerCase();
			result = result.filter(
				(r) =>
					r.merchantName.toLowerCase().includes(q) ||
					r.message.subject.toLowerCase().includes(q) ||
					r.merchantDomain.toLowerCase().includes(q)
			);
		}

		return result;
	}

	// Format date as "Jan 15, 2024"
	function formatDate(dateStr: string): string {
		const date = new Date(dateStr);
		return date.toLocaleDateString('en-US', {
			month: 'short',
			day: 'numeric',
			year: 'numeric'
		});
	}

	// Format currency
	function formatCurrency(amount: number): string {
		return new Intl.NumberFormat('en-US', {
			style: 'currency',
			currency: 'USD',
			minimumFractionDigits: 0,
			maximumFractionDigits: 2
		}).format(amount);
	}

	// Generate brand color from merchant name (deterministic)
	function getMerchantColor(name: string): string {
		const colors = [
			'bg-accent-green',
			'bg-accent-blue',
			'bg-accent-amber',
			'bg-bucket-httBrands',
			'bg-bucket-frenchies',
			'bg-bucket-lashLounge',
			'bg-accent-red'
		];
		const hash = name.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0);
		return colors[hash % colors.length];
	}

	// Handle view receipt action
	function handleView(receipt: ReceiptData) {
		// Navigate to message view
		goto(`/messages/${receipt.message.id}`);
	}

	// Handle archive action
	function handleArchive(receipt: ReceiptData) {
		if (shouldUseDemoData) {
			// Demo mode - just log
			console.log('Demo mode: Archive receipt:', receipt.message.id);
			return;
		}
		console.log('Archive receipt:', receipt.message.id);
		// TODO: Implement archive functionality
	}
</script>

<svelte:head>
	<title>Receipts & Invoices | Mysa Mail</title>
</svelte:head>

<!-- Demo Mode Banner -->
{#if shouldUseDemoData}
	<DemoModeBanner />
{/if}

<div class="p-6 space-y-6">
	<!-- Page Header -->
	<div class="flex items-center justify-between">
		<div>
			<h1 class="text-2xl font-bold text-text-primary">Receipts & Invoices</h1>
			<p class="text-text-secondary mt-1">Track your purchases and billing</p>
		</div>
		<div class="w-12 h-12 rounded-xl bg-bucket-receipts/10 flex items-center justify-center">
			<Icon name="Receipt" size={28} class="text-bucket-receipts" />
		</div>
	</div>

	<!-- Stats Cards -->
	<div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
		<!-- Total Receipts -->
		<div
			class="bg-white dark:bg-dark-surface-secondary rounded-xl border border-bg-tertiary dark:border-dark-border p-4 shadow-soft dark:shadow-dark-soft"
		>
			<div class="flex items-center gap-3">
				<div class="w-10 h-10 rounded-lg bg-bucket-receipts/10 flex items-center justify-center">
					<Icon name="Receipt" size={22} class="text-bucket-receipts" />
				</div>
				<div>
					<p class="text-2xl font-bold text-text-primary">{stats.total}</p>
					<p class="text-sm text-text-secondary">Total Receipts</p>
				</div>
			</div>
		</div>

		<!-- This Month -->
		<div
			class="bg-white dark:bg-dark-surface-secondary rounded-xl border border-bg-tertiary dark:border-dark-border p-4 shadow-soft dark:shadow-dark-soft"
		>
			<div class="flex items-center gap-3">
				<div class="w-10 h-10 rounded-lg bg-accent-blue/10 flex items-center justify-center">
					<Icon name="Calendar" size={22} class="text-accent-blue" />
				</div>
				<div>
					<p class="text-2xl font-bold text-text-primary">{stats.thisMonth}</p>
					<p class="text-sm text-text-secondary">This Month</p>
				</div>
			</div>
		</div>

		<!-- Total Amount -->
		<div
			class="bg-white dark:bg-dark-surface-secondary rounded-xl border border-bg-tertiary dark:border-dark-border p-4 shadow-soft dark:shadow-dark-soft"
		>
			<div class="flex items-center gap-3">
				<div class="w-10 h-10 rounded-lg bg-accent-amber/10 flex items-center justify-center">
					<Icon name="CreditCard" size={22} class="text-accent-amber" />
				</div>
				<div>
					<p class="text-2xl font-bold text-text-primary">
						{stats.totalAmount > 0 ? formatCurrency(stats.totalAmount) : '—'}
					</p>
					<p class="text-sm text-text-secondary">Total Amount (est.)</p>
				</div>
			</div>
		</div>
	</div>

	<!-- Filter Bar -->
	<div
		class="flex flex-col sm:flex-row gap-3 bg-white dark:bg-dark-surface-secondary rounded-xl border border-bg-tertiary dark:border-dark-border p-4 shadow-soft dark:shadow-dark-soft"
	>
		<!-- Date Range Dropdown -->
		<div class="relative">
			<select
				bind:value={dateRange}
				aria-label="Filter receipts by date range"
				class="appearance-none pl-10 pr-8 py-2 min-h-[44px] rounded-lg border border-bg-tertiary dark:border-dark-border
					   bg-bg-secondary dark:bg-dark-surface text-text-primary
					   focus:outline-none focus:ring-2 focus:ring-bucket-receipts/50 focus:ring-offset-2 focus:border-bucket-receipts
					   cursor-pointer min-w-[160px]"
			>
				{#each dateRangeOptions as option}
					<option value={option.value}>{option.label}</option>
				{/each}
			</select>
			<div class="absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none">
				<Icon name="Calendar" size={18} class="text-text-muted" />
			</div>
			<div class="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none">
				<Icon name="ChevronDown" size={16} class="text-text-muted" />
			</div>
		</div>

		<!-- Search Input -->
		<div class="relative flex-1">
			<input
				type="text"
				bind:value={searchQuery}
				placeholder="Search by merchant or subject..."
				aria-label="Search receipts by merchant or subject"
				class="w-full pl-10 pr-4 py-2 rounded-lg border border-bg-tertiary dark:border-dark-border
					   bg-bg-secondary dark:bg-dark-surface text-text-primary placeholder-text-muted
					   focus:outline-none focus:ring-2 focus:ring-bucket-receipts/30 focus:border-bucket-receipts"
			/>
			<div class="absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none">
				<Icon name="Search" size={18} class="text-text-muted" />
			</div>
			{#if searchQuery}
				<button
					type="button"
					on:click={() => (searchQuery = '')}
					class="absolute right-3 top-1/2 -translate-y-1/2 min-w-[44px] min-h-[44px] flex items-center justify-center
						   text-text-muted hover:text-text-secondary transition-colors
						   focus:outline-none focus:ring-2 focus:ring-bucket-receipts/50 focus:ring-offset-2 rounded-lg"
					aria-label="Clear search"
				>
					<Icon name="X" size={16} />
				</button>
			{/if}
		</div>

		<!-- Results count -->
		<div class="flex items-center text-sm text-text-muted">
			{filteredReceipts.length}
			{filteredReceipts.length === 1 ? 'result' : 'results'}
		</div>
	</div>

	<!-- Receipts Grid -->
	{#if filteredReceipts.length > 0}
		<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
			{#each filteredReceipts as receipt (receipt.message.id)}
				<Card hoverable padding="none">
					<div class="p-4">
						<!-- Header: Merchant Avatar + Info -->
						<div class="flex items-start gap-3">
							<!-- Merchant Avatar -->
							<div
								class="w-10 h-10 rounded-lg flex items-center justify-center text-white font-semibold text-sm shrink-0 {getMerchantColor(
									receipt.merchantName
								)}"
							>
								{receipt.merchantName.charAt(0).toUpperCase()}
							</div>

							<div class="flex-1 min-w-0">
								<!-- Merchant Name -->
								<div class="flex items-center gap-2">
									<h3 class="font-semibold text-text-primary truncate">
										{receipt.merchantName}
									</h3>
									{#if receipt.amount}
										<span
											class="text-sm font-medium text-bucket-receipts bg-bucket-receipts/10 px-2 py-0.5 rounded-full"
										>
											{formatCurrency(receipt.amount)}
										</span>
									{/if}
								</div>

								<!-- Domain -->
								<p class="text-xs text-text-muted">{receipt.merchantDomain}</p>
							</div>
						</div>

						<!-- Subject Line -->
						<div class="mt-3">
							<p
								class="text-sm text-text-secondary line-clamp-2"
								title={receipt.message.subject}
							>
								{receipt.message.subject}
							</p>
						</div>

						<!-- Date + Indicators -->
						<div class="flex items-center justify-between mt-3 text-xs">
							<span class="text-text-muted">
								{formatDate(receipt.message.receivedDateTime)}
							</span>
							<div class="flex items-center gap-2">
								{#if receipt.message.hasAttachments}
									<span
										class="flex items-center gap-1 text-text-muted"
										title="Has attachments"
									>
										<Icon name="Paperclip" size={14} />
									</span>
								{/if}
								{#if !receipt.message.isRead}
									<span
										class="w-2 h-2 rounded-full bg-bucket-receipts"
										title="Unread"
									></span>
								{/if}
							</div>
						</div>

						<!-- Quick Actions -->
						<div class="flex items-center gap-2 mt-4 pt-3 border-t border-bg-tertiary dark:border-dark-border">
							<button
								type="button"
								on:click={() => handleView(receipt)}
								aria-label="View receipt from {receipt.merchantName}"
								class="flex-1 flex items-center justify-center gap-1.5 px-3 py-1.5 min-h-[44px] text-sm font-medium rounded-lg
									   bg-bucket-receipts/10 text-bucket-receipts hover:bg-bucket-receipts/20
									   focus:outline-none focus:ring-2 focus:ring-bucket-receipts/50 focus:ring-offset-2
									   transition-colors"
							>
								<Icon name="Eye" size={16} />
								View
							</button>
							{#if receipt.message.hasAttachments}
								<button
									type="button"
									aria-label="Download attachments from {receipt.merchantName}"
									class="flex items-center justify-center gap-1.5 px-3 py-1.5 min-w-[44px] min-h-[44px] text-sm font-medium rounded-lg
										   bg-bg-secondary dark:bg-dark-surface text-text-secondary hover:bg-bg-tertiary hover:text-text-primary
										   focus:outline-none focus:ring-2 focus:ring-bucket-receipts/50 focus:ring-offset-2
										   transition-colors"
									title="Download attachment"
								>
									<Icon name="Download" size={16} />
								</button>
							{/if}
							<button
								type="button"
								on:click={() => handleArchive(receipt)}
								aria-label="Archive receipt from {receipt.merchantName}"
								class="flex items-center justify-center gap-1.5 px-3 py-1.5 min-w-[44px] min-h-[44px] text-sm font-medium rounded-lg
									   bg-bg-secondary dark:bg-dark-surface text-text-secondary hover:bg-bg-tertiary hover:text-text-primary
									   focus:outline-none focus:ring-2 focus:ring-bucket-receipts/50 focus:ring-offset-2
									   transition-colors"
								title="Archive"
							>
								<Icon name="Archive" size={16} />
							</button>
						</div>
					</div>
				</Card>
			{/each}
		</div>
	{:else}
		<!-- Empty State -->
		<Card>
			<div class="text-center py-12">
				<div class="w-16 h-16 mx-auto mb-4 rounded-xl bg-bucket-receipts/10 flex items-center justify-center">
					<Icon name="Receipt" size={32} class="text-bucket-receipts" />
				</div>
				<h2 class="text-xl font-semibold text-text-primary mb-2">
					{searchQuery || dateRange !== 'all' ? 'No matching receipts' : 'No receipts yet'}
				</h2>
				<p class="text-text-secondary max-w-md mx-auto">
					{#if searchQuery || dateRange !== 'all'}
						Try adjusting your filters or search terms to find what you're looking for.
					{:else}
						Receipts and invoices from your purchases will appear here automatically.
					{/if}
				</p>
				{#if searchQuery || dateRange !== 'all'}
					<button
						type="button"
						on:click={() => {
							searchQuery = '';
							dateRange = 'all';
						}}
						class="mt-4 px-4 py-2 min-h-[44px] text-sm font-medium rounded-lg
							   bg-bucket-receipts/10 text-bucket-receipts hover:bg-bucket-receipts/20
							   focus:outline-none focus:ring-2 focus:ring-bucket-receipts/50 focus:ring-offset-2
							   transition-colors"
					>
						Clear filters
					</button>
				{/if}
			</div>
		</Card>
	{/if}
</div>
