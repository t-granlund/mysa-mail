/**
 * hooks.server.ts - SvelteKit server hooks for security headers
 *
 * Implements Content Security Policy and other security headers
 * to protect against XSS, clickjacking, and other attacks.
 */

import type { Handle } from '@sveltejs/kit';

/**
 * Security headers to add to all responses.
 */
const securityHeaders = {
	/**
	 * Content Security Policy
	 * - default-src 'self': Only allow resources from same origin by default
	 * - script-src 'self' 'unsafe-inline': Allow scripts from same origin (unsafe-inline needed for Svelte)
	 * - style-src 'self' 'unsafe-inline': Allow styles from same origin and inline (needed for Svelte)
	 * - img-src 'self' data: https:: Allow images from same origin, data URIs, and HTTPS
	 * - font-src 'self': Only fonts from same origin
	 * - connect-src 'self' https:: Allow API calls to same origin and HTTPS endpoints
	 * - frame-ancestors 'none': Prevent embedding in iframes (clickjacking protection)
	 * - base-uri 'self': Prevent base tag hijacking
	 * - form-action 'self': Only allow form submissions to same origin
	 */
	'Content-Security-Policy': [
		"default-src 'self'",
		"script-src 'self' 'unsafe-inline' 'unsafe-eval'", // unsafe-eval needed for some Svelte features in dev
		"style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
		"img-src 'self' data: https: blob:",
		"font-src 'self' data: https://fonts.gstatic.com",
		"connect-src 'self' https: wss: http://localhost:* ws://localhost:*",
		"frame-ancestors 'none'",
		"base-uri 'self'",
		"form-action 'self'",
		"object-src 'none'", // Prevent Flash/Java plugins
		'upgrade-insecure-requests' // Force HTTPS for subresources
	].join('; '),

	/**
	 * X-Content-Type-Options: Prevent MIME type sniffing
	 * Browsers should trust the Content-Type header and not try to guess
	 */
	'X-Content-Type-Options': 'nosniff',

	/**
	 * X-Frame-Options: Prevent clickjacking by blocking framing
	 * DENY = no framing at all (also covered by CSP frame-ancestors)
	 */
	'X-Frame-Options': 'DENY',

	/**
	 * X-XSS-Protection: Legacy XSS filter (mostly for older browsers)
	 * 1; mode=block = Enable filter and block rendering if attack detected
	 * Note: Modern browsers rely on CSP instead
	 */
	'X-XSS-Protection': '1; mode=block',

	/**
	 * Referrer-Policy: Control what info is sent in Referer header
	 * strict-origin-when-cross-origin = Send full URL for same-origin,
	 * only origin for cross-origin, nothing for downgrade to HTTP
	 */
	'Referrer-Policy': 'strict-origin-when-cross-origin',

	/**
	 * Permissions-Policy: Control browser features
	 * Disable sensitive features we don't need
	 */
	'Permissions-Policy': [
		'camera=()',
		'microphone=()',
		'geolocation=()',
		'payment=()',
		'usb=()'
	].join(', '),

	/**
	 * Strict-Transport-Security: Force HTTPS
	 * max-age=31536000 = 1 year
	 * includeSubDomains = Apply to all subdomains
	 */
	'Strict-Transport-Security': 'max-age=31536000; includeSubDomains'
};

/**
 * Main handle hook - adds security headers to all responses.
 */
export const handle: Handle = async ({ event, resolve }) => {
	const response = await resolve(event);

	// Add security headers to all responses
	Object.entries(securityHeaders).forEach(([header, value]) => {
		response.headers.set(header, value);
	});

	return response;
};
