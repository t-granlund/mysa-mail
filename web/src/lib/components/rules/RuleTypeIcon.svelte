<script lang="ts">
	import { Icon } from '$lib/components/ui';
	import type { RuleMatchingCriteria } from '$lib/types/api';

	export let criteria: RuleMatchingCriteria;
	export let size: 'sm' | 'md' | 'lg' = 'md';

	// Determine the primary rule type based on criteria
	$: ruleType = getRuleType(criteria);

	function getRuleType(
		c: RuleMatchingCriteria
	): 'domain' | 'header' | 'subject' | 'body' | 'attachment' | 'from' | 'mixed' {
		const hasDomain = c.senderDomain && c.senderDomain.length > 0;
		const hasFrom =
			(c.isFrom && c.isFrom.length > 0) || (c.senderContains && c.senderContains.length > 0);
		const hasSubject = c.subjectContains && c.subjectContains.length > 0;
		const hasBody = c.bodyContains && c.bodyContains.length > 0;
		const hasAttachment = c.hasAttachment !== undefined;

		// Count how many criteria types are set
		const criteriaCount = [hasDomain, hasFrom, hasSubject, hasBody, hasAttachment].filter(
			Boolean
		).length;

		if (criteriaCount > 1) return 'mixed';
		if (hasDomain) return 'domain';
		if (hasFrom) return 'from';
		if (hasSubject) return 'subject';
		if (hasBody) return 'body';
		if (hasAttachment) return 'attachment';
		return 'mixed';
	}

	const ruleTypeIcons: Record<string, string> = {
		domain: 'Globe',
		header: 'FileText',
		subject: 'Type',
		body: 'AlignLeft',
		attachment: 'Paperclip',
		from: 'User',
		mixed: 'Shuffle'
	};

	$: iconName = ruleTypeIcons[ruleType] || 'Shuffle';

	$: label = {
		domain: 'Domain-based rule',
		header: 'Header-based rule',
		subject: 'Subject-based rule',
		body: 'Body-based rule',
		attachment: 'Attachment-based rule',
		from: 'Sender-based rule',
		mixed: 'Multi-criteria rule'
	}[ruleType];

	$: iconSize = {
		sm: 14,
		md: 18,
		lg: 24
	}[size];
</script>

<span
	class="cursor-help inline-flex items-center justify-center text-text-secondary"
	title={label}
	aria-label={label}
>
	<Icon name={iconName} size={iconSize} />
</span>
