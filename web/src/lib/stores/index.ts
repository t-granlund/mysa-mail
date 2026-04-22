/**
 * Stores Barrel
 * 
 * NOTE: This is a minimal barrel. Individual stores may have
 * additional exports not listed here — import directly when needed.
 */

// Auth
export {
	authStore,
	isAuthenticated,
	currentUser,
	isAuthLoading,
	type AuthUser,
	type AuthState
} from './auth';

// Accounts (check what actually exists)
export { accountsStore } from './accounts';

// Brief
export {
	briefStore,
	dailyBrief,
	urgentMessages,
	actionRequiredMessages,
	waitingOnMessages,
	bucketSummaries,
	unreadCounts,
	totalUnread,
	briefLoading,
	briefError,
	type BriefState
} from './brief';

// Calendar (check what exists)
export { calendarStore } from './calendar';

// Compose
export { composeStore, type ComposeState } from './compose';

// Keyboard
export { keyboardStore } from './keyboard';

// Messages (check what exists)
export { messagesStore } from './messages';

// Navigation
export { navigationStore, isMenuOpen, isMobile } from './navigation';

// Rules (check what exists)
export { rulesStore } from './rules';

// Search (check what exists)
export { searchStore } from './search';

// Selection
export { createSelectionStore } from './selection';

// Theme
export { themeStore, type Theme } from './theme';

// Toasts
export { toast } from './toasts';

// Triage (check what exists)
export { triageStore } from './triage';

// AI (check what exists)
export { aiStore, isAIAvailable } from './ai';

// Groups (check what exists)
export { groupsStore } from './groups';

// Commands (check what exists)
export { commandsStore } from './commands';

// Changelog (check what exists)
export { changelogStore } from './changelog';
