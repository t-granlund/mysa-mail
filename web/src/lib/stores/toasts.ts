// Mysa Mail - Toast Notification Store
import { writable, derived, get } from 'svelte/store';

// ============================================================================
// Types
// ============================================================================

export type ToastType = 'success' | 'error' | 'info' | 'warning' | 'undo';

export interface ToastAction {
	label: string;
	onClick: () => void;
}

export interface Toast {
	id: string;
	type: ToastType;
	message: string;
	description?: string;
	duration: number; // ms, default 5000
	action?: ToastAction;
	dismissible: boolean;
	createdAt: number;
}

export interface ToastOptions {
	description?: string;
	duration?: number;
	action?: ToastAction;
	dismissible?: boolean;
}

interface ToastsState {
	toasts: Toast[];
	maxVisible: number;
}

// ============================================================================
// Default Configuration
// ============================================================================

const DEFAULT_DURATION = 5000;
const MAX_VISIBLE_TOASTS = 5;

// ============================================================================
// Store Implementation
// ============================================================================

function createToastsStore() {
	const { subscribe, set, update } = writable<ToastsState>({
		toasts: [],
		maxVisible: MAX_VISIBLE_TOASTS
	});

	// Generate unique ID for each toast
	function generateId(): string {
		return `toast-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
	}

	return {
		subscribe,

		/**
		 * Add a new toast notification
		 */
		addToast(type: ToastType, message: string, options: ToastOptions = {}): string {
			const id = generateId();
			const toast: Toast = {
				id,
				type,
				message,
				description: options.description,
				duration: options.duration ?? DEFAULT_DURATION,
				action: options.action,
				dismissible: options.dismissible ?? true,
				createdAt: Date.now()
			};

			update((state) => ({
				...state,
				toasts: [...state.toasts, toast]
			}));

			return id;
		},

		/**
		 * Remove a specific toast by ID
		 */
		removeToast(id: string): void {
			update((state) => ({
				...state,
				toasts: state.toasts.filter((t) => t.id !== id)
			}));
		},

		/**
		 * Clear all toasts
		 */
		clearAll(): void {
			update((state) => ({
				...state,
				toasts: []
			}));
		},

		/**
		 * Reset store to initial state
		 */
		reset(): void {
			set({
				toasts: [],
				maxVisible: MAX_VISIBLE_TOASTS
			});
		}
	};
}

export const toastsStore = createToastsStore();

// ============================================================================
// Derived Stores
// ============================================================================

/** All active toasts */
export const toasts = derived(toastsStore, ($store) => $store.toasts);

/** Visible toasts (limited to maxVisible) */
export const visibleToasts = derived(toastsStore, ($store) =>
	$store.toasts.slice(-$store.maxVisible)
);

/** Queued toasts (waiting to be shown) */
export const queuedToasts = derived(toastsStore, ($store) => {
	const total = $store.toasts.length;
	const visible = $store.maxVisible;
	return total > visible ? $store.toasts.slice(0, total - visible) : [];
});

/** Number of toasts in queue */
export const queuedCount = derived(queuedToasts, ($queued) => $queued.length);

/** Whether there are any toasts */
export const hasToasts = derived(toasts, ($toasts) => $toasts.length > 0);

// ============================================================================
// Helper Functions (Convenience API)
// ============================================================================

/**
 * Toast helper object with convenience methods
 * Usage: toast.success('Done!'), toast.error('Oops!'), etc.
 */
export const toast = {
	/**
	 * Show a success toast
	 */
	success(message: string, options?: ToastOptions): string {
		return toastsStore.addToast('success', message, options);
	},

	/**
	 * Show an error toast
	 */
	error(message: string, options?: ToastOptions): string {
		// Errors should stick around longer by default
		return toastsStore.addToast('error', message, {
			duration: 8000,
			...options
		});
	},

	/**
	 * Show an info toast
	 */
	info(message: string, options?: ToastOptions): string {
		return toastsStore.addToast('info', message, options);
	},

	/**
	 * Show a warning toast
	 */
	warning(message: string, options?: ToastOptions): string {
		return toastsStore.addToast('warning', message, {
			duration: 6000,
			...options
		});
	},

	/**
	 * Show an undo toast with callback
	 */
	undo(message: string, undoCallback: () => void, options?: ToastOptions): string {
		return toastsStore.addToast('undo', message, {
			duration: 8000, // Give more time for undo actions
			action: {
				label: 'Undo',
				onClick: undoCallback
			},
			...options
		});
	},

	/**
	 * Show a custom toast
	 */
	custom(type: ToastType, message: string, options?: ToastOptions): string {
		return toastsStore.addToast(type, message, options);
	},

	/**
	 * Dismiss a specific toast
	 */
	dismiss(id: string): void {
		toastsStore.removeToast(id);
	},

	/**
	 * Dismiss all toasts
	 */
	dismissAll(): void {
		toastsStore.clearAll();
	},

	/**
	 * Show a promise-based toast (loading -> success/error)
	 */
	async promise<T>(
		promise: Promise<T>,
		options: {
			loading: string;
			success: string | ((data: T) => string);
			error: string | ((err: unknown) => string);
		}
	): Promise<T> {
		const id = toastsStore.addToast('info', options.loading, {
			duration: 0, // Don't auto-dismiss
			dismissible: false
		});

		try {
			const result = await promise;
			toastsStore.removeToast(id);
			const successMsg =
				typeof options.success === 'function' ? options.success(result) : options.success;
			toastsStore.addToast('success', successMsg);
			return result;
		} catch (err) {
			toastsStore.removeToast(id);
			const errorMsg = typeof options.error === 'function' ? options.error(err) : options.error;
			toastsStore.addToast('error', errorMsg);
			throw err;
		}
	}
};
