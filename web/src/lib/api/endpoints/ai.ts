// AI API endpoints
import { api } from '../client';

export interface ReplySuggestion {
	id: string;
	content: string;
	tone: 'professional' | 'friendly' | 'formal' | 'casual' | 'brief' | 'detailed';
	length: 'short' | 'medium' | 'long';
	confidence: number;
	includesActionItems: boolean;
	includesMeetingResponse: boolean;
}

export interface GenerateRepliesRequest {
	messageId: string;
	userName?: string;
	userTitle?: string;
	preferredTone?: string;
	numSuggestions?: number;
	includeThreadContext?: boolean;
}

export interface GenerateRepliesResponse {
	messageId: string;
	suggestions: ReplySuggestion[];
}

export interface EmailSummary {
	summary: string;
	keyPoints: string[];
	actionItems: string[];
	sentiment: 'positive' | 'negative' | 'neutral';
	urgency: 'high' | 'medium' | 'low';
	topics: string[];
}

export interface ThreadSummary {
	summary: string;
	participants: string[];
	keyDecisions: string[];
	openQuestions: string[];
	actionItems: string[];
	timeline: Array<{ date: string; event: string }>;
	status: 'resolved' | 'pending' | 'awaiting_response';
}

export interface ActionItem {
	description: string;
	owner: string | null;
	dueDate: string | null;
	priority: 'high' | 'medium' | 'low';
}

export interface EmailAnalysis {
	messageId: string;
	subject: string;
	from: string | null;
	summary: EmailSummary;
	actionItems: ActionItem[];
	requiresResponse: boolean;
}

// Demo/fallback responses
const emptyRepliesResponse: GenerateRepliesResponse = { messageId: '', suggestions: [] };
const emptySummary: EmailSummary = {
	summary: 'Summary not available',
	keyPoints: [],
	actionItems: [],
	sentiment: 'neutral',
	urgency: 'medium',
	topics: []
};
const emptyThreadSummary: ThreadSummary = {
	summary: 'Thread summary not available',
	participants: [],
	keyDecisions: [],
	openQuestions: [],
	actionItems: [],
	timeline: [],
	status: 'pending'
};
const emptyAnalysis: EmailAnalysis = {
	messageId: '',
	subject: '',
	from: null,
	summary: emptySummary,
	actionItems: [],
	requiresResponse: false
};

/**
 * Generate smart reply suggestions for a message
 */
export async function generateReplies(
	request: GenerateRepliesRequest
): Promise<GenerateRepliesResponse> {
	return (
		(await api.post<GenerateRepliesResponse>('/ai/replies', {
			message_id: request.messageId,
			user_name: request.userName || 'User',
			user_title: request.userTitle,
			preferred_tone: request.preferredTone || 'professional',
			num_suggestions: request.numSuggestions || 3,
			include_thread_context: request.includeThreadContext ?? true
		})) ?? emptyRepliesResponse
	);
}

/**
 * Get summary of a single message
 */
export async function summarizeMessage(messageId: string): Promise<EmailSummary> {
	return (await api.get<EmailSummary>(`/ai/summarize/${messageId}`)) ?? emptySummary;
}

/**
 * Get summary of a conversation thread
 */
export async function summarizeThread(conversationId: string): Promise<ThreadSummary> {
	return (
		(await api.get<ThreadSummary>(`/ai/summarize/thread/${conversationId}`)) ?? emptyThreadSummary
	);
}

/**
 * Extract action items from a message
 */
export async function getActionItems(messageId: string): Promise<ActionItem[]> {
	return (await api.get<ActionItem[]>(`/ai/actions/${messageId}`)) ?? [];
}

/**
 * Get comprehensive AI analysis of a message
 */
export async function analyzeMessage(messageId: string): Promise<EmailAnalysis> {
	return (await api.get<EmailAnalysis>(`/ai/analyze/${messageId}`)) ?? emptyAnalysis;
}
