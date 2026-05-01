/**
 * Privacy utilities for GPC detection and AI feature gating.
 *
 * Implements CCPA/CPRA compliance through Global Privacy Control.
 * When GPC is enabled, AI processing features are disabled as they
 * may constitute "sharing" or "selling" under privacy regulations.
 *
 * @see https://globalprivacycontrol.org/
 * @see https://www.nytimes.com/games-assets/gpc/gpc.json
 */

import { browser } from '$app/environment';
import type { GPCStatus, AIFeatureStatus } from '$lib/types/privacy';

/**
 * Check if Global Privacy Control is enabled.
 * Checks both browser API and server-detected header.
 *
 * @returns {boolean} true if GPC is enabled
 */
export function isGPCEnabled(): boolean {
	if (!browser) {
		// Server-side: check will come from page data
		return false;
	}

	// Check browser's GPC API
	const nav = navigator as Navigator & { globalPrivacyControl?: boolean };
	return nav.globalPrivacyControl ?? false;
}

/**
 * Get full GPC status with explanation.
 *
 * @returns {GPCStatus} GPC status with reason
 */
export function getGPCStatus(): GPCStatus {
	const enabled = isGPCEnabled();

	return {
		enabled,
		blocksAI: enabled,
		reason: enabled
			? 'Global Privacy Control detected. AI features disabled to respect your privacy preferences under CCPA/CPRA.'
			: 'No privacy control signal detected. AI features available.'
	};
}

/**
 * Check if AI features can be used.
 * Returns status with reason if blocked.
 *
 * @param {boolean} [serverGPC=false] - Server-detected GPC status
 * @returns {AIFeatureStatus} AI feature availability status
 */
export function canUseAI(serverGPC = false): AIFeatureStatus {
	const clientGPC = isGPCEnabled();
	const blockedByGPC = clientGPC || serverGPC;

	if (blockedByGPC) {
		return {
			available: false,
			reason:
				'AI features are disabled due to Global Privacy Control signal. This respects your privacy rights under CCPA/CPRA.',
			blockedByGPC: true
		};
	}

	return {
		available: true,
		blockedByGPC: false
	};
}

/**
 * Get user-facing message explaining AI unavailability.
 *
 * @returns {string} User-friendly explanation
 */
export function getAIBlockedMessage(): string {
	return 'AI features are currently disabled. You have enabled Global Privacy Control in your browser, which signals that your personal information should not be shared. We respect this preference by disabling AI processing of your emails.';
}

/**
 * Privacy-compliant AI feature wrapper.
 * Returns null if AI should not be used, otherwise returns the result.
 *
 * @template T - Return type of the AI operation
 * @param {boolean} serverGPC - Server-detected GPC status
 * @param {() => Promise<T>} aiOperation - The AI operation to wrap
 * @returns {Promise<T | null>} The result of the operation or null if blocked
 */
export async function withPrivacyCheck<T>(
	serverGPC: boolean,
	aiOperation: () => Promise<T>
): Promise<T | null> {
	const status = canUseAI(serverGPC);

	if (!status.available) {
		// eslint-disable-next-line no-console
		console.info('[Privacy] AI operation blocked:', status.reason);
		return null;
	}

	return aiOperation();
}
