<script lang="ts">
	/**
	 * QuotedContent.svelte - Handles quoted reply text in emails
	 *
	 * Detects quoted text patterns:
	 * - Lines starting with "> "
	 * - "On X, Y wrote:" headers
	 * - Email chain separators
	 *
	 * Provides collapsible quote blocks with visual indentation.
	 *
	 * SECURITY: All HTML content is sanitized via DOMPurify before rendering.
	 */

	import { sanitizeEmailHtml } from '$lib/utils/sanitize';

	export let content: string;
	export let contentType: 'text' | 'html' = 'text';

	let showQuotes = false;

	interface ParsedBlock {
		type: 'content' | 'quote';
		text: string;
		level: number; // For nested quotes (>, >>, >>> etc)
	}

	/**
	 * Detect "On <date>, <person> wrote:" patterns
	 */
	function isQuoteHeader(line: string): boolean {
		const patterns = [
			/^On .+ wrote:$/i,
			/^On .+, .+ wrote:$/i,
			/^From: .+$/i,
			/^Sent: .+$/i,
			/^-----Original Message-----$/i,
			/^-{3,}\s*Forwarded message\s*-{3,}$/i,
			/^_{3,}$/,
			/^>\s*On .+ wrote:$/i
		];
		return patterns.some((p) => p.test(line.trim()));
	}

	/**
	 * Get quote level from line (count leading ">" characters)
	 */
	function getQuoteLevel(line: string): number {
		const match = line.match(/^(>\s*)+/);
		if (!match) return 0;
		return (match[0].match(/>/g) || []).length;
	}

	/**
	 * Strip quote markers from a line
	 */
	function stripQuoteMarkers(line: string): string {
		return line.replace(/^(>\s*)+/, '');
	}

	/**
	 * Parse plain text content into blocks
	 */
	function parseTextContent(text: string): ParsedBlock[] {
		const lines = text.split('\n');
		const blocks: ParsedBlock[] = [];
		let currentBlock: ParsedBlock | null = null;
		let inQuoteSection = false;

		for (const line of lines) {
			const quoteLevel = getQuoteLevel(line);
			const isHeader = isQuoteHeader(line);

			if (isHeader) {
				// Start a new quote section
				if (currentBlock) blocks.push(currentBlock);
				inQuoteSection = true;
				currentBlock = { type: 'quote', text: line + '\n', level: Math.max(1, quoteLevel) };
			} else if (quoteLevel > 0) {
				// Quoted line
				if (currentBlock?.type === 'quote' && currentBlock.level === quoteLevel) {
					currentBlock.text += stripQuoteMarkers(line) + '\n';
				} else {
					if (currentBlock) blocks.push(currentBlock);
					currentBlock = {
						type: 'quote',
						text: stripQuoteMarkers(line) + '\n',
						level: quoteLevel
					};
				}
			} else if (inQuoteSection && line.trim() === '') {
				// Empty line in quote section - keep it in quote
				if (currentBlock?.type === 'quote') {
					currentBlock.text += '\n';
				}
			} else {
				// Regular content
				inQuoteSection = false;
				if (currentBlock?.type === 'content') {
					currentBlock.text += line + '\n';
				} else {
					if (currentBlock) blocks.push(currentBlock);
					currentBlock = { type: 'content', text: line + '\n', level: 0 };
				}
			}
		}

		if (currentBlock) blocks.push(currentBlock);

		return blocks;
	}

	/**
	 * Parse HTML content for quoted blocks
	 * Looks for <blockquote> tags and common email quote patterns
	 */
	function parseHtmlContent(html: string): ParsedBlock[] {
		const blocks: ParsedBlock[] = [];

		// Simple regex-based parsing for blockquotes
		// This is a simplified approach - in production you'd use a proper DOM parser
		const blockquoteRegex = /<blockquote[^>]*>([\s\S]*?)<\/blockquote>/gi;
		let lastIndex = 0;
		let match;

		while ((match = blockquoteRegex.exec(html)) !== null) {
			// Content before blockquote
			if (match.index > lastIndex) {
				const beforeContent = html.slice(lastIndex, match.index);
				if (beforeContent.trim()) {
					blocks.push({ type: 'content', text: beforeContent, level: 0 });
				}
			}

			// The blockquote itself
			blocks.push({ type: 'quote', text: match[1], level: 1 });
			lastIndex = match.index + match[0].length;
		}

		// Remaining content after last blockquote
		if (lastIndex < html.length) {
			const remaining = html.slice(lastIndex);
			if (remaining.trim()) {
				blocks.push({ type: 'content', text: remaining, level: 0 });
			}
		}

		// If no blockquotes found, return whole content
		if (blocks.length === 0) {
			blocks.push({ type: 'content', text: html, level: 0 });
		}

		return blocks;
	}

	/**
	 * Check if content has any quoted sections
	 */
	function hasQuotedContent(blocks: ParsedBlock[]): boolean {
		return blocks.some((b) => b.type === 'quote');
	}

	/**
	 * Get quote border color based on level
	 */
	function getQuoteBorderColor(level: number): string {
		const colors = [
			'border-accent-blue/40',
			'border-accent-purple/40',
			'border-accent-green/40',
			'border-accent-orange/40'
		];
		return colors[(level - 1) % colors.length];
	}

	$: parsedBlocks = contentType === 'html' ? parseHtmlContent(content) : parseTextContent(content);
	$: hasQuotes = hasQuotedContent(parsedBlocks);
	$: visibleBlocks = showQuotes ? parsedBlocks : parsedBlocks.filter((b) => b.type === 'content');
	$: quoteCount = parsedBlocks.filter((b) => b.type === 'quote').length;
</script>

<div class="quoted-content">
	{#each visibleBlocks as block}
		{#if block.type === 'content'}
			{#if contentType === 'html'}
				<!-- SECURITY: HTML content sanitized via DOMPurify -->
				<div class="prose prose-sm max-w-none text-text-secondary dark:text-dark-text-secondary">
					{@html sanitizeEmailHtml(block.text)}
				</div>
			{:else}
				<div class="whitespace-pre-wrap text-sm text-text-secondary dark:text-dark-text-secondary">
					{block.text}
				</div>
			{/if}
		{:else}
			<div
				class="border-l-2 pl-3 my-2 {getQuoteBorderColor(block.level)}"
				style="margin-left: {(block.level - 1) * 12}px;"
			>
				{#if contentType === 'html'}
					<!-- SECURITY: Quoted HTML content sanitized via DOMPurify -->
					<div
						class="prose prose-sm max-w-none text-text-muted dark:text-dark-text-muted opacity-75"
					>
						{@html sanitizeEmailHtml(block.text)}
					</div>
				{:else}
					<div
						class="whitespace-pre-wrap text-sm text-text-muted dark:text-dark-text-muted opacity-75"
					>
						{block.text}
					</div>
				{/if}
			</div>
		{/if}
	{/each}

	{#if hasQuotes && !showQuotes}
		<button
			type="button"
			class="mt-2 inline-flex items-center gap-1.5 text-xs text-text-muted
			       hover:text-accent-blue dark:hover:text-accent-blue transition-colors
			       px-2 py-1 rounded-md hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary"
			on:click={() => (showQuotes = true)}
		>
			<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M8 12h.01M12 12h.01M16 12h.01"
				/>
			</svg>
			Show quoted text ({quoteCount}
			{quoteCount === 1 ? 'quote' : 'quotes'})
		</button>
	{:else if hasQuotes && showQuotes}
		<button
			type="button"
			class="mt-2 inline-flex items-center gap-1.5 text-xs text-text-muted
			       hover:text-accent-blue dark:hover:text-accent-blue transition-colors
			       px-2 py-1 rounded-md hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary"
			on:click={() => (showQuotes = false)}
		>
			<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 15l7-7 7 7" />
			</svg>
			Hide quoted text
		</button>
	{/if}
</div>

<style>
	.quoted-content :global(blockquote) {
		border-left: 2px solid rgb(143 168 155 / 0.4);
		margin-block: 0.5rem;
		padding-left: 0.75rem;
		color: #6f9b8c;
		opacity: 0.75;
	}
</style>
