<script lang="ts">
	import { Icon } from '$lib/components/ui';
	import type { SubscriptionAction } from '$lib/types/api';

	export let action: SubscriptionAction;
	export let size: 'sm' | 'md' = 'md';

	const actionConfig: Record<SubscriptionAction, { label: string; classes: string; icon: string }> =
		{
			unsubscribe: {
				label: 'Unsubscribe',
				classes: 'bg-accent-red/10 text-accent-red border-accent-red/20',
				icon: 'Trash2'
			},
			keep: {
				label: 'Keep',
				classes: 'bg-accent-green/10 text-accent-green border-accent-green/20',
				icon: 'Check'
			},
			review: {
				label: 'Digest',
				classes: 'bg-accent-amber/10 text-accent-amber border-accent-amber/20',
				icon: 'FileText'
			}
		};

	const sizeClasses = {
		sm: 'px-2 py-0.5 text-xs',
		md: 'px-2.5 py-1 text-sm'
	};

	$: config = actionConfig[action];
</script>

<span
	class="inline-flex items-center gap-1.5 font-medium rounded-full border {config.classes} {sizeClasses[
		size
	]}"
	title="AI suggests: {config.label}"
>
	<span class="text-xs" aria-hidden="true">{config.icon}</span>
	<span>Suggest: {config.label}</span>
</span>
