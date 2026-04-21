// Shared Components - Mysa Mail

// Bulk Operations
export { default as BulkActionModal } from './BulkActionModal.svelte';
export { default as BulkProgress } from './BulkProgress.svelte';
export { default as BulkSelectionBar } from './BulkSelectionBar.svelte';
export { default as SelectAllCheckbox } from './SelectAllCheckbox.svelte';

// Range Selection Utility
export * from './RangeSelect';

// Virtual List for Performance
export { default as VirtualList } from './VirtualList.svelte';

// Skeleton Loading Components
export { default as Skeleton } from './Skeleton.svelte';
export { default as SkeletonList } from './SkeletonList.svelte';
export { default as SkeletonDashboard } from './SkeletonDashboard.svelte';
export { default as SkeletonMessage } from './SkeletonMessage.svelte';

// Lazy Loading Components
export { default as LazyImage } from './LazyImage.svelte';

// Accessibility Components
export { default as ScreenReaderOnly } from './ScreenReaderOnly.svelte';
export { default as LiveRegion } from './LiveRegion.svelte';
export { default as SkipLink } from './SkipLink.svelte';
export { default as A11yProvider } from './A11yProvider.svelte';

// Re-export module-level exports from A11yProvider
// @ts-ignore - Svelte module context exports work at runtime
export { 
	announce, 
	announceError, 
	announceSuccess,
	a11yAnnouncement,
	reducedMotion 
} from './A11yProvider.svelte';
