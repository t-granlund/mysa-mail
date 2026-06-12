import { api } from '../client';
import type { PersonalBriefing, BriefingSlot } from '$lib/types/api';

export interface GetLatestBriefingParams {
	userId?: string;
	slot?: BriefingSlot;
	date?: string;
}

export interface GenerateTodayBriefingParams {
	slot?: BriefingSlot | 'auto';
	sample?: boolean;
	date?: string;
	weather?: boolean;
	news?: boolean;
	email?: boolean;
	emailLimit?: number;
	emailUnreadOnly?: boolean;
}

export async function getLatestPersonalBriefing(
	params: GetLatestBriefingParams = {}
): Promise<PersonalBriefing | null> {
	return api.get('/briefing/latest', {
		params: {
			user_id: params.userId ?? 'default',
			slot: params.slot,
			date: params.date
		}
	});
}

export async function generateTodayPersonalBriefing(
	params: GenerateTodayBriefingParams = {}
): Promise<PersonalBriefing | null> {
	return api.get('/briefing/today', {
		params: {
			slot: params.slot ?? 'auto',
			sample: params.sample ?? false,
			date: params.date,
			weather: params.weather ?? true,
			news: params.news ?? true,
			email: params.email ?? false,
			email_limit: params.emailLimit ?? 25,
			email_unread_only: params.emailUnreadOnly ?? true
		}
	});
}

export async function getTodayBriefingWithFallback(
	params: GetLatestBriefingParams = {}
): Promise<{ briefing: PersonalBriefing; source: 'latest' | 'sample' } | null> {
	const latest = await getLatestPersonalBriefing(params);
	if (latest) return { briefing: latest, source: 'latest' };

	const sample = await generateTodayPersonalBriefing({
		slot: params.slot ?? 'auto',
		date: params.date,
		sample: true,
		weather: false,
		news: false,
		email: false
	});
	return sample ? { briefing: sample, source: 'sample' } : null;
}
