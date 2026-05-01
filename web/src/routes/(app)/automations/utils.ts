import type { ClassifiedMessage } from '$lib/types/api';

const ALERT_KEYWORDS = ['error', 'failed', 'warning', 'alert', 'urgent', 'failure', 'critical'];

export function hasAlertKeywords(message: ClassifiedMessage): boolean {
	const searchText =
		`${message.subject} ${message.preview ?? message.bodyPreview ?? ''}`.toLowerCase();
	return ALERT_KEYWORDS.some((keyword) => searchText.includes(keyword));
}

export function countTodayMessages(messages: ClassifiedMessage[]): number {
	const today = new Date();
	today.setHours(0, 0, 0, 0);

	return messages.filter((msg) => {
		const msgDate = new Date(msg.received_at ?? msg.receivedDateTime);
		return msgDate >= today;
	}).length;
}

export function estimateTimeSaved(totalMessages: number): number {
	return Math.round(totalMessages * 0.5);
}
