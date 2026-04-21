/**
 * WebSocket client for real-time updates.
 * 
 * Features:
 * - Automatic reconnection with exponential backoff
 * - Ping/pong keepalive
 * - Event-based message handling
 * - Connection state management
 */

import { writable, derived, get } from 'svelte/store';
import { browser } from '$app/environment';

// Types
export type WSEventType =
	// Connection
	| 'connected'
	| 'disconnected'
	| 'ping'
	| 'pong'
	| 'error'
	// Email
	| 'email.new'
	| 'email.read'
	| 'email.unread'
	| 'email.deleted'
	| 'email.moved'
	| 'email.flagged'
	// Calendar
	| 'calendar.event.new'
	| 'calendar.event.updated'
	| 'calendar.event.deleted'
	| 'calendar.reminder'
	// Sync
	| 'sync.started'
	| 'sync.progress'
	| 'sync.completed'
	| 'sync.error'
	// Account
	| 'account.connected'
	| 'account.disconnected'
	| 'account.error';

export interface WSMessage {
	id: string;
	type: WSEventType;
	timestamp: string;
	account_id?: string;
	data: Record<string, unknown>;
}

export type WSConnectionState = 'disconnected' | 'connecting' | 'connected' | 'reconnecting';

export interface WSClientState {
	state: WSConnectionState;
	connectionId: string | null;
	lastMessage: WSMessage | null;
	reconnectAttempts: number;
	error: string | null;
}

type MessageHandler = (message: WSMessage) => void;

// Initial state
const initialState: WSClientState = {
	state: 'disconnected',
	connectionId: null,
	lastMessage: null,
	reconnectAttempts: 0,
	error: null
};

// Configuration
const WS_URL = import.meta.env.PUBLIC_WS_URL || 'ws://localhost:8001';
const WS_PATH = '/api/v1/ws';
const RECONNECT_BASE_DELAY = 1000; // 1 second
const RECONNECT_MAX_DELAY = 30000; // 30 seconds
const RECONNECT_MAX_ATTEMPTS = 10;
const PING_INTERVAL = 30000; // 30 seconds

/**
 * Create the WebSocket client store.
 */
function createWSClient() {
	const { subscribe, set, update } = writable<WSClientState>(initialState);

	let socket: WebSocket | null = null;
	let pingInterval: ReturnType<typeof setInterval> | null = null;
	let reconnectTimeout: ReturnType<typeof setTimeout> | null = null;
	const handlers: Map<WSEventType | '*', Set<MessageHandler>> = new Map();

	/**
	 * Calculate reconnect delay with exponential backoff.
	 */
	function getReconnectDelay(attempts: number): number {
		const delay = Math.min(
			RECONNECT_BASE_DELAY * Math.pow(2, attempts),
			RECONNECT_MAX_DELAY
		);
		// Add jitter (±20%)
		return delay * (0.8 + Math.random() * 0.4);
	}

	/**
	 * Start ping interval to keep connection alive.
	 */
	function startPing() {
		stopPing();
		pingInterval = setInterval(() => {
			if (socket?.readyState === WebSocket.OPEN) {
				socket.send(JSON.stringify({ type: 'ping' }));
			}
		}, PING_INTERVAL);
	}

	/**
	 * Stop ping interval.
	 */
	function stopPing() {
		if (pingInterval) {
			clearInterval(pingInterval);
			pingInterval = null;
		}
	}

	/**
	 * Handle incoming WebSocket message.
	 */
	function handleMessage(event: MessageEvent) {
		try {
			const message: WSMessage = JSON.parse(event.data);

			update((state) => ({ ...state, lastMessage: message }));

			// Handle connection confirmation
			if (message.type === 'connected' && message.data.connection_id) {
				update((state) => ({
					...state,
					connectionId: message.data.connection_id as string
				}));
			}

			// Dispatch to specific handlers
			const specificHandlers = handlers.get(message.type);
			if (specificHandlers) {
				specificHandlers.forEach((handler) => handler(message));
			}

			// Dispatch to wildcard handlers
			const wildcardHandlers = handlers.get('*');
			if (wildcardHandlers) {
				wildcardHandlers.forEach((handler) => handler(message));
			}
		} catch (e) {
			console.error('Failed to parse WebSocket message:', e);
		}
	}

	/**
	 * Schedule reconnection attempt.
	 */
	function scheduleReconnect(userId: string) {
		const state = get({ subscribe });

		if (state.reconnectAttempts >= RECONNECT_MAX_ATTEMPTS) {
			update((s) => ({
				...s,
				state: 'disconnected',
				error: 'Max reconnection attempts reached'
			}));
			return;
		}

		const delay = getReconnectDelay(state.reconnectAttempts);

		update((s) => ({
			...s,
			state: 'reconnecting',
			reconnectAttempts: s.reconnectAttempts + 1
		}));

		reconnectTimeout = setTimeout(() => {
			connect(userId);
		}, delay);
	}

	/**
	 * Connect to WebSocket server.
	 */
	function connect(userId: string): void {
		if (!browser) return;

		// Clean up existing connection
		if (socket) {
			socket.close();
			socket = null;
		}

		update((state) => ({ ...state, state: 'connecting', error: null }));

		const url = `${WS_URL}${WS_PATH}?user_id=${encodeURIComponent(userId)}`;

		try {
			socket = new WebSocket(url);

			socket.onopen = () => {
				console.log('WebSocket connected');
				update((state) => ({
					...state,
					state: 'connected',
					reconnectAttempts: 0,
					error: null
				}));
				startPing();
			};

			socket.onmessage = handleMessage;

			socket.onclose = (event) => {
				console.log('WebSocket closed:', event.code, event.reason);
				stopPing();

				// Don't reconnect if intentionally closed
				if (event.code === 1000) {
					update((state) => ({
						...state,
						state: 'disconnected',
						connectionId: null
					}));
				} else {
					scheduleReconnect(userId);
				}
			};

			socket.onerror = (error) => {
				console.error('WebSocket error:', error);
				update((state) => ({
					...state,
					error: 'WebSocket connection error'
				}));
			};
		} catch (e) {
			console.error('Failed to create WebSocket:', e);
			update((state) => ({
				...state,
				state: 'disconnected',
				error: 'Failed to create WebSocket connection'
			}));
		}
	}

	/**
	 * Disconnect from WebSocket server.
	 */
	function disconnect(): void {
		if (reconnectTimeout) {
			clearTimeout(reconnectTimeout);
			reconnectTimeout = null;
		}

		stopPing();

		if (socket) {
			socket.close(1000, 'Client disconnecting');
			socket = null;
		}

		set(initialState);
	}

	/**
	 * Send a message through the WebSocket.
	 */
	function send(data: Record<string, unknown>): boolean {
		if (socket?.readyState === WebSocket.OPEN) {
			socket.send(JSON.stringify(data));
			return true;
		}
		return false;
	}

	/**
	 * Register a handler for a specific event type.
	 */
	function on(eventType: WSEventType | '*', handler: MessageHandler): () => void {
		if (!handlers.has(eventType)) {
			handlers.set(eventType, new Set());
		}
		handlers.get(eventType)!.add(handler);

		// Return unsubscribe function
		return () => {
			handlers.get(eventType)?.delete(handler);
		};
	}

	/**
	 * Remove a handler for a specific event type.
	 */
	function off(eventType: WSEventType | '*', handler: MessageHandler): void {
		handlers.get(eventType)?.delete(handler);
	}

	return {
		subscribe,
		connect,
		disconnect,
		send,
		on,
		off,
		getState: (): WSClientState => get({ subscribe })
	};
}

// Export singleton instance
export const wsClient = createWSClient();

// Derived stores for convenience
export const wsState = derived(wsClient, ($ws) => $ws.state);
export const wsConnected = derived(wsClient, ($ws) => $ws.state === 'connected');
export const wsLastMessage = derived(wsClient, ($ws) => $ws.lastMessage);
