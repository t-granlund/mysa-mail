<!--
  GPCNotice.svelte - User notification when GPC blocks AI features

  Shows a dismissible banner explaining why AI features are disabled
  when Global Privacy Control is detected.

  @see https://globalprivacycontrol.org/
-->
<script lang="ts">
  import { fade } from 'svelte/transition';
  import { getAIBlockedMessage } from '$lib/utils/privacy';
  import Icon from '$lib/components/ui/Icon.svelte';

  /** Whether the notice is currently visible */
  export let visible = true;

  /** Optional callback when user dismisses the notice */
  export let onDismiss: (() => void) | undefined = undefined;

  function handleDismiss() {
    visible = false;
    onDismiss?.();
  }
</script>

{#if visible}
  <div
    class="gpc-notice"
    role="alert"
    aria-live="polite"
    transition:fade={{ duration: 200 }}
  >
    <div class="gpc-notice__content">
      <div class="gpc-notice__icon">
        <Icon name="Shield" size={24} />
      </div>
      <div class="gpc-notice__text">
        <strong>Privacy Protection Active</strong>
        <p>{getAIBlockedMessage()}</p>
      </div>
    </div>
    <button
      class="gpc-notice__dismiss"
      on:click={handleDismiss}
      aria-label="Dismiss privacy notice"
      type="button"
    >
      <Icon name="X" size={20} />
    </button>
  </div>
{/if}

<style>
  .gpc-notice {
    display: flex;
    align-items: flex-start;
    gap: var(--spacing-3);
    padding: var(--spacing-4);
    background: var(--color-info-bg);
    border: 1px solid var(--color-info-border);
    border-radius: var(--radius-lg);
    margin-bottom: var(--spacing-4);
  }

  .gpc-notice__content {
    display: flex;
    align-items: flex-start;
    gap: var(--spacing-3);
    flex: 1;
  }

  .gpc-notice__icon {
    flex-shrink: 0;
    color: var(--color-info);
    display: flex;
    align-items: center;
  }

  .gpc-notice__text {
    flex: 1;
  }

  .gpc-notice__text strong {
    display: block;
    margin-bottom: var(--spacing-1);
    color: var(--color-text-primary);
    font-weight: 600;
  }

  .gpc-notice__text p {
    margin: 0;
    font-size: var(--font-size-sm);
    color: var(--color-text-secondary);
    line-height: var(--line-height-relaxed);
  }

  .gpc-notice__dismiss {
    flex-shrink: 0;
    padding: var(--spacing-1);
    background: none;
    border: none;
    cursor: pointer;
    color: var(--color-text-tertiary);
    border-radius: var(--radius-sm);
    transition:
      color 0.15s ease,
      background-color 0.15s ease;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .gpc-notice__dismiss:hover {
    color: var(--color-text-primary);
    background: var(--color-surface-hover);
  }

  .gpc-notice__dismiss:focus-visible {
    outline: 2px solid var(--color-info);
    outline-offset: 2px;
  }

  /* Ensure proper focus states for keyboard navigation */
  .gpc-notice__dismiss:focus {
    outline: 2px solid var(--color-info);
    outline-offset: 2px;
  }
</style>
