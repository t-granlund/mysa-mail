/**
 * Explainability Components
 *
 * A comprehensive set of components for showing "Why this classification?"
 * reasoning to help users understand and trust AI email classification.
 *
 * Usage:
 * ```svelte
 * <script>
 *   import { ExplainabilitySidebar } from '$lib/components/explainability';
 * </script>
 *
 * <ExplainabilitySidebar
 *   classification={message.classification}
 *   messageId={message.id}
 *   alternatives={triageItem.alternativeBuckets}
 *   on:reclassify={handleReclassify}
 *   on:feedback={handleFeedback}
 * />
 * ```
 */

// Main sidebar component (composed of all sections)
export { default as ExplainabilitySidebar } from './ExplainabilitySidebar.svelte';

// Individual section components
export { default as ClassificationSummary } from './ClassificationSummary.svelte';
export { default as MatchedRulesSection } from './MatchedRulesSection.svelte';
export { default as SignalsSection } from './SignalsSection.svelte';
export { default as OverlayTagsSection } from './OverlayTagsSection.svelte';
export { default as AlternativesSection } from './AlternativesSection.svelte';
export { default as FeedbackSection } from './FeedbackSection.svelte';

// Reusable UI components
export { default as SignalBar } from './SignalBar.svelte';
