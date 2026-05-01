import type { PageLoad } from './$types';
import { getMessages } from '$lib/api/endpoints/messages';
import type { ClassifiedMessage } from '$lib/types/api';
import { extractAmount, extractMerchant } from './utils';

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
			const amount =
				extractAmount(message.subject) ?? (message.preview ? extractAmount(message.preview) : null);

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
