// Cached API Layer for Mysa Mail
// Wraps API endpoints with intelligent caching

import { apiCache, cacheKeys, cacheTTL } from '$lib/utils/cache';
import * as briefApi from './endpoints/brief';
import * as rulesApi from './endpoints/rules';
import * as messagesApi from './endpoints/messages';
import * as groupsApi from './endpoints/groups';
import * as searchApi from './endpoints/search';
import * as subscriptionsApi from './endpoints/subscriptions';
import type {
	DailyBrief,
	BucketSummary,
	StorageBucket,
	ClassifiedMessage,
	Rule,
	RuleInput,
	PaginatedResponse,
	EmailGroup
} from '$lib/types/api';

// ============================================
// Brief API - Cached
// ============================================

export async function getDailyBrief(): Promise<DailyBrief> {
	const cached = apiCache.get(cacheKeys.dailyBrief()) as DailyBrief | undefined;
	if (cached !== undefined) return cached;

	const result = await briefApi.getDailyBrief();
	apiCache.set(cacheKeys.dailyBrief(), result, cacheTTL.dailyBrief);
	return result;
}

export async function getAllBucketSummaries(): Promise<BucketSummary[]> {
	const cached = apiCache.get(cacheKeys.buckets()) as BucketSummary[] | undefined;
	if (cached !== undefined) return cached;

	const result = await briefApi.getAllBucketSummaries();
	apiCache.set(cacheKeys.buckets(), result, cacheTTL.buckets);
	return result;
}

export async function getUrgentMessages(limit?: number): Promise<ClassifiedMessage[]> {
	const cacheKey = `urgent:${limit ?? 10}`;
	const cached = apiCache.get(cacheKey) as ClassifiedMessage[] | undefined;
	if (cached !== undefined) return cached;

	const result = await briefApi.getUrgentMessages(limit);
	apiCache.set(cacheKey, result, cacheTTL.messages);
	return result;
}

export async function getWaitingOnMessages(limit?: number): Promise<ClassifiedMessage[]> {
	const cacheKey = `waiting-on:${limit ?? 10}`;
	const cached = apiCache.get(cacheKey) as ClassifiedMessage[] | undefined;
	if (cached !== undefined) return cached;

	const result = await briefApi.getWaitingOnMessages(limit);
	apiCache.set(cacheKey, result, cacheTTL.messages);
	return result;
}

// Non-cached exports (use original)
export const getBriefForDate = briefApi.getBriefForDate;
export const getBucketSummary = briefApi.getBucketSummary;
export const getActionRequiredMessages = briefApi.getActionRequiredMessages;
export const getUnreadCounts = briefApi.getUnreadCounts;
export const getInsights = briefApi.getInsights;
export const getWeeklySummary = briefApi.getWeeklySummary;

// ============================================
// Rules API - Cached
// ============================================

export async function getRules(params?: Parameters<typeof rulesApi.getRules>[0]): Promise<Rule[]> {
	const cacheKey = `rules:list:${JSON.stringify(params ?? {})}`;
	const cached = apiCache.get(cacheKey) as Rule[] | undefined;
	if (cached !== undefined) return cached;

	const result = await rulesApi.getRules(params);
	apiCache.set(cacheKey, result, cacheTTL.rules);
	return result;
}

export async function getRule(ruleId: string): Promise<Rule> {
	const cached = apiCache.get(cacheKeys.rule(ruleId)) as Rule | undefined;
	if (cached !== undefined) return cached;

	const result = await rulesApi.getRule(ruleId);
	apiCache.set(cacheKeys.rule(ruleId), result, cacheTTL.rules);
	return result;
}

// Mutating operations invalidate cache
export async function createRule(rule: RuleInput): Promise<Rule> {
	const result = await rulesApi.createRule(rule);
	apiCache.invalidate('rules:*');
	return result;
}

export async function updateRule(ruleId: string, rule: Partial<RuleInput>): Promise<Rule> {
	const result = await rulesApi.updateRule(ruleId, rule);
	apiCache.invalidate('rules:*');
	return result;
}

export async function deleteRule(ruleId: string) {
	const result = await rulesApi.deleteRule(ruleId);
	apiCache.invalidate('rules:*');
	return result;
}

export async function toggleRuleActive(ruleId: string, isActive: boolean): Promise<Rule> {
	const result = await rulesApi.toggleRuleActive(ruleId, isActive);
	apiCache.invalidate('rules:*');
	return result;
}

// Non-cached exports (use original)
export const updateRulePriority = rulesApi.updateRulePriority;
export const reorderRules = rulesApi.reorderRules;
export const testRule = rulesApi.testRule;
export const testRuleCriteria = rulesApi.testRuleCriteria;
export const getRuleMatchHistory = rulesApi.getRuleMatchHistory;
export const duplicateRule = rulesApi.duplicateRule;
export const importRules = rulesApi.importRules;
export const exportRules = rulesApi.exportRules;

// ============================================
// Messages API - Cached
// ============================================

export async function getMessages(
	params?: Parameters<typeof messagesApi.getMessages>[0]
): Promise<PaginatedResponse<ClassifiedMessage>> {
	const cacheKey =
		cacheKeys.bucketMessages(params?.bucket ?? 'all', params?.page ?? 1) +
		`:${JSON.stringify(params ?? {})}`;

	const cached = apiCache.get(cacheKey) as PaginatedResponse<ClassifiedMessage> | undefined;
	if (cached !== undefined) return cached;

	const result = await messagesApi.getMessages(params);
	apiCache.set(cacheKey, result, cacheTTL.messages);
	return result;
}

export async function getMessage(messageId: string): Promise<ClassifiedMessage> {
	const cached = apiCache.get(cacheKeys.message(messageId)) as ClassifiedMessage | undefined;
	if (cached !== undefined) return cached;

	const result = await messagesApi.getMessage(messageId);
	apiCache.set(cacheKeys.message(messageId), result, cacheTTL.messages);
	return result;
}

// Mutating operations invalidate cache
export async function markAsRead(messageId: string) {
	const result = await messagesApi.markAsRead(messageId);
	apiCache.delete(cacheKeys.message(messageId));
	return result;
}

export async function moveMessage(
	messageId: string,
	bucket: StorageBucket,
	tags?: Parameters<typeof messagesApi.moveMessage>[2]
) {
	const result = await messagesApi.moveMessage(messageId, bucket, tags);
	apiCache.invalidate('buckets:*');
	apiCache.delete(cacheKeys.message(messageId));
	return result;
}

export async function archiveMessage(messageId: string) {
	const result = await messagesApi.archiveMessage(messageId);
	apiCache.invalidate('buckets:*');
	apiCache.delete(cacheKeys.message(messageId));
	return result;
}

// Non-cached exports
export const getMessageBody = messagesApi.getMessageBody;
export const markAsUnread = messagesApi.markAsUnread;
export const markMultipleAsRead = messagesApi.markMultipleAsRead;
export const moveMultipleMessages = messagesApi.moveMultipleMessages;
export const archiveMultipleMessages = messagesApi.archiveMultipleMessages;
export const updateTags = messagesApi.updateTags;
export const addTag = messagesApi.addTag;
export const removeTag = messagesApi.removeTag;
export const toggleFlag = messagesApi.toggleFlag;
export const getConversation = messagesApi.getConversation;

// ============================================
// Groups API - Cached
// ============================================

export async function getGroups(
	params?: Parameters<typeof groupsApi.getGroups>[0]
): Promise<PaginatedResponse<EmailGroup>> {
	const cacheKey = `groups:list:${JSON.stringify(params ?? {})}`;
	const cached = apiCache.get(cacheKey) as PaginatedResponse<EmailGroup> | undefined;
	if (cached !== undefined) return cached;

	const result = await groupsApi.getGroups(params);
	apiCache.set(cacheKey, result, cacheTTL.groups);
	return result;
}

export async function getGroup(groupId: string): Promise<EmailGroup> {
	const cached = apiCache.get(cacheKeys.group(groupId)) as EmailGroup | undefined;
	if (cached !== undefined) return cached;

	const result = await groupsApi.getGroup(groupId);
	apiCache.set(cacheKeys.group(groupId), result, cacheTTL.groups);
	return result;
}

// Non-cached
export const getGroupMessages = groupsApi.getGroupMessages;
export const getGroupParticipants = groupsApi.getGroupParticipants;
export const getGroupsByParticipant = groupsApi.getGroupsByParticipant;
export const getRecentGroups = groupsApi.getRecentGroups;
export const getGroupStats = groupsApi.getGroupStats;

// ============================================
// Search API - Cached
// ============================================

export async function search(query: string, limit?: number) {
	const cacheKey = cacheKeys.search(query, `limit:${limit ?? 20}`);
	const cached = apiCache.get(cacheKey);
	if (cached !== undefined) return cached;

	const result = await searchApi.search(query, limit);
	apiCache.set(cacheKey, result, cacheTTL.search);
	return result;
}

export async function advancedSearch(params: Parameters<typeof searchApi.advancedSearch>[0]) {
	const cacheKey = cacheKeys.search(params.q || '', JSON.stringify(params));
	const cached = apiCache.get(cacheKey);
	if (cached !== undefined) return cached;

	const result = await searchApi.advancedSearch(params);
	apiCache.set(cacheKey, result, cacheTTL.search);
	return result;
}

// Non-cached
export const getSearchFacets = searchApi.getSearchFacets;
export const searchInBucket = searchApi.searchInBucket;
export const searchBySender = searchApi.searchBySender;
export const searchByTags = searchApi.searchByTags;
export const searchByDateRange = searchApi.searchByDateRange;
export const getRecentSearches = searchApi.getRecentSearches;
export const getSearchSuggestions = searchApi.getSearchSuggestions;

// ============================================
// Subscriptions API - Cached
// ============================================

export async function getSubscriptions(
	params?: Parameters<typeof subscriptionsApi.getSubscriptions>[0]
) {
	const cacheKey = `subscriptions:list:${JSON.stringify(params ?? {})}`;
	const cached = apiCache.get(cacheKey);
	if (cached !== undefined) return cached;

	const result = await subscriptionsApi.getSubscriptions(params);
	apiCache.set(cacheKey, result, cacheTTL.subscriptions);
	return result;
}

export async function unsubscribe(subscriptionId: string) {
	const result = await subscriptionsApi.unsubscribe(subscriptionId);
	apiCache.invalidate('subscriptions:*');
	return result;
}

export async function updateSubscription(
	subscriptionId: string,
	update: Parameters<typeof subscriptionsApi.updateSubscription>[1]
) {
	const result = await subscriptionsApi.updateSubscription(subscriptionId, update);
	apiCache.invalidate('subscriptions:*');
	return result;
}

// Non-cached
export const getSubscription = subscriptionsApi.getSubscription;
export const keepSubscription = subscriptionsApi.keepSubscription;
export const reviewSubscription = subscriptionsApi.reviewSubscription;
export const bulkUpdateSubscriptions = subscriptionsApi.bulkUpdateSubscriptions;
export const getSubscriptionStats = subscriptionsApi.getSubscriptionStats;
export const refreshSubscriptions = subscriptionsApi.refreshSubscriptions;
export const getSubscriptionMessages = subscriptionsApi.getSubscriptionMessages;

// ============================================
// Cache Control
// ============================================

/** Invalidate all caches */
export function invalidateAll(): void {
	apiCache.clear();
}

/** Invalidate specific cache category */
export function invalidateCategory(
	category: 'buckets' | 'rules' | 'messages' | 'groups' | 'search' | 'subscriptions'
): void {
	apiCache.invalidate(`${category}:*`);
}

/** Force refresh specific data */
export async function forceRefresh<T>(
	key: string,
	fetcher: () => Promise<T>,
	ttl: number
): Promise<T> {
	apiCache.delete(key);
	const result = await fetcher();
	apiCache.set(key, result, ttl);
	return result;
}
