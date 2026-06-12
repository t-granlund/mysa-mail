// Search API Endpoints with Demo Mode Support
import { api, apiWithDemoFallback } from '../client';
import { demoEmails } from '../demoData';
import type {
	SearchQuery,
	SearchResult,
	SearchFacets,
	ClassifiedMessage,
	StorageBucket,
	OverlayTag
} from '$lib/types/api';

// Helper to search demo emails
function searchDemoEmails(
	query: string,
	filters?: {
		bucket?: StorageBucket;
		tags?: OverlayTag[];
		from?: string;
		limit?: number;
	}
): SearchResult {
	const startTime = Date.now();
	const q = query.toLowerCase();

	let results = demoEmails.filter((email) => {
		const matchesQuery =
			!q ||
			email.subject.toLowerCase().includes(q) ||
			(email.preview ?? '').toLowerCase().includes(q) ||
			email.from.email.toLowerCase().includes(q) ||
			(email.from.name ?? '').toLowerCase().includes(q);

		const matchesBucket = !filters?.bucket || email.classification?.bucket === filters.bucket;
		const matchesTags =
			!filters?.tags?.length ||
			filters.tags.some((tag) => email.classification?.overlayTags.includes(tag));
		const matchesFrom =
			!filters?.from || email.from.email.toLowerCase().includes(filters.from.toLowerCase());

		return matchesQuery && matchesBucket && matchesTags && matchesFrom;
	});

	const total = results.length;
	results = results.slice(0, filters?.limit ?? 20);

	return {
		messages: results,
		totalCount: total,
		query: query,
		executionTimeMs: Date.now() - startTime
	};
}

/** Simple text search */
export async function search(query: string, limit?: number): Promise<SearchResult> {
	return apiWithDemoFallback(
		() =>
			api.get('/search', {
				params: {
					q: query,
					limit: limit ?? 20
				}
			}),
		() => searchDemoEmails(query, { limit })
	);
}

/** Advanced search with filters */
export async function advancedSearch(params: SearchQuery): Promise<SearchResult> {
	return apiWithDemoFallback(
		() =>
			api.get('/search/advanced', {
				params: {
					q: params.q,
					bucket: params.bucket,
					tags: params.tags?.join(','),
					from: params.from,
					to: params.to,
					start_date: params.startDate,
					end_date: params.endDate,
					has_attachments: params.hasAttachments,
					is_read: params.isRead,
					limit: params.limit ?? 20,
					offset: params.offset ?? 0
				}
			}),
		() =>
			searchDemoEmails(params.q, {
				bucket: params.bucket,
				tags: params.tags,
				from: params.from,
				limit: params.limit
			})
	);
}

/** Get search facets for filtering */
export async function getSearchFacets(query: string): Promise<SearchFacets> {
	return apiWithDemoFallback(
		() =>
			api.get('/search/facets', {
				params: { q: query }
			}),
		() => {
			// Generate facets from demo data
			const bucketCounts = new Map<StorageBucket, number>();
			const tagCounts = new Map<OverlayTag, number>();
			const senderCounts = new Map<string, number>();

			demoEmails.forEach((email) => {
				const bucket = email.classification?.bucket;
				if (bucket) bucketCounts.set(bucket, (bucketCounts.get(bucket) ?? 0) + 1);

				email.classification?.overlayTags.forEach((tag) => {
					tagCounts.set(tag, (tagCounts.get(tag) ?? 0) + 1);
				});

				const sender = email.from.email;
				senderCounts.set(sender, (senderCounts.get(sender) ?? 0) + 1);
			});

			return {
				buckets: Array.from(bucketCounts.entries()).map(([bucket, count]) => ({ bucket, count })),
				tags: Array.from(tagCounts.entries()).map(([tag, count]) => ({ tag, count })),
				senders: Array.from(senderCounts.entries())
					.map(([email, count]) => ({ email, count }))
					.sort((a, b) => b.count - a.count)
					.slice(0, 10),
				dateRanges: [
					{ label: 'Today', count: 5 },
					{ label: 'This Week', count: 8 },
					{ label: 'This Month', count: 12 },
					{ label: 'Older', count: 3 }
				]
			};
		}
	);
}

/** Search within a specific bucket */
export async function searchInBucket(
	bucket: StorageBucket,
	query: string,
	limit?: number
): Promise<ClassifiedMessage[]> {
	const result = await advancedSearch({
		q: query,
		bucket,
		limit: limit ?? 20
	});
	return result.messages;
}

/** Search by sender */
export async function searchBySender(
	senderEmail: string,
	limit?: number
): Promise<ClassifiedMessage[]> {
	const result = await advancedSearch({
		q: '',
		from: senderEmail,
		limit: limit ?? 20
	});
	return result.messages;
}

/** Search by tag */
export async function searchByTags(
	tags: OverlayTag[],
	limit?: number
): Promise<ClassifiedMessage[]> {
	const result = await advancedSearch({
		q: '',
		tags,
		limit: limit ?? 20
	});
	return result.messages;
}

/** Search by date range */
export async function searchByDateRange(
	startDate: string,
	endDate: string,
	query?: string
): Promise<ClassifiedMessage[]> {
	const result = await advancedSearch({
		q: query ?? '',
		startDate,
		endDate
	});
	return result.messages;
}

/** Get recent searches (if stored) */
export async function getRecentSearches(): Promise<{ query: string; timestamp: string }[]> {
	return apiWithDemoFallback(
		() => api.get('/search/recent'),
		() => [
			{ query: 'HTT brands budget', timestamp: new Date(Date.now() - 3600000).toISOString() },
			{ query: 'franchise application', timestamp: new Date(Date.now() - 86400000).toISOString() },
			{ query: 'invoice', timestamp: new Date(Date.now() - 172800000).toISOString() }
		]
	);
}

/** Get search suggestions/autocomplete */
export async function getSearchSuggestions(
	partialQuery: string
): Promise<{ suggestions: string[] }> {
	return apiWithDemoFallback(
		() =>
			api.get('/search/suggestions', {
				params: { q: partialQuery }
			}),
		() => {
			const q = partialQuery.toLowerCase();
			const suggestions = [
				'Work Primary',
				'Work Brand A',
				'franchise application',
				'marketing budget',
				'supply chain',
				'invoice',
				'receipt',
				'weekly report'
			].filter((s) => s.toLowerCase().includes(q));
			return { suggestions: suggestions.slice(0, 5) };
		}
	);
}
