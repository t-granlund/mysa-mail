/**
 * Toast Store
 *
 * Simple toast notification system.
 */

import { derived, writable } from 'svelte/store';

export type ToastType = 'success' | 'error' | 'warning' | 'info' | 'undo';
export interface ToastAction {
	label: string;
	onClick: () => void | Promise<void>;
}

export interface ToastItem {
	id: string;
	message: string;
	type: ToastType;
	duration?: number;
	description?: string;
	dismissible?: boolean;
	action?: ToastAction;
}

export interface ToastOptions {
	duration?: number;
	description?: string;
}

interface ToastState {
	toasts: ToastItem[];
}

function createToastStore() {
	const { subscribe, update } = writable<ToastState>({ toasts: [] });

	let nextId = 0;

	function addToast(
		message: string,
		type: ToastType,
		options: ToastOptions = {},
		action?: ToastAction
	) {
		const duration = options.duration ?? 4000;
		const id = `toast-${nextId++}`;
		const item: ToastItem = {
			id,
			message,
			type,
			duration,
			description: options.description,
			dismissible: true,
			action
		};
		update((s) => ({ toasts: [...s.toasts, item] }));
		if (duration > 0) {
			setTimeout(() => dismiss(id), duration);
		}
		return id;
	}

	function dismiss(id: string) {
		update((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) }));
	}

	return {
		subscribe,
		success: (msg: string, opts?: ToastOptions) => addToast(msg, 'success', opts),
		error: (msg: string, opts?: ToastOptions) =>
			addToast(msg, 'error', { ...opts, duration: opts?.duration ?? 6000 }),
		warning: (msg: string, opts?: ToastOptions) => addToast(msg, 'warning', opts),
		info: (msg: string, opts?: ToastOptions) => addToast(msg, 'info', opts),
		undo: (msg: string, action: () => void | Promise<void>, opts?: ToastOptions) =>
			addToast(msg, 'undo', opts, { label: 'Undo', onClick: action }),
		dismiss,
		removeToast: dismiss
	};
}

export const toast = createToastStore();
export const toastsStore = toast;
export const visibleToasts = derived(toast, ($toast) => $toast.toasts.slice(0, 4));
export const queuedCount = derived(toast, ($toast) => Math.max(0, $toast.toasts.length - 4));
