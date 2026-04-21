// Mysa Mail - Svelte Stores
import { writable } from 'svelte/store';

// Re-export auth stores
export {
	authStore,
	isAuthenticated,
	currentUser,
	isAuthLoading,
	type AuthUser,
	type AuthState
} from './auth';

// Re-export messages stores
export {
	messagesStore,
	messages,
	selectedMessageIds,
	currentMessage,
	messagesLoading,
	messagesError,
	hasMoreMessages,
	type MessagesState
} from './messages';

// Re-export triage stores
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
	selectedTriageIndex,
	selectedTriageItem,
	checkedTriageIds,
	triageActionHistory,
	canUndo,
	triageProgress,
	type TriageState,
	type TriageAction
} from './triage';

// Re-export brief stores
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

// Re-export rules stores
export {
	rulesStore,
	rules,
	activeRules,
	editingRule,
	rulesLoading,
	rulesSaving,
	rulesError,
	type RulesState
} from './rules';

// Re-export changelog stores
export {
	changelogStore,
	changelog,
	changelogFilter,
	changelogLoading,
	filteredChangelog,
	recentChanges,
	undoableChanges,
	lastChange,
	lastUndoable,
	changelogStats,
	groupedChangelog,
	getEntryIcon,
	getEntryDescription,
	type ChangelogEntry,
	type ChangelogEntryType,
	type ChangelogFilterCategory,
	type ChangelogState
} from './changelog';

// Re-export navigation stores
export {
	navigationStore,
	currentRoute,
	sidebarCollapsed,
	sidebarOpen,
	commandPaletteOpen,
	mobileMenuOpen,
	pageTitle,
	isMobile,
	isTablet,
	isDesktop,
	screenWidth,
	BREAKPOINTS,
	type NavigationState
} from './navigation';

// Re-export keyboard stores
export {
	keyboardStore,
	keyboardContext,
	keyboardEnabled,
	shortcutsModalOpen,
	pendingSequence,
	SEQUENCE_TIMEOUT,
	type KeyboardState
} from './keyboard';

// Re-export commands stores
export {
	commandsStore,
	allCommands,
	recentCommands,
	filteredCommands,
	groupedCommands,
	visibleCommandsList,
	commandSearchQuery,
	isEmailSearchMode,
	categoryLabels,
	fuzzyMatch,
	searchCommands,
	type Command,
	type CommandCategory,
	type CommandContext,
	type CommandsState,
	type RecentCommand
} from './commands';

// Re-export search stores
export {
	searchStore,
	searchQuery,
	searchResults,
	searchTotalCount,
	searchExecutionTime,
	searchIsLoading,
	searchIsLoadingMore,
	searchError,
	searchFilters,
	searchSortBy,
	searchHasMore,
	recentSearches,
	searchFacets,
	searchIsFocused,
	hasActiveFilters,
	activeFilterCount,
	type SearchState,
	type SearchFilters,
	type RecentSearch,
	type SortOption
} from './search';

// Re-export theme stores
export {
	themeStore,
	theme,
	resolvedTheme,
	isDark,
	isLight,
	isSystemTheme,
	type Theme,
	type ResolvedTheme,
	type ThemeState
} from './theme';

// Re-export toast stores
export {
	toastsStore,
	toasts,
	visibleToasts,
	queuedToasts,
	queuedCount,
	hasToasts,
	toast,
	type Toast,
	type ToastType,
	type ToastAction,
	type ToastOptions
} from './toasts';

// Re-export compose stores
export {
	composeStore,
	isComposeOpen,
	composeMode,
	type ComposeState
} from './compose';

// Re-export selection store factory
export {
	createSelectionStore,
	createSimpleSelectionStore,
	emailFilters,
	type SelectionState,
	type SelectionStore,
	type SelectionDerived,
	type SelectionFilter
} from './selection';

// Re-export calendar stores
export {
	calendarStore,
	calendars,
	visibleCalendars,
	events,
	selectedDate,
	calendarView,
	selectedEvent,
	calendarLoading,
	todaysEvents,
	type CalendarEvent,
	type Calendar,
	type CalendarView,
	type CalendarState
} from './calendar';

// Re-export accounts stores
export {
	accountsStore,
	activeAccount,
	accountCount,
	isMultiAccount,
	isAccountsLoading,
	providerInfo,
	type Account,
	type ProviderType,
	type AccountsState
} from './accounts';

// Re-export groups stores
export {
	groupsStore,
	groups,
	currentGroup,
	groupMessages,
	groupParticipants,
	groupsLoading,
	groupMessagesLoading,
	groupsError,
	hasMoreGroups,
	groupsTotal,
	groupsSortBy,
	groupsFilters,
	filteredGroups,
	type GroupsState,
	type GroupParticipant,
	type GroupFilters,
	type GroupSortBy
} from './groups';

// Re-export undo stores and utilities
// Note: canUndo is renamed to canUndoGlobal to avoid conflict with triage's canUndo
export {
	undoManager,
	canUndo as canUndoGlobal,
	canRedo,
	lastAction,
	lastRedoableAction,
	isUndoProcessing,
	undoStackSize,
	redoStackSize,
	recentActions,
	undoStack,
	redoStack,
	undoError,
	showUndoIndicator,
	getActionTypeName,
	getActionTypeIcon,
	type UndoableAction,
	type UndoableActionInput,
	type UndoActionType,
	type UndoManagerState
} from '$lib/undo';

/** Global loading state for async operations */
export const isLoading = writable(false);

/** Global error message */
export const errorMessage = writable<string | null>(null);
