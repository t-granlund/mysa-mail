// Mysa Mail - Type Definitions

// Re-export all API types
export * from './api';

// Re-export privacy types (GPC, CCPA compliance)
export * from './privacy';

/** Email bucket identifiers (frontend-friendly version) */
export type BucketId =
	| 'workPrimary'
	| 'work_brand_a'
	| 'workBrandB'
	| 'work_brand_c'
	| 'automations'
	| 'receipts';

/** Bucket display information */
export interface Bucket {
	id: BucketId;
	name: string;
	color: string;
	count: number;
}

/** User session info */
export interface UserSession {
	email: string;
	name: string;
	accessToken: string;
	expiresAt: Date;
}

/** Dropdown item for Dropdown component */
export interface DropdownItem {
	id: string;
	label: string;
	disabled?: boolean;
}

/** Tab item for Tabs component */
export interface Tab {
	id: string;
	label: string;
	icon?: string;
	disabled?: boolean;
	badge?: string | number;
}

/** Toast notification types */
export type ToastType = 'success' | 'error' | 'info' | 'undo';

/** Button variants */
export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger';

/** Component sizes */
export type ComponentSize = 'sm' | 'md' | 'lg';

/** Badge variants - buckets + status */
export type BadgeVariant = BucketId | 'urgent' | 'action' | 'fyi' | 'default';
