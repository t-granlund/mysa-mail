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
export { keyboardStore, shortcutsModalOpen } from './keyboard';

// Messages
export {
	messagesStore,
	messages,
	selectedMessageIds,
	currentMessage,
	messagesLoading,
	messagesError,
	hasMoreMessages
} from './messages';

// Navigation
export {
	navigationStore,
	pageTitle,
	sidebarCollapsed,
	sidebarOpen,
	commandPaletteOpen,
	isMenuOpen,
	isMobile,
	isTablet,
	isDesktop
} from './navigation';

// Rules (check what exists)
export { rulesStore } from './rules';

// Search
export {
	searchStore,
	searchResults,
	searchLoading,
	isSearchOpen,
	searchQuery,
	recentSearches
} from './search';

// Selection
export { createSelectionStore, emailFilters } from './selection';

// Theme
export { themeStore, theme, resolvedTheme, type Theme } from './theme';

// Toasts
export { toast } from './toasts';

// Triage
export {
	triageStore,
	triageQueue,
	currentTriageItem,
	triageIndex,
	triageQueueLength,
	triageLoading,
	triageSubmitting,
	triageError,
	triageStats,
	triageProgress,
	selectedTriageIndex,
	selectedTriageItem,
	checkedTriageIds,
	triageActionHistory,
	canUndo
} from './triage';

// AI (check what exists)
export { aiStore, isAIAvailable } from './ai';

// Groups (check what exists)
export { groupsStore } from './groups';

// Commands (check what exists)
export { commandsStore } from './commands';

// Changelog (check what exists)
export { changelogStore } from './changelog';
