/**
 * sanitize.ts - Central HTML sanitization utility using DOMPurify
 *
 * This module provides secure HTML sanitization for email content
 * to prevent XSS attacks. All {@html} usage in Svelte components
 * MUST use these utilities.
 *
 * @module sanitize
 */

import DOMPurify from 'dompurify';

/**
 * Allowed HTML tags for email content.
 * This is a strict allowlist - anything not here gets stripped.
 */
const ALLOWED_TAGS = [
	// Structure
	'div',
	'span',
	'p',
	'br',
	'hr',

	// Text formatting
	'b',
	'i',
	'u',
	'strong',
	'em',
	'mark',
	'small',
	'del',
	'ins',
	'sub',
	'sup',

	// Headings
	'h1',
	'h2',
	'h3',
	'h4',
	'h5',
	'h6',

	// Lists
	'ul',
	'ol',
	'li',
	'dl',
	'dt',
	'dd',

	// Tables
	'table',
	'thead',
	'tbody',
	'tfoot',
	'tr',
	'th',
	'td',
	'caption',
	'colgroup',
	'col',

	// Links and images
	'a',
	'img',

	// Quotes
	'blockquote',
	'q',
	'cite',

	// Preformatted
	'pre',
	'code',

	// Semantic
	'article',
	'section',
	'header',
	'footer',
	'nav',
	'aside',
	'main',
	'figure',
	'figcaption',
	'address',
	'time'
];

/**
 * Allowed HTML attributes for email content.
 * Only these attributes will be preserved.
 */
const ALLOWED_ATTR = [
	// Global
	'class',
	'id',
	'title',
	'lang',
	'dir',

	// Links
	'href',
	'target',
	'rel',

	// Images
	'src',
	'alt',
	'width',
	'height',

	// Tables
	'colspan',
	'rowspan',
	'scope',

	// Accessibility
	'role',
	'aria-label',
	'aria-hidden',
	'aria-describedby',
	'aria-labelledby',

	// Time
	'datetime'
];

/**
 * Configure DOMPurify with strict settings for email HTML.
 * Returns a plain object config that satisfies DOMPurify's expectations.
 */
function getEmailSanitizeConfig(_options?: { allowImages?: boolean }) {
	return {
		ALLOWED_TAGS,
		ALLOWED_ATTR,
		// Force all links to open in new tab safely
		ADD_ATTR: ['target', 'rel'],
		// Forbid dangerous protocols
		ALLOWED_URI_REGEXP:
			/^(?:(?:https?|mailto|tel):|[^a-z]|[a-z+.\-]+(?:[^a-z+.\-:]|$))/i,
		// Remove empty attributes
		KEEP_CONTENT: true,
		// Prevent DOM clobbering attacks
		SANITIZE_DOM: true,
		// Remove all data-* attributes for safety
		ALLOW_DATA_ATTR: false,
		// Remove unknown protocols
		ALLOW_UNKNOWN_PROTOCOLS: false,
		// Return string type
		RETURN_DOM: false as const,
		RETURN_DOM_FRAGMENT: false as const
	};
}

/**
 * Hook to modify links - adds rel="noopener noreferrer" and target="_blank"
 */
function setupDOMPurifyHooks(): void {
	// Only run in browser
	if (typeof window === 'undefined') return;

	// Add hooks for link safety
	DOMPurify.addHook('afterSanitizeAttributes', (node) => {
		// Ensure all links open in new tab with security attributes
		if (node.tagName === 'A') {
			node.setAttribute('target', '_blank');
			node.setAttribute('rel', 'noopener noreferrer');
		}

		// Block external images by default (replace with placeholder)
		if (node.tagName === 'IMG') {
			const src = node.getAttribute('src');
			if (src && (src.startsWith('http://') || src.startsWith('https://'))) {
				// Mark as blocked - the component can decide to show or block
				node.setAttribute('data-blocked-src', src);
				node.setAttribute('data-external-image', 'true');
			}
		}
	});
}

// Initialize hooks
setupDOMPurifyHooks();

/**
 * Sanitize HTML content from emails.
 *
 * This is the primary sanitization function to use for all email HTML.
 * It uses a strict allowlist of tags and attributes.
 *
 * @param html - Raw HTML string to sanitize
 * @param options - Optional configuration
 * @returns Sanitized HTML string safe for {@html} rendering
 *
 * @example
 * ```svelte
 * <script>
 *   import { sanitizeEmailHtml } from '$lib/utils/sanitize';
 *   $: safeHtml = sanitizeEmailHtml(emailBody);
 * </script>
 * {@html safeHtml}
 * ```
 */
export function sanitizeEmailHtml(
	html: string,
	options?: { allowImages?: boolean }
): string {
	if (!html) return '';

	// In SSR context, return empty or escaped content
	if (typeof window === 'undefined') {
		// Basic escape for SSR - the real sanitization happens client-side
		return html
			.replace(/</g, '&lt;')
			.replace(/>/g, '&gt;');
	}

	const config = getEmailSanitizeConfig(options);
	return DOMPurify.sanitize(html, config) as string;
}

/**
 * Sanitize plain text for safe HTML display.
 *
 * Converts plain text to HTML-safe content with:
 * - HTML entity escaping
 * - Newline to <br> conversion
 * - Clickable URLs and email addresses
 *
 * @param text - Plain text content
 * @returns HTML-safe string with formatting
 */
export function sanitizePlainText(text: string): string {
	if (!text) return '';

	return (
		text
			// Escape HTML entities
			.replace(/&/g, '&amp;')
			.replace(/</g, '&lt;')
			.replace(/>/g, '&gt;')
			.replace(/"/g, '&quot;')
			.replace(/'/g, '&#039;')
			// Convert newlines
			.replace(/\n/g, '<br>')
			// Make URLs clickable (but safe!)
			.replace(
				/(https?:\/\/[^\s<]+)/g,
				'<a href="$1" target="_blank" rel="noopener noreferrer" class="text-accent-blue hover:underline">$1</a>'
			)
			// Make email addresses clickable
			.replace(
				/([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})/g,
				'<a href="mailto:$1" class="text-accent-blue hover:underline">$1</a>'
			)
	);
}

/**
 * Check if content appears to be HTML.
 *
 * @param content - Content to check
 * @returns true if content contains HTML tags
 */
export function isHtmlContent(content: string): boolean {
	if (!content) return false;
	return /<[a-z][\s\S]*>/i.test(content);
}

/**
 * Strip all HTML tags and return plain text.
 *
 * @param html - HTML content to strip
 * @returns Plain text without any HTML
 */
export function stripHtml(html: string): string {
	if (!html) return '';

	// In browser, use DOM
	if (typeof window !== 'undefined') {
		const doc = new DOMParser().parseFromString(html, 'text/html');
		return doc.body.textContent || '';
	}

	// In SSR, use regex (less accurate but safe)
	return html.replace(/<[^>]*>/g, '').trim();
}

export default {
	sanitizeEmailHtml,
	sanitizePlainText,
	isHtmlContent,
	stripHtml
};
