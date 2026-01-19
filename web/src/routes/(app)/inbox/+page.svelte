<script lang="ts">
	import { Card, Icon } from '$lib/components/ui';
</script>

<svelte:head>
	<title>Inbox | Mysa Mail</title>
</svelte:head>

<div class="p-6">
	<Card>
		<div class="text-center py-12">
			<Icon name="Inbox" size={48} class="text-ink-muted mb-4" />
			<h2 class="text-xl font-semibold text-text-primary mb-2">Inbox</h2>
			<p class="text-text-secondary">
				Your email inbox will appear here.
			</p>
		</div>
	</Card>
</div>
