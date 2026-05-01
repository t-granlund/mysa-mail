<script lang="ts">
	import type { ClassifiedMessage } from '$lib/types/api';
	import { sanitizeEmailHtml, sanitizePlainText } from '$lib/utils/sanitize';

	export let message: ClassifiedMessage;
	export let fullBody: { content: string; contentType: 'text' | 'html' } | null = null;

	let containerEl: HTMLDivElement;
	let showQuoted = false;
	let showImages = false;

	/**
	 * Detect and separate quoted reply content from the main message.
	 */
	function processContent(
		content: string,
		isHtml: boolean
	): { main: string; quoted: string | null } {
		if (!isHtml) {
			// Plain text: look for common quote patterns
			const quotePatterns = [
				/^On .+\s+wrote:$/m,
				/^-{3,}\s*Original Message\s*-{3,}$/im,
				/^From: .+\nSent:/m,
				/^>+\s/m // Lines starting with >
			];

			for (const pattern of quotePatterns) {
				const match = content.match(pattern);
				if (match && match.index !== undefined && match.index > 50) {
					return {
						main: content.slice(0, match.index).trim(),
						quoted: content.slice(match.index).trim()
					};
				}
			}
			return { main: content, quoted: null };
		}

		// HTML: look for blockquote, gmail_quote, yahoo_quoted, or Outlook dividers
		const quotePatterns = [
			/<blockquote/i,
			/class=["']gmail_quote["']/i,
			/class=["']yahoo_quoted["']/i,
			/<div[^>]*class=["'][^"']*moz-cite-prefix[^"']*["']/i,
			/<!--\s*Original Message\s*-->/i
		];

		for (const pattern of quotePatterns) {
			const match = content.match(pattern);
			if (match && match.index !== undefined && match.index > 100) {
				return {
					main: content.slice(0, match.index),
					quoted: content.slice(match.index)
				};
			}
		}

		return { main: content, quoted: null };
	}

	$: bodyContent =
		fullBody ??
		(typeof message.body === 'string'
			? { content: message.body, contentType: 'html' as const }
			: message.body);
	$: isHtml = bodyContent?.contentType === 'html';
	$: rawContent = bodyContent?.content || message.bodyPreview || '';
	$: processed = processContent(rawContent, isHtml);
	$: mainContent = isHtml ? sanitizeEmailHtml(processed.main) : sanitizePlainText(processed.main);
	$: quotedContent = processed.quoted
		? isHtml
			? sanitizeEmailHtml(processed.quoted)
			: sanitizePlainText(processed.quoted)
		: null;
</script>

<article
	class="bg-white rounded-lg border border-bg-tertiary overflow-hidden"
	aria-label="Message body"
>
	<!-- Image loading toggle -->
	{#if isHtml && !showImages}
		<div
			class="px-4 py-2 bg-bg-secondary border-b border-bg-tertiary flex items-center justify-between text-sm"
		>
			<span class="text-text-muted">
				<svg
					class="w-4 h-4 inline mr-1"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
					aria-hidden="true"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
					/>
				</svg>
				Images are blocked for your security
			</span>
			<button class="text-accent-blue hover:underline" on:click={() => (showImages = true)}>
				Load images
			</button>
		</div>
	{/if}

	<div
		bind:this={containerEl}
		class="p-6 prose prose-sm max-w-none
			   prose-headings:text-text-primary prose-p:text-text-secondary prose-p:my-2
			   prose-a:text-accent-blue prose-a:no-underline hover:prose-a:underline
			   prose-ul:my-2 prose-ol:my-2 prose-li:my-0.5
			   prose-img:max-w-full prose-img:h-auto prose-img:rounded
			   prose-blockquote:border-l-accent-blue/50 prose-blockquote:text-text-muted
			   text-text-primary leading-relaxed"
	>
		<!-- Main content -->
		{@html mainContent}

		<!-- Quoted content toggle -->
		{#if quotedContent}
			<div class="mt-4 pt-4 border-t border-bg-tertiary">
				<button
					on:click={() => (showQuoted = !showQuoted)}
					class="flex items-center gap-2 text-sm text-text-muted hover:text-text-primary transition-colors"
					aria-expanded={showQuoted}
					aria-controls="quoted-content"
				>
					<svg
						class="w-4 h-4 transition-transform duration-200 {showQuoted ? 'rotate-90' : ''}"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
						aria-hidden="true"
					>
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M9 5l7 7-7 7"
						/>
					</svg>
					<span class="flex items-center gap-1">
						<svg
							class="w-4 h-4"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
							aria-hidden="true"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
							/>
						</svg>
						{showQuoted ? 'Hide' : 'Show'} quoted text
					</span>
				</button>

				{#if showQuoted}
					<div
						id="quoted-content"
						class="mt-3 pl-4 border-l-2 border-bg-tertiary text-text-muted animate-fade-in"
					>
						{@html quotedContent}
					</div>
				{/if}
			</div>
		{/if}
	</div>
</article>

<style>
	/* Override prose styles for email content */
	:global(.prose img) {
		max-width: 100%;
		height: auto;
		display: inline-block;
	}

	:global(.prose table) {
		width: auto;
		max-width: 100%;
		font-size: 0.875rem;
	}

	:global(.prose td, .prose th) {
		padding: 0.5rem;
	}

	/* Email-specific styling fixes */
	:global(.prose p:empty) {
		display: none;
	}

	:global(.prose br + br) {
		display: none;
	}
</style>
