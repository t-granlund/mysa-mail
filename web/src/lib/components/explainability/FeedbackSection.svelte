<script lang="ts">
	/**
	 * FeedbackSection - User feedback on classification accuracy
	 * Thumbs up/down with optional comment to improve future classifications
	 */
	import { createEventDispatcher } from 'svelte';
	import { slide, fade } from 'svelte/transition';
	import { Icon } from '$lib/components/ui';

	export let messageId: string;

	const dispatch = createEventDispatcher<{
		feedback: { messageId: string; isCorrect: boolean; comment: string };
	}>();

	// Feedback state
	let feedbackGiven: 'positive' | 'negative' | null = null;
	let showCommentBox = false;
	let comment = '';
	let isSubmitting = false;
	let showThankYou = false;

	function handleThumbsUp() {
		feedbackGiven = 'positive';
		submitFeedback(true, '');
	}

	function handleThumbsDown() {
		feedbackGiven = 'negative';
		showCommentBox = true;
	}

	async function submitFeedback(isCorrect: boolean, feedbackComment: string) {
		isSubmitting = true;

		// Dispatch the feedback event
		dispatch('feedback', {
			messageId,
			isCorrect,
			comment: feedbackComment
		});

		// Simulate API call
		await new Promise((r) => setTimeout(r, 500));

		isSubmitting = false;
		showCommentBox = false;
		showThankYou = true;

		// Hide thank you after 3 seconds
		setTimeout(() => {
			showThankYou = false;
		}, 3000);
	}

	function submitNegativeFeedback() {
		submitFeedback(false, comment);
	}

	function cancelFeedback() {
		showCommentBox = false;
		feedbackGiven = null;
		comment = '';
	}
</script>

<div class="p-4 bg-bg-secondary rounded-lg">
	{#if showThankYou}
		<!-- Thank you message -->
		<div transition:fade={{ duration: 200 }} class="text-center py-2">
			<Icon name="ThumbsUp" size={28} />
			<p class="text-sm text-text-primary font-medium mt-1">Thanks for your feedback!</p>
			<p class="text-xs text-text-muted mt-1">
				This helps improve future classifications.
			</p>
		</div>
	{:else if feedbackGiven !== 'negative'}
		<!-- Initial state: ask for feedback -->
		<div class="text-center">
			<p class="text-sm text-text-primary font-medium">Was this classification correct?</p>
			<p class="text-xs text-text-muted mt-1 mb-3">
				Your feedback helps improve the AI.
			</p>

			<div class="flex items-center justify-center gap-4">
				<!-- Thumbs Up -->
				<button
					class="flex flex-col items-center gap-1 p-3 rounded-lg transition-all
						   {feedbackGiven === 'positive'
						? 'bg-accent-green/20 text-accent-green scale-110'
						: 'hover:bg-accent-green/10 text-text-secondary hover:text-accent-green'}"
					on:click={handleThumbsUp}
					disabled={feedbackGiven === 'positive'}
					aria-label="Yes, classification is correct"
				>
					<svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M14 10h4.764a2 2 0 011.789 2.894l-3.5 7A2 2 0 0115.263 21h-4.017c-.163 0-.326-.02-.485-.06L7 20m7-10V5a2 2 0 00-2-2h-.095c-.5 0-.905.405-.905.905 0 .714-.211 1.412-.608 2.006L7 11v9m7-10h-2M7 20H5a2 2 0 01-2-2v-6a2 2 0 012-2h2.5"
						/>
					</svg>
					<span class="text-xs font-medium">Yes</span>
				</button>

				<!-- Thumbs Down -->
				<button
					class="flex flex-col items-center gap-1 p-3 rounded-lg transition-all
						   hover:bg-accent-red/10 text-text-secondary hover:text-accent-red"
					on:click={handleThumbsDown}
					aria-label="No, classification is incorrect"
				>
					<svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M10 14H5.236a2 2 0 01-1.789-2.894l3.5-7A2 2 0 018.736 3h4.018a2 2 0 01.485.06l3.76.94m-7 10v5a2 2 0 002 2h.096c.5 0 .905-.405.905-.904 0-.715.211-1.413.608-2.008L17 13V4m-7 10h2m5-10h2a2 2 0 012 2v6a2 2 0 01-2 2h-2.5"
						/>
					</svg>
					<span class="text-xs font-medium">No</span>
				</button>
			</div>
		</div>
	{/if}

	<!-- Comment box for negative feedback -->
	{#if showCommentBox}
		<div transition:slide={{ duration: 200 }} class="mt-4 space-y-3">
			<div>
				<label for="feedback-comment" class="block text-xs font-medium text-text-muted mb-1">
					What went wrong? (optional)
				</label>
				<textarea
					id="feedback-comment"
					bind:value={comment}
					class="w-full px-3 py-2 text-sm bg-white dark:bg-dark-surface-tertiary border border-bg-tertiary dark:border-dark-border rounded-lg
						   text-text-primary placeholder:text-text-muted resize-none
						   focus:outline-none focus:ring-2 focus:ring-accent-blue focus:border-transparent"
					rows="2"
					placeholder="e.g., This should be in HTT Brands bucket..."
				></textarea>
			</div>

			<div class="flex items-center gap-2">
				<button
					class="flex-1 px-3 py-2 text-sm font-medium bg-accent-blue text-white rounded-lg
						   hover:bg-accent-blue/90 disabled:opacity-50 disabled:cursor-not-allowed
						   transition-colors"
					on:click={submitNegativeFeedback}
					disabled={isSubmitting}
				>
					{#if isSubmitting}
						<span class="inline-flex items-center gap-2">
							<svg class="w-4 h-4 animate-spin" viewBox="0 0 24 24">
								<circle
									class="opacity-25"
									cx="12"
									cy="12"
									r="10"
									stroke="currentColor"
									stroke-width="4"
								></circle>
								<path
									class="opacity-75"
									fill="currentColor"
									d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
								></path>
							</svg>
							Sending...
						</span>
					{:else}
						Submit Feedback
					{/if}
				</button>

				<button
					class="px-3 py-2 text-sm font-medium text-text-secondary hover:text-text-primary
						   hover:bg-bg-tertiary rounded-lg transition-colors"
					on:click={cancelFeedback}
					disabled={isSubmitting}
				>
					Cancel
				</button>
			</div>
		</div>
	{/if}
</div>
