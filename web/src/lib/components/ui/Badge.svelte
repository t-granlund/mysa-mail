<script lang="ts" context="module">
	export type BucketVariant =
		| 'httBrands'
		| 'frenchies'
		| 'lashLounge'
		| 'bishops'
		| 'automations'
		| 'receipts';
	export type StatusVariant = 'urgent' | 'action' | 'fyi' | 'waiting' | 'default';
	export type Variant = BucketVariant | StatusVariant;
</script>

<script lang="ts">
	type Size = 'sm' | 'md' | 'lg';

	export let variant: Variant = 'default';
	export let size: Size = 'md';

	// Bucket colors from our design tokens
	const variantClasses: Record<Variant, string> = {
		// Bucket variants
		httBrands: 'bg-bucket-httBrands/10 text-bucket-httBrands',
		frenchies: 'bg-bucket-frenchies/10 text-bucket-frenchies',
		lashLounge: 'bg-bucket-lashLounge/10 text-bucket-lashLounge',
		bishops: 'bg-bucket-bishops/10 text-bucket-bishops',
		automations: 'bg-bucket-automations/10 text-bucket-automations',
		receipts: 'bg-bucket-receipts/10 text-bucket-receipts',
		// Status variants
		urgent: 'bg-accent-red/10 text-accent-red',
		action: 'bg-accent-amber/10 text-accent-amber',
		fyi: 'bg-accent-blue/10 text-accent-blue',
		waiting: 'bg-nordic-sage/10 text-nordic-sage',
		default: 'bg-bg-tertiary text-text-secondary'
	};

	const sizeClasses: Record<Size, string> = {
		sm: 'px-1.5 py-0.5 text-xs',
		md: 'px-2 py-0.5 text-xs',
		lg: 'px-2.5 py-1 text-sm'
	};

	$: classes = [
		'inline-flex items-center font-medium rounded-full',
		variantClasses[variant],
		sizeClasses[size]
	].join(' ');
</script>

<span class={classes} {...$$restProps}>
	<slot />
</span>
