// Mysa Mail - Accessibility Utilities
// Helpers for building an accessible, inclusive application

/**
 * Screen reader announcements via ARIA live regions
 * Creates a temporary live region to announce messages to assistive technologies
 */
export function announceToScreenReader(
	message: string,
	politeness: 'polite' | 'assertive' = 'polite'
): void {
	// Find or create the live region container
	let liveRegion = document.getElementById('sr-live-region');
	
	if (!liveRegion) {
		liveRegion = document.createElement('div');
		liveRegion.id = 'sr-live-region';
		liveRegion.setAttribute('role', 'status');
		liveRegion.setAttribute('aria-live', politeness);
		liveRegion.setAttribute('aria-atomic', 'true');
		// Visually hidden but accessible to screen readers
		liveRegion.style.cssText = `
			position: absolute;
			width: 1px;
			height: 1px;
			padding: 0;
			margin: -1px;
			overflow: hidden;
			clip: rect(0, 0, 0, 0);
			white-space: nowrap;
			border: 0;
		`;
		document.body.appendChild(liveRegion);
	}
	
	// Update politeness level if different
	if (liveRegion.getAttribute('aria-live') !== politeness) {
		liveRegion.setAttribute('aria-live', politeness);
	}
	
	// Clear and set message (the clear forces screen readers to re-read)
	liveRegion.textContent = '';
	
	// Use requestAnimationFrame to ensure the clear is processed first
	requestAnimationFrame(() => {
		liveRegion!.textContent = message;
	});
}

/**
 * Focus trap for modals and dialogs
 * Returns a cleanup function to restore normal focus behavior
 */
export interface FocusTrapOptions {
	/** Initial element to focus (defaults to first focusable) */
	initialFocus?: HTMLElement | null;
	/** Element to return focus to on deactivation */
	returnFocusTo?: HTMLElement | null;
	/** Allow escape key to close (calls onEscape callback) */
	escapeDeactivates?: boolean;
	/** Callback when escape is pressed */
	onEscape?: () => void;
}

export interface FocusTrapResult {
	/** Deactivate the focus trap and optionally return focus */
	deactivate: (returnFocus?: boolean) => void;
	/** Update trap with new focusable elements */
	update: () => void;
}

const FOCUSABLE_SELECTOR = [
	'button:not([disabled])',
	'[href]',
	'input:not([disabled])',
	'select:not([disabled])',
	'textarea:not([disabled])',
	'[tabindex]:not([tabindex="-1"]):not([disabled])',
	'[contenteditable="true"]'
].join(', ');

export function trapFocus(
	element: HTMLElement,
	options: FocusTrapOptions = {}
): FocusTrapResult {
	// Defensive error handling - return no-op if anything goes wrong
	// This prevents modal rendering from failing entirely
	try {
		const {
			initialFocus,
			returnFocusTo = document.activeElement as HTMLElement,
			escapeDeactivates = true,
			onEscape
		} = options;
		
		let focusableElements: HTMLElement[] = [];
		let firstFocusable: HTMLElement | null = null;
		let lastFocusable: HTMLElement | null = null;
		let isActive = true;
		
		function updateFocusableElements() {
			try {
				focusableElements = Array.from(
					element.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)
				).filter(el => {
					// Ensure element is visible
					return el.offsetWidth > 0 && el.offsetHeight > 0;
				});
				
				firstFocusable = focusableElements[0] || null;
				lastFocusable = focusableElements[focusableElements.length - 1] || null;
			} catch (err) {
				console.error('Focus trap: Error updating focusable elements:', err);
			}
		}
		
		function handleKeyDown(event: KeyboardEvent) {
			if (!isActive) return;
			
			try {
				if (event.key === 'Tab') {
					// Refresh focusable elements in case DOM changed
					updateFocusableElements();
					
					if (focusableElements.length === 0) {
						event.preventDefault();
						return;
					}
					
					if (event.shiftKey) {
						// Shift+Tab: going backwards
						if (document.activeElement === firstFocusable) {
							event.preventDefault();
							lastFocusable?.focus();
						}
					} else {
						// Tab: going forwards
						if (document.activeElement === lastFocusable) {
							event.preventDefault();
							firstFocusable?.focus();
						}
					}
				}
				
				if (event.key === 'Escape' && escapeDeactivates) {
					event.preventDefault();
					onEscape?.();
				}
			} catch (err) {
				console.error('Focus trap: Error handling keydown:', err);
			}
		}
		
		function handleFocusOut(event: FocusEvent) {
			if (!isActive) return;
			
			try {
				const relatedTarget = event.relatedTarget as HTMLElement | null;
				
				// If focus is leaving the trap, bring it back
				if (relatedTarget && !element.contains(relatedTarget)) {
					event.preventDefault();
					firstFocusable?.focus();
				}
			} catch (err) {
				console.error('Focus trap: Error handling focusout:', err);
			}
		}
		
		// Initialize
		updateFocusableElements();
		
		// Set initial focus
		setTimeout(() => {
			try {
				if (initialFocus) {
					initialFocus.focus();
				} else if (firstFocusable) {
					firstFocusable.focus();
				} else {
					// Make the container focusable as fallback
					element.setAttribute('tabindex', '-1');
					element.focus();
				}
			} catch (err) {
				console.error('Focus trap: Error setting initial focus:', err);
			}
		}, 0);
		
		// Add event listeners
		element.addEventListener('keydown', handleKeyDown);
		element.addEventListener('focusout', handleFocusOut);
		
		return {
			deactivate(returnFocus = true) {
				try {
					isActive = false;
					element.removeEventListener('keydown', handleKeyDown);
					element.removeEventListener('focusout', handleFocusOut);
					
					if (returnFocus && returnFocusTo) {
						returnFocusTo.focus();
					}
				} catch (err) {
					console.error('Focus trap: Error deactivating:', err);
				}
			},
			
			update: updateFocusableElements
		};
	} catch (error) {
		console.error('Focus trap initialization error:', error);
		// Return a no-op result so modal still renders
		return {
			deactivate: () => {},
			update: () => {}
		};
	}
}

/**
 * Generate a unique ID for ARIA relationships
 * More collision-resistant than simple counters
 */
let idCounter = 0;

export function generateId(prefix = 'a11y'): string {
	idCounter += 1;
	const random = Math.random().toString(36).substring(2, 7);
	return `${prefix}-${idCounter}-${random}`;
}

/**
 * Check if user prefers reduced motion
 * Returns true if user has requested reduced motion
 */
export function prefersReducedMotion(): boolean {
	if (typeof window === 'undefined') return false;
	return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/**
 * Create a reactive subscription to reduced motion preference
 * Returns an unsubscribe function
 */
export function watchReducedMotion(
	callback: (prefersReduced: boolean) => void
): () => void {
	if (typeof window === 'undefined') {
		return () => {};
	}
	
	const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
	
	// Initial value
	callback(mediaQuery.matches);
	
	// Listen for changes
	function handler(event: MediaQueryListEvent) {
		callback(event.matches);
	}
	
	mediaQuery.addEventListener('change', handler);
	
	return () => {
		mediaQuery.removeEventListener('change', handler);
	};
}

/**
 * Get reduced motion-safe transition duration
 * Returns 0 if user prefers reduced motion, otherwise returns the given duration
 */
export function safeTransitionDuration(durationMs: number): number {
	return prefersReducedMotion() ? 0 : durationMs;
}

/**
 * Roving tabindex manager for composite widgets
 * (like toolbars, menus, tab lists, etc.)
 */
export interface RovingTabindexOptions {
	/** Selector for focusable items within the container */
	itemSelector: string;
	/** Orientation: affects arrow key behavior */
	orientation?: 'horizontal' | 'vertical' | 'both';
	/** Wrap around at edges */
	wrap?: boolean;
	/** Initial active index */
	initialIndex?: number;
}

export interface RovingTabindexResult {
	/** Cleanup function */
	destroy: () => void;
	/** Get current active index */
	getActiveIndex: () => number;
	/** Set active index programmatically */
	setActiveIndex: (index: number) => void;
	/** Refresh items (call after DOM changes) */
	refresh: () => void;
}

export function createRovingTabindex(
	container: HTMLElement,
	options: RovingTabindexOptions
): RovingTabindexResult {
	const {
		itemSelector,
		orientation = 'horizontal',
		wrap = true,
		initialIndex = 0
	} = options;
	
	let items: HTMLElement[] = [];
	let activeIndex = initialIndex;
	
	function refreshItems() {
		items = Array.from(container.querySelectorAll<HTMLElement>(itemSelector));
		updateTabindexes();
	}
	
	function updateTabindexes() {
		items.forEach((item, index) => {
			item.setAttribute('tabindex', index === activeIndex ? '0' : '-1');
		});
	}
	
	function setActiveIndex(index: number, focus = true) {
		if (index < 0 || index >= items.length) return;
		activeIndex = index;
		updateTabindexes();
		if (focus) {
			items[activeIndex]?.focus();
		}
	}
	
	function handleKeyDown(event: KeyboardEvent) {
		const target = event.target as HTMLElement;
		if (!items.includes(target)) return;
		
		const currentIndex = items.indexOf(target);
		let nextIndex = currentIndex;
		
		const prevKeys = orientation === 'vertical' ? ['ArrowUp'] : ['ArrowLeft'];
		const nextKeys = orientation === 'vertical' ? ['ArrowDown'] : ['ArrowRight'];
		
		if (orientation === 'both') {
			prevKeys.push('ArrowUp', 'ArrowLeft');
			nextKeys.push('ArrowDown', 'ArrowRight');
		}
		
		if (prevKeys.includes(event.key)) {
			event.preventDefault();
			nextIndex = currentIndex - 1;
			if (nextIndex < 0) {
				nextIndex = wrap ? items.length - 1 : 0;
			}
		} else if (nextKeys.includes(event.key)) {
			event.preventDefault();
			nextIndex = currentIndex + 1;
			if (nextIndex >= items.length) {
				nextIndex = wrap ? 0 : items.length - 1;
			}
		} else if (event.key === 'Home') {
			event.preventDefault();
			nextIndex = 0;
		} else if (event.key === 'End') {
			event.preventDefault();
			nextIndex = items.length - 1;
		}
		
		if (nextIndex !== currentIndex) {
			setActiveIndex(nextIndex);
		}
	}
	
	// Initialize
	refreshItems();
	container.addEventListener('keydown', handleKeyDown);
	
	return {
		destroy() {
			container.removeEventListener('keydown', handleKeyDown);
		},
		getActiveIndex: () => activeIndex,
		setActiveIndex: (index: number) => setActiveIndex(index, false),
		refresh: refreshItems
	};
}

/**
 * Accessible description builder for complex widgets
 * Combines multiple description sources into a single aria-describedby value
 */
export function buildAriaDescribedBy(...ids: (string | null | undefined)[]): string | undefined {
	const validIds = ids.filter(Boolean) as string[];
	return validIds.length > 0 ? validIds.join(' ') : undefined;
}

/**
 * Focus management helpers
 */
export const focusUtils = {
	/**
	 * Get all focusable elements within a container
	 */
	getFocusableElements(container: HTMLElement): HTMLElement[] {
		return Array.from(
			container.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)
		).filter(el => el.offsetWidth > 0 && el.offsetHeight > 0);
	},
	
	/**
	 * Focus the first focusable element in a container
	 */
	focusFirst(container: HTMLElement): boolean {
		const focusable = this.getFocusableElements(container);
		if (focusable[0]) {
			focusable[0].focus();
			return true;
		}
		return false;
	},
	
	/**
	 * Focus the last focusable element in a container
	 */
	focusLast(container: HTMLElement): boolean {
		const focusable = this.getFocusableElements(container);
		if (focusable.length > 0) {
			focusable[focusable.length - 1].focus();
			return true;
		}
		return false;
	},
	
	/**
	 * Check if an element is currently focusable
	 */
	isFocusable(element: HTMLElement): boolean {
		return element.matches(FOCUSABLE_SELECTOR) && 
			   element.offsetWidth > 0 && 
			   element.offsetHeight > 0;
	}
};

/**
 * Keyboard event helpers
 */
export const keyboardUtils = {
	/**
	 * Check if a keyboard event is an activation key (Enter or Space)
	 */
	isActivationKey(event: KeyboardEvent): boolean {
		return event.key === 'Enter' || event.key === ' ';
	},
	
	/**
	 * Handle Enter/Space as click for custom interactive elements
	 */
	handleActivation(event: KeyboardEvent, callback: () => void): void {
		if (this.isActivationKey(event)) {
			event.preventDefault();
			callback();
		}
	}
};

/**
 * ARIA landmark helpers
 */
export const landmarkRoles = [
	'banner',
	'main',
	'complementary',
	'contentinfo',
	'form',
	'navigation',
	'region',
	'search'
] as const;

export type LandmarkRole = typeof landmarkRoles[number];

/**
 * CSS for visually hidden content (screen reader only)
 */
export const srOnlyStyles = {
	position: 'absolute',
	width: '1px',
	height: '1px',
	padding: '0',
	margin: '-1px',
	overflow: 'hidden',
	clip: 'rect(0, 0, 0, 0)',
	whiteSpace: 'nowrap',
	border: '0'
} as const;

/**
 * Export focusable selector for external use
 */
export { FOCUSABLE_SELECTOR };
