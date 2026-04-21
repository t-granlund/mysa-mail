// Auth Store - Reactive authentication state management
import { writable, derived, get } from 'svelte/store';
import { browser } from '$app/environment';

/** User profile shape */
export interface AuthUser {
	id: string;
	displayName: string;
	email: string;
	photo?: string;
}

/** Auth state shape */
export interface AuthState {
	isAuthenticated: boolean;
	user: AuthUser | null;
	isLoading: boolean;
	isInitialized: boolean;
	error: string | null;
}

/** Initial auth state */
const initialState: AuthState = {
	isAuthenticated: false,
	user: null,
	isLoading: false,
	isInitialized: false,
	error: null
};

/** Create the auth store */
function createAuthStore() {
	const { subscribe, set, update } = writable<AuthState>(initialState);

	return {
		subscribe,

		/** Set loading state */
		setLoading: (isLoading: boolean) => {
			update((state) => ({ ...state, isLoading, error: isLoading ? null : state.error }));
		},

		/** Set initialization complete */
		setInitialized: () => {
			update((state) => ({ ...state, isInitialized: true }));
		},

		/** Set authenticated user */
		setUser: (user: AuthUser) => {
			update((state) => ({
				...state,
				isAuthenticated: true,
				user,
				isLoading: false,
				error: null
			}));
		},

		/** Clear user (logout) */
		clearUser: () => {
			update((state) => ({
				...state,
				isAuthenticated: false,
				user: null,
				isLoading: false
			}));
		},

		/** Set error state */
		setError: (error: string) => {
			update((state) => ({
				...state,
				isLoading: false,
				error
			}));
		},

		/** Clear error */
		clearError: () => {
			update((state) => ({ ...state, error: null }));
		},

		/** Reset to initial state */
		reset: () => {
			set(initialState);
		},

		/** Get current state snapshot */
		getState: (): AuthState => get({ subscribe })
	};
}

/** Auth store instance */
export const authStore = createAuthStore();

/** Derived store for just checking if authenticated */
export const isAuthenticated = derived(authStore, ($auth) => $auth.isAuthenticated);

/** Derived store for current user */
export const currentUser = derived(authStore, ($auth) => $auth.user);

/** Derived store for loading state */
export const isAuthLoading = derived(
	authStore,
	($auth) => $auth.isLoading || !$auth.isInitialized
);
