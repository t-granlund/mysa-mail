import type { PageLoad } from './$types';
import { getMessages } from '$lib/api/endpoints/messages';
import type { ClassifiedMessage } from '$lib/types/api';

/** Known merchant display names mapped from email domains */
const merchantNames: Record<string, string> = {
	'amazon.com': 'Amazon',
	'apple.com': 'Apple',
	'google.com': 'Google',
	'paypal.com': 'PayPal',
	'stripe.com': 'Stripe',
	'shopify.com': 'Shopify',
	'uber.com': 'Uber',
	'ubereats.com': 'Uber Eats',
	'doordash.com': 'DoorDash',
	'grubhub.com': 'Grubhub',
	'instacart.com': 'Instacart',
	'walmart.com': 'Walmart',
	'target.com': 'Target',
	'bestbuy.com': 'Best Buy',
	'homedepot.com': 'Home Depot',
	'lowes.com': "Lowe's",
	'costco.com': 'Costco',
	'netflix.com': 'Netflix',
	'spotify.com': 'Spotify',
	'hulu.com': 'Hulu',
	'intuit.com': 'QuickBooks',
	'squareup.com': 'Square',
	'venmo.com': 'Venmo',
	'cashapp.com': 'Cash App',
	'airbnb.com': 'Airbnb',
	'lyft.com': 'Lyft',
	'etsy.com': 'Etsy',
	'ebay.com': 'eBay',
	'aliexpress.com': 'AliExpress',
	'wish.com': 'Wish',
	'steampowered.com': 'Steam',
	'playstation.com': 'PlayStation',
	'xbox.com': 'Xbox',
	'microsoft.com': 'Microsoft',
	'adobe.com': 'Adobe',
	'zoom.us': 'Zoom',
	'dropbox.com': 'Dropbox',
	'github.com': 'GitHub',
	'digitalocean.com': 'DigitalOcean',
	'aws.amazon.com': 'AWS',
	'heroku.com': 'Heroku',
	'vercel.com': 'Vercel',
	'netlify.com': 'Netlify'
};

/** Extract merchant name from email address */
export function extractMerchant(email: string): { name: string; domain: string } {
	const domainMatch = email.match(/@([^@]+)$/);
	const fullDomain = domainMatch ? domainMatch[1].toLowerCase() : email;
	
	// Try to match against known merchants
	for (const [domain, name] of Object.entries(merchantNames)) {
		if (fullDomain.includes(domain)) {
			return { name, domain: fullDomain };
		}
	}
	
	// Fallback: capitalize the domain name
	const baseDomain = fullDomain.split('.')[0];
	const capitalizedName = baseDomain.charAt(0).toUpperCase() + baseDomain.slice(1);
	return { name: capitalizedName, domain: fullDomain };
}

/** Try to extract amount from subject/preview text */
export function extractAmount(text: string): number | null {
	// Match patterns like $123.45, $1,234.56, $12, etc.
	const amountMatch = text.match(/\$([\d,]+\.?\d*)/);
	if (amountMatch) {
		const numStr = amountMatch[1].replace(/,/g, '');
		const amount = parseFloat(numStr);
		if (!isNaN(amount) && amount > 0) {
			return amount;
		}
	}
	return null;
}

/** Parsed receipt data */
export interface ReceiptData {
	message: ClassifiedMessage;
	merchantName: string;
	merchantDomain: string;
	amount: number | null;
}

export interface ReceiptsPageData {
	receipts: ReceiptData[];
	stats: {
		total: number;
		thisMonth: number;
		totalAmount: number;
	};
}

export const load: PageLoad = async (): Promise<ReceiptsPageData> => {
	try {
		const response = await getMessages({
			bucket: 'receipts_invoices',
			sortBy: 'receivedDateTime',
			sortOrder: 'desc',
			pageSize: 100
		});

		// Process messages into receipt data
		const receipts: ReceiptData[] = response.items.map((message) => {
			const senderEmail = message.from?.email ?? '';
			
			// Guard against missing sender info
			if (!senderEmail) {
				return {
					message,
					merchantName: 'Unknown',
					merchantDomain: '',
					amount: null
				};
			}
			
			const merchant = extractMerchant(senderEmail);
			
			// Try to find amount in subject first, then preview
			const amount = extractAmount(message.subject) ?? (message.preview ? extractAmount(message.preview) : null);

			return {
				message,
				merchantName: merchant.name,
				merchantDomain: merchant.domain,
				amount
			};
		});

		// Calculate stats
		const now = new Date();
		const thisMonthStart = new Date(now.getFullYear(), now.getMonth(), 1);
		
		const thisMonthReceipts = receipts.filter((r) => {
			const receivedDate = new Date(r.message.received_at);
			return receivedDate >= thisMonthStart;
		});

		const totalAmount = receipts.reduce((sum, r) => sum + (r.amount ?? 0), 0);

		return {
			receipts,
			stats: {
				total: receipts.length,
				thisMonth: thisMonthReceipts.length,
				totalAmount
			}
		};
	} catch (error) {
		console.error('Failed to load receipts:', error);
		return {
			receipts: [],
			stats: {
				total: 0,
				thisMonth: 0,
				totalAmount: 0
			}
		};
	}
};
