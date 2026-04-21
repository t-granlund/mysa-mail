<script lang="ts">
	/**
	 * Pre-built skeleton patterns for common list layouts.
	 */

	import Skeleton from './Skeleton.svelte';

	export let variant: 'email' | 'triage' | 'group' | 'rule' | 'search' = 'email';
	export let count: number = 5;
</script>

<div class="skeleton-list" aria-busy="true" aria-label="Loading...">
	{#each Array(count) as _, i (i)}
		{#if variant === 'email'}
			<div class="flex items-center gap-3 p-3 border-b border-bg-tertiary">
				<Skeleton variant="avatar" />
				<div class="flex-1 min-w-0">
					<Skeleton variant="text" width="40%" />
					<div class="mt-1">
						<Skeleton variant="text" width="70%" />
					</div>
					<div class="mt-1">
						<Skeleton variant="text" width="50%" height="12px" />
					</div>
				</div>
				<Skeleton variant="text" width="50px" height="12px" />
			</div>
		{:else if variant === 'triage'}
			<div class="flex items-center gap-3 p-4 border-b border-bg-tertiary">
				<Skeleton variant="circle" width="20px" height="20px" />
				<Skeleton variant="avatar" />
				<div class="flex-1 min-w-0">
					<div class="flex items-center gap-2">
						<Skeleton variant="text" width="30%" />
						<Skeleton variant="rect" width="60px" height="20px" rounded="full" />
					</div>
					<div class="mt-1">
						<Skeleton variant="text" width="60%" />
					</div>
				</div>
				<div class="flex gap-2">
					<Skeleton variant="button" width="60px" />
					<Skeleton variant="button" width="60px" />
				</div>
			</div>
		{:else if variant === 'group'}
			<div class="p-4 border-b border-bg-tertiary">
				<div class="flex items-center gap-3 mb-2">
					<div class="flex -space-x-2">
						<Skeleton variant="avatar" width="32px" height="32px" />
						<Skeleton variant="avatar" width="32px" height="32px" />
					</div>
					<Skeleton variant="text" width="40%" />
				</div>
				<Skeleton variant="text" width="80%" />
				<div class="mt-2 flex gap-2">
					<Skeleton variant="rect" width="50px" height="20px" rounded="full" />
					<Skeleton variant="rect" width="70px" height="20px" rounded="full" />
				</div>
			</div>
		{:else if variant === 'rule'}
			<div class="p-4 border border-bg-tertiary rounded-lg mb-3">
				<div class="flex items-center gap-3 mb-3">
					<Skeleton variant="rect" width="36px" height="36px" rounded="md" />
					<div class="flex-1">
						<Skeleton variant="text" width="50%" />
						<div class="mt-1">
							<Skeleton variant="text" width="30%" height="12px" />
						</div>
					</div>
					<Skeleton variant="rect" width="50px" height="24px" rounded="full" />
				</div>
				<Skeleton variant="text" width="90%" />
			</div>
		{:else if variant === 'search'}
			<div class="flex items-start gap-3 p-4 border-b border-bg-tertiary">
				<Skeleton variant="avatar" />
				<div class="flex-1">
					<div class="flex items-center gap-2 mb-1">
						<Skeleton variant="text" width="35%" />
						<Skeleton variant="rect" width="50px" height="18px" rounded="full" />
					</div>
					<Skeleton variant="text" width="70%" height="14px" />
					<div class="mt-2">
						<Skeleton variant="text" lines={2} />
					</div>
				</div>
				<Skeleton variant="text" width="60px" height="12px" />
			</div>
		{/if}
	{/each}
</div>
