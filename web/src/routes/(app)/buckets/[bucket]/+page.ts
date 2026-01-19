// Bucket Page Load Function
import type { PageLoad } from './$types';
import type { StorageBucket } from '$lib/types/api';

/** Map URL slugs to backend bucket IDs */
const slugToBucket: Record<string, StorageBucket> = {
	'htt-brands': 'htt_brands',
	'frenchies': 'frenchies',
	'lash-lounge': 'the_lash_lounge',
	'bishops': 'bishops',
	'subscriptions': 'subscriptions_review',
	'subscriptions-kept': 'subscriptions_kept',
	'automations': 'automations_needs_review',
	'automations-low': 'automations_low_priority',
	'receipts': 'receipts_invoices',
	'reference': 'reference',
	'archive': 'archive'
};

/** Bucket display configuration */
interface BucketConfig {
	name: string;
	icon: string;
	color: string;
	description: string;
}

const bucketConfig: Record<StorageBucket, BucketConfig> = {
	htt_brands: {
		name: 'HTT Brands',
		icon: 'Building2',
		color: 'bg-bucket-httBrands',
		description: 'Emails from HTT Brands partnerships and communications'
	},
	frenchies: {
		name: 'Frenchies',
		icon: 'Store',
		color: 'bg-bucket-frenchies',
		description: 'French bulldog business communications'
	},
	the_lash_lounge: {
		name: 'Lash Lounge',
		icon: 'Eye',
		color: 'bg-bucket-lashLounge',
		description: 'Lash Lounge franchise operations'
	},
	bishops: {
		name: 'Bishops',
		icon: 'Scissors',
		color: 'bg-bucket-bishops',
		description: 'Bishops barbershop updates'
	},
	subscriptions_review: {
		name: 'Subscriptions',
		icon: 'Newspaper',
		color: 'bg-accent-blue',
		description: 'Newsletters and subscriptions for review'
	},
	subscriptions_kept: {
		name: 'Kept Subscriptions',
		icon: 'Newspaper',
		color: 'bg-accent-green',
		description: 'Newsletters you chose to keep'
	},
	automations_needs_review: {
		name: 'Automations',
		icon: 'Bot',
		color: 'bg-bucket-automations',
		description: 'Automated emails needing attention'
	},
	automations_low_priority: {
		name: 'Low Priority',
		icon: 'Bot',
		color: 'bg-text-muted',
		description: 'Low-priority automated emails'
	},
	receipts_invoices: {
		name: 'Receipts & Invoices',
		icon: 'Receipt',
		color: 'bg-bucket-receipts',
		description: 'Purchase confirmations and invoices'
	},
	reference: {
		name: 'Reference',
		icon: 'BookOpen',
		color: 'bg-text-muted',
		description: 'Emails saved for future reference'
	},
	archive: {
		name: 'Archive',
		icon: 'Package',
		color: 'bg-text-muted',
		description: 'Archived emails'
	}
};

export const load: PageLoad = async ({ params }) => {
	const slug = params.bucket;
	const bucket = slugToBucket[slug];

	if (!bucket) {
		return {
			status: 404,
			error: `Bucket '${slug}' not found`
		};
	}

	const config = bucketConfig[bucket];

	return {
		slug,
		bucket,
		...config
	};
};
