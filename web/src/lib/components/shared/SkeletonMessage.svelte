<script lang="ts">
	/**
	 * Skeleton for message detail view.
	 */

	import Skeleton from './Skeleton.svelte';
</script>

<div class="skeleton-message p-6" aria-busy="true" aria-label="Loading message...">
	<!-- Header -->
	<div class="flex items-start gap-4 mb-6">
		<Skeleton variant="avatar" width="48px" height="48px" />
		<div class="flex-1">
			<div class="flex items-center gap-3 mb-1">
				<Skeleton variant="text" width="200px" height="20px" />
				<Skeleton variant="rect" width="80px" height="22px" rounded="full" />
			</div>
			<Skeleton variant="text" width="300px" height="14px" />
			<div class="mt-1">
				<Skeleton variant="text" width="150px" height="12px" />
			</div>
		</div>
		<div class="flex gap-2">
			<Skeleton variant="button" width="36px" height="36px" rounded="md" />
			<Skeleton variant="button" width="36px" height="36px" rounded="md" />
			<Skeleton variant="button" width="36px" height="36px" rounded="md" />
		</div>
	</div>

	<!-- Subject -->
	<div class="mb-4">
		<Skeleton variant="text" width="70%" height="28px" />
	</div>

	<!-- Meta info -->
	<div class="flex items-center gap-4 mb-6 pb-4 border-b border-bg-tertiary">
		<Skeleton variant="text" width="100px" height="14px" />
		<Skeleton variant="text" width="150px" height="14px" />
		<Skeleton variant="text" width="120px" height="14px" />
	</div>

	<!-- Body -->
	<div class="space-y-4">
		<Skeleton variant="text" lines={3} />
		<div class="py-2" />
		<Skeleton variant="text" lines={4} />
		<div class="py-2" />
		<Skeleton variant="text" lines={2} />
	</div>

	<!-- Attachments -->
	<div class="mt-6 pt-4 border-t border-bg-tertiary">
		<Skeleton variant="text" width="100px" height="16px" />
		<div class="mt-3 flex gap-3">
			<Skeleton variant="rect" width="150px" height="60px" rounded="md" />
			<Skeleton variant="rect" width="150px" height="60px" rounded="md" />
		</div>
	</div>
</div>
