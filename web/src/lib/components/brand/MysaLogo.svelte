<script lang="ts">
  export let size: number = 40;
  export let variant: 'full' | 'icon' | 'wordmark' = 'icon';
  let className = '';
  export { className as class };
</script>

<div class="inline-flex items-center gap-2 {className}">
  {#if variant !== 'wordmark'}
    <img 
      src="/mysa-mail-logo.svg" 
      alt="Mysa Mail" 
      width={size} 
      height={size}
      class="logo-image"
    />
  {/if}
  
  {#if variant === 'full' || variant === 'wordmark'}
    <span 
      class="wordmark"
      style="font-size: {size * 0.55}px;"
    >
      Mysa Mail
    </span>
  {/if}
</div>

<style>
  .logo-image {
    object-fit: contain;
  }
  
  .wordmark {
    font-family: 'DM Serif Display', Georgia, serif;
    font-weight: 400;
    color: #1A3A32;
    letter-spacing: -0.02em;
  }

  :global(.dark) .wordmark {
    color: #FAF9F6;
  }
</style>
