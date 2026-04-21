// Accounts Store - Multi-account state management
import { writable, derived, get } from 'svelte/store';
import { browser } from '$app/environment';
import { listAccounts } from '$lib/api/endpoints/accounts';

/** Email provider types */
export type ProviderType = 'microsoft' | 'google' | 'apple';

/** Account info shape */
export interface Account {
	id: string;
	email: string;
	displayName: string | null;
	providerType: ProviderType;
	isDefault: boolean;
}

/** Accounts state shape */
export interface AccountsState {
	accounts: Account[];
	defaultAccountId: string | null;
	activeAccountId: string | null;
	isLoading: boolean;
	isInitialized: boolean;
	error: string | null;
}

/** Initial accounts state */
const initialState: AccountsState = {
	accounts: [],
	defaultAccountId: null,
	activeAccountId: null,
	isLoading: false,
	isInitialized: false,
	error: null
};

/** Provider display info */
export const providerInfo: Record<ProviderType, { name: string; icon: string; color: string }> = {
	microsoft: {
		name: 'Microsoft 365',
		icon: 'M0 0h11.377v11.372H0zm12.623 0H24v11.372H12.623zM0 12.623h11.377V24H0zm12.623 0H24V24H12.623z',
		color: '#00a4ef'
	},
	google: {
		name: 'Gmail',
		icon: 'M24 5.457v13.909c0 .904-.732 1.636-1.636 1.636h-3.819V11.73L12 16.64l-6.545-4.91v9.273H1.636A1.636 1.636 0 0 1 0 19.366V5.457c0-2.023 2.309-3.178 3.927-1.964L5.455 4.64 12 9.548l6.545-4.91 1.528-1.145C21.69 2.28 24 3.434 24 5.457z',
		color: '#ea4335'
	},
	apple: {
		name: 'iCloud',
		icon: 'M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701',
		color: '#000000'
	}
};

/** Create the accounts store */
function createAccountsStore() {
	const { subscribe, set, update } = writable<AccountsState>(initialState);

	return {
		subscribe,

		/** Set loading state */
		setLoading: (isLoading: boolean) => {
			update((state) => ({ ...state, isLoading, error: isLoading ? null : state.error }));
		},

		/** Set initialization complete */
		setInitialized: () => {
			update((state) => ({ ...state, isInitialized: true, isLoading: false }));
		},

		/** Set accounts list */
		setAccounts: (accounts: Account[], defaultAccountId: string | null = null) => {
			const defaultId = defaultAccountId || accounts.find((a) => a.isDefault)?.id || accounts[0]?.id || null;
			update((state) => ({
				...state,
				accounts,
				defaultAccountId: defaultId,
				activeAccountId: state.activeAccountId || defaultId,
				isLoading: false,
				error: null
			}));
		},

		/** Add a new account */
		addAccount: (account: Account) => {
			update((state) => {
				const accounts = [...state.accounts, account];
				const isFirst = state.accounts.length === 0;
				return {
					...state,
					accounts,
					defaultAccountId: isFirst ? account.id : state.defaultAccountId,
					activeAccountId: isFirst ? account.id : state.activeAccountId
				};
			});
		},

		/** Remove an account */
		removeAccount: (accountId: string) => {
			update((state) => {
				const accounts = state.accounts.filter((a) => a.id !== accountId);
				const needNewDefault = state.defaultAccountId === accountId;
				const needNewActive = state.activeAccountId === accountId;
				return {
					...state,
					accounts,
					defaultAccountId: needNewDefault ? accounts[0]?.id || null : state.defaultAccountId,
					activeAccountId: needNewActive ? accounts[0]?.id || null : state.activeAccountId
				};
			});
		},

		/** Set the active account (for UI switching) */
		setActiveAccount: (accountId: string) => {
			update((state) => ({ ...state, activeAccountId: accountId }));
		},

		/** Set the default account */
		setDefaultAccount: (accountId: string) => {
			update((state) => ({
				...state,
				defaultAccountId: accountId,
				accounts: state.accounts.map((a) => ({
					...a,
					isDefault: a.id === accountId
				}))
			}));
		},

		/** Set error state */
		setError: (error: string) => {
			update((state) => ({ ...state, isLoading: false, error }));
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
		getState: (): AccountsState => get({ subscribe })
	};
}

/** Accounts store instance */
export const accountsStore = createAccountsStore();

/** Derived store for active account */
export const activeAccount = derived(accountsStore, ($accounts) =>
	$accounts.accounts.find((a) => a.id === $accounts.activeAccountId) || null
);

/** Derived store for account count */
export const accountCount = derived(accountsStore, ($accounts) => $accounts.accounts.length);

/** Derived store for checking if multi-account */
export const isMultiAccount = derived(accountsStore, ($accounts) => $accounts.accounts.length > 1);

/** Derived store for loading state */
export const isAccountsLoading = derived(
	accountsStore,
	($accounts) => $accounts.isLoading || !$accounts.isInitialized
);

/**
 * Load accounts from API
 * Call this in +page.ts or onMount to initialize account data
 */
export async function loadAccounts(): Promise<void> {
	if (!browser) return;

	accountsStore.setLoading(true);

	try {
		const response = await listAccounts();

		if (response && response.accounts) {
			accountsStore.setAccounts(response.accounts, response.defaultAccountId);
		} else {
			accountsStore.setAccounts([], null);
		}
	} catch (error) {
		console.error('Failed to load accounts:', error);
		accountsStore.setError(error instanceof Error ? error.message : 'Failed to load accounts');
		accountsStore.setAccounts([], null);
	} finally {
		accountsStore.setInitialized();
	}
}

/**
 * Switch to a different account
 * Updates active account and reloads dependent data
 */
export async function switchAccount(accountId: string): Promise<void> {
	if (!browser) return;

	const state = accountsStore.getState();

	// Validate account exists
	if (!state.accounts.find((a) => a.id === accountId)) {
		console.error(`Account ${accountId} not found`);
		return;
	}

	// Set new active account
	accountsStore.setActiveAccount(accountId);

	// TODO: Trigger dependent data reload
	// This could dispatch events or call other store reload functions
	// e.g., messagesStore.reloadForAccount(accountId);
	// e.g., briefStore.load();
}
