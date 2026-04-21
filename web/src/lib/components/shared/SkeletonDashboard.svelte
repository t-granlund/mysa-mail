<script lang="ts">
	/**
	 * Skeleton for dashboard widgets.
	 */

	import Skeleton from './Skeleton.svelte';
</script>

<div class="skeleton-dashboard grid gap-6 p-6" aria-busy="true" aria-label="Loading dashboard...">
	<!-- Greeting skeleton -->
	<div class="mb-4">
		<Skeleton variant="text" width="250px" height="32px" />
		<div class="mt-2">
			<Skeleton variant="text" width="400px" height="18px" />
		</div>
	</div>

	<!-- Stats cards -->
	<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
		{#each Array(4) as _, i (i)}
			<div class="bg-bg-secondary rounded-lg p-4 border border-bg-tertiary">
				<div class="flex items-center justify-between mb-3">
					<Skeleton variant="text" width="80px" height="14px" />
					<Skeleton variant="circle" width="24px" height="24px" />
				</div>
				<Skeleton variant="text" width="60px" height="28px" />
				<div class="mt-2">
					<Skeleton variant="text" width="100px" height="12px" />
				</div>
			</div>
		{/each}
	</div>

	<!-- Main content area -->
	<div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
		<!-- Urgent/Waiting widget -->
		<div class="lg:col-span-2">
			<div class="bg-bg-secondary rounded-lg border border-bg-tertiary">
				<div class="p-4 border-b border-bg-tertiary">
					<Skeleton variant="text" width="150px" height="20px" />
				</div>
				<div class="p-4 space-y-3">
					{#each Array(3) as _, i (i)}
						<div class="flex items-center gap-3">
							<Skeleton variant="avatar" width="36px" height="36px" />
							<div class="flex-1">
								<Skeleton variant="text" width="60%" />
								<div class="mt-1">
									<Skeleton variant="text" width="40%" height="12px" />
								</div>
							</div>
							<Skeleton variant="button" width="50px" />
						</div>
					{/each}
				</div>
			</div>
		</div>

		<!-- Quick actions widget -->
		<div class="bg-bg-secondary rounded-lg border border-bg-tertiary">
			<div class="p-4 border-b border-bg-tertiary">
				<Skeleton variant="text" width="120px" height="20px" />
			</div>
			<div class="p-4 space-y-2">
				{#each Array(4) as _, i (i)}
					<Skeleton variant="button" width="100%" height="40px" />
				{/each}
			</div>
		</div>
	</div>

	<!-- Bucket summary -->
	<div>
		<div class="mb-4">
			<Skeleton variant="text" width="150px" height="20px" />
		</div>
		<div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
			{#each Array(6) as _, i (i)}
				<div class="bg-bg-secondary rounded-lg p-3 border border-bg-tertiary">
					<Skeleton variant="circle" width="32px" height="32px" />
					<div class="mt-2">
						<Skeleton variant="text" width="60px" height="14px" />
					</div>
					<div class="mt-1">
						<Skeleton variant="text" width="30px" height="20px" />
					</div>
				</div>
			{/each}
		</div>
	</div>
</div>
