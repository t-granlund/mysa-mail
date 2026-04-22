/**
 * Toast Store
 *
 * Simple toast notification system.
 */

import { writable } from 'svelte/store';

export interface ToastItem {
	id: string;
	message: string;
	type: 'success' | 'error' | 'warning' | 'info';
	duration?: number;
}

interface ToastState {
	toasts: ToastItem[];
}

function createToastStore() {
	const { subscribe, update } = writable<ToastState>({ toasts: [] });

	let nextId = 0;

	function addToast(message: string, type: ToastItem['type'], duration = 4000) {
		const id = `toast-${nextId++}`;
		const item: ToastItem = { id, message, type, duration };
		update(s => ({ toasts: [...s.toasts, item] }));
		if (duration > 0) {
			setTimeout(() => dismiss(id), duration);
		}
		return id;
	}

	function dismiss(id: string) {
		update(s => ({ toasts: s.toasts.filter(t => t.id !== id) }));
	}

	return {
		subscribe,
		success: (msg: string, opts?: { duration?: number }) => addToast(msg, 'success', opts?.duration),
		error: (msg: string, opts?: { duration?: number }) => addToast(msg, 'error', opts?.duration ?? 6000),
		warning: (msg: string, opts?: { duration?: number }) => addToast(msg, 'warning', opts?.duration),
		info: (msg: string, opts?: { duration?: number }) => addToast(msg, 'info', opts?.duration),
		dismiss,
	};
}

export const toast = createToastStore();
