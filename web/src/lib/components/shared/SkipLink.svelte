<!--
	SkipLink.svelte
	"Skip to main content" link for keyboard/screen reader users.
	Hidden by default, appears on focus.
	
	Usage:
	<SkipLink href="#main-content" />
	<main id="main-content">...</main>
-->
<script lang="ts">
	/**
	 * Target ID to skip to (without the # prefix)
	 */
	export let href = '#main-content';
	
	/**
	 * Link text
	 */
	export let text = 'Skip to main content';
	
	/**
	 * Additional skip links (for multi-landmark pages)
	 */
	export let additionalLinks: Array<{ href: string; text: string }> = [];
	
	function handleClick(event: MouseEvent, targetHref: string) {
		event.preventDefault();
		
		const targetId = targetHref.replace('#', '');
		const target = document.getElementById(targetId);
		
		if (target) {
			// Ensure target is focusable
			if (!target.hasAttribute('tabindex')) {
				target.setAttribute('tabindex', '-1');
			}
			
			target.focus();
			target.scrollIntoView({ behavior: 'smooth', block: 'start' });
		}
	}
	
	function handleKeydown(event: KeyboardEvent, targetHref: string) {
		if (event.key === 'Enter' || event.key === ' ') {
			event.preventDefault();
			handleClick(event as unknown as MouseEvent, targetHref);
		}
	}
	
	// All links including the primary one
	$: allLinks = [
		{ href, text },
		...additionalLinks
	];
</script>

<nav
	class="skip-links"
	aria-label="Skip navigation"
>
	{#each allLinks as link}
		<a
			href={link.href}
			class="skip-link"
			on:click={(e) => handleClick(e, link.href)}
			on:keydown={(e) => handleKeydown(e, link.href)}
		>
			{link.text}
		</a>
	{/each}
</nav>

<style>
	.skip-links {
		position: absolute;
		top: 0;
		left: 0;
		z-index: 9999;
		display: flex;
		gap: 0.5rem;
		padding: 0.25rem;
	}
	
	.skip-link {
		/* Hidden by default */
		position: absolute;
		left: -9999px;
		width: 1px;
		height: 1px;
		overflow: hidden;
		
		/* Styling when visible */
		background: var(--color-accent-blue, #2563eb);
		color: white;
		padding: 0.75rem 1rem;
		border-radius: 0.5rem;
		font-size: 0.875rem;
		font-weight: 500;
		text-decoration: none;
		box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
		transition: transform 0.2s ease;
	}
	
	/* Show on focus */
	.skip-link:focus {
		position: static;
		width: auto;
		height: auto;
		overflow: visible;
		outline: 2px solid white;
		outline-offset: 2px;
	}
	
	.skip-link:focus-visible {
		outline: 2px solid white;
		outline-offset: 2px;
	}
	
	.skip-link:hover {
		background: var(--color-accent-blue-dark, #1d4ed8);
	}
	
	/* Dark mode support */
	:global(.dark) .skip-link {
		background: var(--color-accent-blue, #3b82f6);
		box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.3), 0 2px 4px -2px rgb(0 0 0 / 0.3);
	}
	
	:global(.dark) .skip-link:hover {
		background: var(--color-accent-blue-light, #60a5fa);
	}
	
	/* Reduced motion preference */
	@media (prefers-reduced-motion: reduce) {
		.skip-link {
			transition: none;
		}
	}
</style>
