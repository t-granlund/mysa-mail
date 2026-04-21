/**
 * Link Prefetch Utility
 * 
 * Prefetches links on hover for faster navigation.
 */

import { browser } from '$app/environment';

/**
 * Prefetch links on hover/touchstart
 */
export function prefetchLinks(node: HTMLElement): { destroy: () => void } {
	if (!browser) return { destroy: () => {} };

	const links: HTMLAnchorElement[] = [];
	
	function handleMouseOver(e: MouseEvent) {
		const target = e.target as HTMLElement;
		const link = target.closest('a[href^="/"]') as HTMLAnchorElement | null;
		
		if (link && !link.dataset.prefetched) {
			link.dataset.prefetched = 'true';
			import('$app/navigation').then(({ preloadData }) => {
				preloadData(link.href);
			});
		}
	}

	function handleTouchStart(e: TouchEvent) {
		const target = e.target as HTMLElement;
		const link = target.closest('a[href^="/"]') as HTMLAnchorElement | null;
		
		if (link && !link.dataset.prefetched) {
			link.dataset.prefetched = 'true';
			import('$app/navigation').then(({ preloadData }) => {
				preloadData(link.href);
			});
		}
	}

	node.addEventListener('mouseover', handleMouseOver);
	node.addEventListener('touchstart', handleTouchStart, { passive: true });

	return {
		destroy() {
			node.removeEventListener('mouseover', handleMouseOver);
			node.removeEventListener('touchstart', handleTouchStart);
		}
	};
}
