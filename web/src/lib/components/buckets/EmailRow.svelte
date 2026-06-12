<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { scale } from 'svelte/transition';
	import { Badge, Checkbox, Icon } from '$lib/components/ui';
	import type { ClassifiedMessage, OverlayTag } from '$lib/types/api';
	import { formatRelativeTime } from '$lib/utils';

	export let message: ClassifiedMessage;
	export let selected = false;
	export let checked = false;
	export let showCheckbox = false;
	export let index = 0;

	let showContextMenu = false;
	let contextMenuPos = { x: 0, y: 0 };

	const dispatch = createEventDispatcher<{
		select: { message: ClassifiedMessage; index: number };
		open: { message: ClassifiedMessage };
		archive: { message: ClassifiedMessage };
		markRead: { message: ClassifiedMessage };
		move: { message: ClassifiedMessage };
		check: { message: ClassifiedMessage; checked: boolean };
	}>();

	$: showCheckboxAlways = showCheckbox || checked;

	// Tag display config
	const tagConfig: Partial<
		Record<
			OverlayTag,
			{ label: string; variant: 'urgent' | 'action' | 'fyi' | 'waiting' | 'default' }
		>
	> = {
		urgent: { label: 'Urgent', variant: 'urgent' },
		action_required: { label: 'Action', variant: 'action' },
		waiting_on: { label: 'Waiting', variant: 'waiting' },
		delegate: { label: 'Delegate', variant: 'default' },
		read_later: { label: 'Later', variant: 'fyi' },
		fyi: { label: 'FYI', variant: 'fyi' }
	};

	// Get sender avatar initials
	function getInitials(name: string): string {
		return name
			.split(' ')
			.map((n) => n[0])
			.slice(0, 2)
			.join('')
			.toUpperCase();
	}

	// Generate consistent color from email
	function getAvatarColor(email: string): string {
		const colors = [
			'bg-accent-blue',
			'bg-accent-green',
			'bg-accent-amber',
			'bg-bucket-workPrimary',
			'bg-bucket-work_brand_a',
			'bg-bucket-workBrandB',
			'bg-bucket-work_brand_c'
		];
		let hash = 0;
		for (let i = 0; i < email.length; i++) {
			hash = email.charCodeAt(i) + ((hash << 5) - hash);
		}
		return colors[Math.abs(hash) % colors.length];
	}

	$: sender = message.from?.emailAddress?.name || message.from?.emailAddress?.address || 'Unknown';
	$: senderEmail = message.from?.emailAddress?.address || '';
	$: initials = getInitials(sender);
	$: avatarColor = getAvatarColor(senderEmail);
	$: timeAgo = formatRelativeTime(new Date(message.receivedDateTime));
	$: tags = message.classification?.overlayTags || [];
	$: isUnread = !message.isRead;

	function handleClick() {
		dispatch('select', { message, index });
	}

	function handleDoubleClick() {
		dispatch('open', { message });
	}

	function handleContextMenu(e: MouseEvent) {
		e.preventDefault();
		contextMenuPos = { x: e.clientX, y: e.clientY };
		showContextMenu = true;
	}

	function handleContextAction(action: string) {
		showContextMenu = false;
		switch (action) {
			case 'open':
				dispatch('open', { message });
				break;
			case 'archive':
				dispatch('archive', { message });
				break;
			case 'markRead':
				dispatch('markRead', { message });
				break;
			case 'move':
				dispatch('move', { message });
				break;
		}
	}

	function handleClickOutside() {
		showContextMenu = false;
	}

	function handleCheckChange(e: CustomEvent<boolean>) {
		dispatch('check', { message, checked: e.detail });
	}
</script>

<svelte:window on:click={handleClickOutside} />

<div
	class="group relative flex items-center gap-2 md:gap-3 px-3 md:px-4 py-2.5 md:py-3 min-h-[64px] md:min-h-0
		   border-b border-bg-tertiary dark:border-dark-border cursor-pointer transition-all duration-150
		   touch-manipulation
		   {selected
		? 'bg-accent-blue/10 border-l-[3px] border-l-accent-blue'
		: 'hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary border-l-[3px] border-l-transparent active:bg-bg-secondary dark:active:bg-dark-surface-tertiary'}
		   {checked ? 'bg-accent-blue/5 dark:bg-accent-blue/10' : ''}
		   {isUnread
		? 'bg-white dark:bg-dark-surface-secondary'
		: 'bg-bg-secondary/30 dark:bg-dark-surface/50'}"
	role="option"
	aria-selected={selected}
	data-id={message.id}
	tabindex={selected ? 0 : -1}
	on:click={handleClick}
	on:dblclick={handleDoubleClick}
	on:contextmenu={handleContextMenu}
	on:keydown={(e) => e.key === 'Enter' && handleDoubleClick()}
>
	<!-- Checkbox (on hover or when items checked) -->
	<div
		class="flex-shrink-0 transition-opacity
			   {showCheckboxAlways ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'}"
		on:click|stopPropagation
		on:keydown|stopPropagation
		role="presentation"
	>
		<Checkbox {checked} on:change={handleCheckChange} />
	</div>

	<!-- Unread indicator -->
	{#if isUnread && !showCheckboxAlways}
		<div
			class="absolute left-1 top-1/2 -translate-y-1/2 w-2 h-2 rounded-full bg-accent-blue"
			role="status"
			aria-label="Unread"
		></div>
	{/if}

	<!-- Avatar -->
	<div
		class="w-9 h-9 md:w-10 md:h-10 rounded-full {avatarColor} flex items-center justify-center text-white text-xs md:text-sm font-medium flex-shrink-0"
		aria-hidden="true"
		role="img"
		aria-label="{sender}'s avatar"
	>
		{initials}
	</div>

	<!-- Main content -->
	<div class="flex-1 min-w-0">
		<div class="flex items-center gap-2">
			<!-- Sender -->
			<span class="font-medium text-text-primary truncate {isUnread ? 'font-semibold' : ''}">
				{sender}
			</span>

			<!-- Tags -->
			{#each tags.slice(0, 2) as tag}
				{@const config = tagConfig[tag]}
				{#if config}
					<Badge variant={config.variant} size="sm">{config.label}</Badge>
				{/if}
			{/each}
		</div>

		<!-- Subject -->
		<p
			class="text-sm text-text-primary truncate {isUnread ? 'font-medium' : ''}"
			title={message.subject}
		>
			{message.subject || '(No subject)'}
		</p>

		<!-- Preview -->
		<p class="text-sm text-text-muted truncate">
			{message.bodyPreview || ''}
		</p>
	</div>

	<!-- Metadata column -->
	<div class="flex flex-col items-end gap-1 flex-shrink-0">
		<span class="text-xs text-text-muted">{timeAgo}</span>

		{#if message.hasAttachments}
			<Icon name="Paperclip" size={14} class="text-text-muted" />
		{/if}
	</div>

	<!-- Quick actions on hover (hidden on touch devices) -->
	<div
		class="hidden md:flex items-center gap-1 opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity"
		role="group"
		aria-label="Email actions"
	>
		<button
			on:click|stopPropagation={() => dispatch('archive', { message })}
			class="p-2 rounded-lg text-text-muted dark:text-dark-text-muted hover:text-text-primary dark:hover:text-dark-text-primary hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue transition-colors min-w-[44px] min-h-[44px] flex items-center justify-center"
			aria-label="Archive email"
			type="button"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"
				/>
			</svg>
		</button>
	</div>
</div>

<!-- Context Menu -->
{#if showContextMenu}
	<div
		class="fixed z-50 bg-white dark:bg-dark-surface-secondary border border-bg-tertiary dark:border-dark-border rounded-lg shadow-lg dark:shadow-dark-strong py-1 min-w-[160px]"
		style="left: {contextMenuPos.x}px; top: {contextMenuPos.y}px;"
		transition:scale={{ duration: 100, start: 0.95 }}
	>
		<button
			class="w-full px-3 py-2 text-left text-sm hover:bg-bg-secondary flex items-center gap-2"
			on:click={() => handleContextAction('open')}
		>
			<Icon name="Mail" size={14} class="inline-block" /> Open
		</button>
		<button
			class="w-full px-3 py-2 text-left text-sm hover:bg-bg-secondary flex items-center gap-2"
			on:click={() => handleContextAction('markRead')}
		>
			<span>✓</span> Mark as {isUnread ? 'read' : 'unread'}
		</button>
		<button
			class="w-full px-3 py-2 text-left text-sm hover:bg-bg-secondary flex items-center gap-2"
			on:click={() => handleContextAction('move')}
		>
			<Icon name="FolderInput" size={14} class="inline-block" /> Move to...
		</button>
		<hr class="my-1 border-bg-tertiary" />
		<button
			class="w-full px-3 py-2 text-left text-sm hover:bg-bg-secondary flex items-center gap-2 text-accent-red"
			on:click={() => handleContextAction('archive')}
		>
			<Icon name="Archive" size={14} class="inline-block" /> Archive
		</button>
	</div>
{/if}
