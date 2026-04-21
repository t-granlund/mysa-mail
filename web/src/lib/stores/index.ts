/**
 * Main Stores Export
 * 
 * Re-export all stores from the stores directory.
 */

import { writable, derived } from 'svelte/store';
import { browser } from '$app/environment';

// -------------------------------------------------------------------------
// Types
// -------------------------------------------------------------------------

export interface BriefState {
	isLoading: boolean;
	error: string | null;
	lastLoaded: Date | null;
}

export interface DailyBrief {
	totalProcessedToday: number;
	urgentCount: number;
	actionRequiredCount: number;
	waitingOnCount: number;
	unreadCount: number;
	lastUpdated: string;
}

export interface BucketSummary {
	bucket: string;
	name: string;
	count: number;
	unread: number;
}

export interface ClassifiedMessage {
	id: string;
	subject: string;
	sender: string;
	preview: string;
	received_at: string;
	urgency?: 'urgent' | 'normal' | 'low';
	action_required?: boolean;
	waiting_on?: boolean;
}

export interface TriageState {
	isLoading: boolean;
	queueLength: number;
}

// -------------------------------------------------------------------------
// Auth Store
// -------------------------------------------------------------------------

function createAuthStore() {
	const { subscribe, set } = writable<{ user: any | null; isLoading: boolean }>({
		user: null,
		isLoading: true
	});

	return {
		subscribe,
		setUser: (user: any | null) => set({ user, isLoading: false }),
		clearUser: () => set({ user: null, isLoading: false }),
		setLoading: (loading: boolean) => set({ user: null, isLoading: loading })
	};
}

export const authStore = createAuthStore();

export const isAuthenticated = derived(authStore, $auth => !!$auth.user);

// -------------------------------------------------------------------------
// Brief Store
// -------------------------------------------------------------------------

function createBriefStore() {
	const { subscribe, set, update } = writable<BriefState>({
		isLoading: false,
		error: null,
		lastLoaded: null
	});

	return {
		subscribe,
		setLoading: (loading: boolean) => update(s => ({ ...s, isLoading: loading })),
		setError: (error: string | null) => update(s => ({ ...s, error })),
		setLoaded: () => update(s => ({ ...s, lastLoaded: new Date(), isLoading: false })),
		load: async () => {
			// Stub for loading brief data
			update(s => ({ ...s, isLoading: true, error: null }));
			// Simulate API call
			await new Promise(r => setTimeout(r, 100));
			update(s => ({ ...s, isLoading: false, lastLoaded: new Date() }));
		}
	};
}

export const briefStore = createBriefStore();

// Mock data for demo mode
export const demoUrgentMessages: ClassifiedMessage[] = [
	{ id: '1', subject: 'Urgent: Server Alert', sender: 'alerts@company.com', preview: 'High CPU usage detected...', received_at: new Date().toISOString() },
	{ id: '2', subject: 'Meeting in 5 minutes', sender: 'calendar@company.com', preview: 'Your meeting starts soon', received_at: new Date().toISOString() }
];

export const demoActionMessages: ClassifiedMessage[] = [
	{ id: '3', subject: 'Action Required: Q3 Review', sender: 'manager@company.com', preview: 'Please review and approve...', received_at: new Date(Date.now() - 3600000).toISOString() },
	{ id: '4', subject: 'Signature Needed', sender: 'contracts@company.com', preview: 'Document awaiting signature', received_at: new Date(Date.now() - 7200000).toISOString() }
];

export const demoWaitingMessages: ClassifiedMessage[] = [
	{ id: '5', subject: 'Re: Proposal Feedback', sender: 'client@example.com', preview: 'Thanks for the proposal...', received_at: new Date(Date.now() - 86400000).toISOString() }
];

export const demoBucketSummaries: BucketSummary[] = [
	{ bucket: 'htt-brands', name: 'HTT Brands', count: 12, unread: 3 },
	{ bucket: 'frenchies', name: 'Frenchies', count: 8, unread: 2 },
	{ bucket: 'the-lash-lounge', name: 'The Lash Lounge', count: 15, unread: 5 },
	{ bucket: 'bishops', name: 'Bishops', count: 6, unread: 1 },
	{ bucket: 'subscriptions-review', name: 'Subscriptions (Review)', count: 24, unread: 8 },
	{ bucket: 'receipts-invoices', name: 'Receipts & Invoices', count: 18, unread: 0 }
];

export const demoTotalUnread = 45;
export const demoTriageQueueCount = { count: 12 };

// -------------------------------------------------------------------------
// Derived Stores for Brief
// -------------------------------------------------------------------------

// Mock daily brief
export const dailyBrief = writable<DailyBrief>({
	totalProcessedToday: 47,
	urgentCount: 2,
	actionRequiredCount: 3,
	waitingOnCount: 1,
	unreadCount: 45,
	lastUpdated: new Date().toISOString()
});

// Urgent messages store
export const urgentMessages = writable<ClassifiedMessage[]>([]);

// Action required messages
export const actionRequiredMessages = writable<ClassifiedMessage[]>([]);

// Waiting on messages
export const waitingOnMessages = writable<ClassifiedMessage[]>([]);

// Bucket summaries
export const bucketSummaries = writable<BucketSummary[]>([]);

// Total unread count
export const totalUnread = writable(0);

// Brief loading state
export const briefLoading = writable(false);

// Brief error
export const briefError = writable<string | null>(null);

// -------------------------------------------------------------------------
// Triage Store
// -------------------------------------------------------------------------

function createTriageStore() {
	const { subscribe, set, update } = writable<TriageState>({
		isLoading: false,
		queueLength: 0
	});

	return {
		subscribe,
		setLoading: (loading: boolean) => update(s => ({ ...s, isLoading: loading })),
		setQueueLength: (length: number) => update(s => ({ ...s, queueLength: length })),
		load: async () => {
			update(s => ({ ...s, isLoading: true }));
			// Simulate API call
			await new Promise(r => setTimeout(r, 100));
			update(s => ({ ...s, isLoading: false, queueLength: 12 }));
		}
	};
}

export const triageStore = createTriageStore();

// Triage queue length
export const triageQueueLength = derived(triageStore, $t => $t.queueLength);

// -------------------------------------------------------------------------
// Compose Store
// -------------------------------------------------------------------------

interface ComposeState {
	isOpen: boolean;
	mode: 'new' | 'reply' | 'forward';
	replyToMessage: any | null;
	existingDraft: any | null;
}

function createComposeStore() {
	const { subscribe, set, update } = writable<ComposeState>({
		isOpen: false,
		mode: 'new',
		replyToMessage: null,
		existingDraft: null
	});

	return {
		subscribe,
		open: (mode: ComposeState['mode'] = 'new', message: any = null) => update(s => ({
			...s,
			isOpen: true,
			mode,
			replyToMessage: mode !== 'new' ? message : null
		})),
		close: () => update(s => ({ ...s, isOpen: false })),
		reset: () => set({ isOpen: false, mode: 'new', replyToMessage: null, existingDraft: null })
	};
}

export const composeStore = createComposeStore();

// -------------------------------------------------------------------------
// Keyboard Store
// -------------------------------------------------------------------------

type ShortcutContext = 'global' | 'list' | 'message' | 'triage' | 'compose';

interface KeyboardState {
	context: ShortcutContext;
	shortcutsEnabled: boolean;
}

function createKeyboardStore() {
	const { subscribe, set, update } = writable<KeyboardState>({
		context: 'global',
		shortcutsEnabled: true
	});

	return {
		subscribe,
		setContext: (context: ShortcutContext) => update(s => ({ ...s, context })),
		toggleShortcuts: () => update(s => ({ ...s, shortcutsEnabled: !s.shortcutsEnabled })),
		disableShortcuts: () => update(s => ({ ...s, shortcutsEnabled: false })),
		enableShortcuts: () => update(s => ({ ...s, shortcutsEnabled: true }))
	};
}

export const keyboardStore = createKeyboardStore();

// -------------------------------------------------------------------------
// Theme Store
// -------------------------------------------------------------------------

function createThemeStore() {
	const { subscribe, set } = writable<'light' | 'dark' | 'system'>('system');

	return {
		subscribe,
		setTheme: (theme: 'light' | 'dark' | 'system') => {
			set(theme);
			if (browser) {
				localStorage.setItem('theme', theme);
				if (theme === 'dark' || (theme === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
					document.documentElement.classList.add('dark');
				} else {
					document.documentElement.classList.remove('dark');
				}
			}
		},
		initialize: () => {
			if (browser) {
				const saved = localStorage.getItem('theme') as 'light' | 'dark' | 'system' | null;
				if (saved) {
					set(saved);
					if (saved === 'dark' || (saved === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
						document.documentElement.classList.add('dark');
					}
				}
			}
		}
	};
}

export const themeStore = createThemeStore();

// -------------------------------------------------------------------------
// Toast Store
// -------------------------------------------------------------------------

interface Toast {
	id: string;
	message: string;
	type: 'success' | 'error' | 'info' | 'warning';
	duration: number;
}

function createToastStore() {
	const { subscribe, update } = writable<Toast[]>([]);

	let idCounter = 0;

	function add(message: string, type: Toast['type'] = 'info', duration = 5000) {
		const id = `toast-${++idCounter}`;
		const toast: Toast = { id, message, type, duration };
		update(toasts => [...toasts, toast]);
		
		if (duration > 0) {
			setTimeout(() => remove(id), duration);
		}
		
		return id;
	}

	function remove(id: string) {
		update(toasts => toasts.filter(t => t.id !== id));
	}

	return {
		subscribe,
		add,
		remove,
		success: (message: string, duration?: number) => add(message, 'success', duration),
		error: (message: string, duration?: number) => add(message, 'error', duration),
		info: (message: string, duration?: number) => add(message, 'info', duration),
		warning: (message: string, duration?: number) => add(message, 'warning', duration)
	};
}

export const toast = createToastStore();

// -------------------------------------------------------------------------
// Re-export calendar store for convenience
// -------------------------------------------------------------------------
export {
	calendarStore,
	calendarEvents,
	calendars,
	calendarAccounts,
	calendarLoading,
	calendarError,
	selectedCalendarDate,
	selectedCalendarAccount,
	todaysEvents,
	currentEvents,
	upcomingEvents,
	eventsForSelectedDate,
	eventsByDate,
	loadCalendarEvents,
	loadCalendars,
	loadCalendarAccounts,
	createCalendarEvent,
	updateCalendarEvent,
	deleteCalendarEvent
} from './calendar';
