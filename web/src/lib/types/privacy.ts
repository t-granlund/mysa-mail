/**
 * Privacy-related type definitions for GPC and CCPA compliance.
 */

/**
 * Global Privacy Control status
 * @see https://globalprivacycontrol.org/
 */
export interface GPCStatus {
	/** Whether GPC signal is detected */
	enabled: boolean;
	/** Whether AI features should be disabled */
	blocksAI: boolean;
	/** User-friendly explanation */
	reason: string;
}

/**
 * Privacy preferences from server
 */
export interface PrivacyPreferences {
	/** GPC header value from server */
	gpcHeader: '1' | '0' | null;
	/** Whether user has opted out of AI processing */
	aiOptOut: boolean;
	/** Timestamp of preference detection */
	detectedAt: Date;
}

/**
 * AI feature availability
 */
export interface AIFeatureStatus {
	/** Whether AI features are available */
	available: boolean;
	/** Reason if unavailable */
	reason?: string;
	/** Whether due to GPC */
	blockedByGPC: boolean;
}
