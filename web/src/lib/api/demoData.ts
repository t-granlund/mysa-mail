// Demo Data - Realistic mock data for when API is unavailable
// This enables the app to function in "demo mode" on Vercel

import type {
	DailyBrief,
	BucketSummary,
	ClassifiedMessage,
	TriageItem,
	Rule,
	SubscriptionCard,
	StorageBucket,
	PaginatedResponse,
	EmailGroup,
	Attachment
} from '$lib/types/api';

// =============================================================================
// HELPER FUNCTIONS
// =============================================================================

const now = new Date();
const today = now.toISOString().split('T')[0];

function daysAgo(days: number): string {
	const d = new Date(now);
	d.setDate(d.getDate() - days);
	return d.toISOString();
}

function hoursAgo(hours: number): string {
	const d = new Date(now);
	d.setHours(d.getHours() - hours);
	return d.toISOString();
}

function generateId(): string {
	return `demo-${Math.random().toString(36).substr(2, 9)}`;
}

// =============================================================================
// DEMO EMAILS - Realistic messages from various senders
// =============================================================================

const demoEmails: ClassifiedMessage[] = [
	// HTT Brands emails
	{
		id: 'demo-htt-brands-1',
		conversationId: 'demo-conv-htt-1',
		subject: 'RE: Q4 Marketing Budget Approval Needed',
		bodyPreview: 'Hi Tyler, Following up on the marketing budget discussion. We need final approval by EOD Friday to lock in the media buy rates...',
		from: { emailAddress: { name: 'Sarah Mitchell', address: 'sarah.mitchell@httbrands.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(2),
		isRead: false,
		hasAttachments: true,
		importance: 'high',
		flag: { flagStatus: 'flagged' },
		classification: {
			bucket: 'htt_brands',
			overlayTags: ['action_required', 'urgent'],
			confidence: 0.95,
			reasonCode: 'DOMAIN_MATCH',
			reasonText: 'Sender domain httbrands.com matches HTT Brands rule',
			signals: { senderDomain: 'httbrands.com', hasAttachments: true },
			matchedRules: ['htt-brands-domain']
		}
	},
	{
		id: 'demo-htt-brands-2',
		conversationId: 'demo-conv-htt-2',
		subject: 'Weekly Ops Report - All Locations',
		bodyPreview: 'Attached is this week\'s operations report covering all HTT brand locations. Key highlights: Revenue up 12% YoY...',
		from: { emailAddress: { name: 'Operations Team', address: 'ops@httbrands.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [{ emailAddress: { name: 'Management', address: 'management@httbrands.com' } }],
		receivedDateTime: hoursAgo(8),
		isRead: true,
		hasAttachments: true,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'htt_brands',
			overlayTags: ['fyi'],
			confidence: 0.92,
			reasonCode: 'DOMAIN_MATCH',
			reasonText: 'Sender domain httbrands.com matches HTT Brands rule',
			signals: { senderDomain: 'httbrands.com' },
			matchedRules: ['htt-brands-domain']
		}
	},
	// Frenchies emails
	{
		id: 'demo-frenchies-1',
		conversationId: 'demo-conv-frenchies-1',
		subject: 'New Franchise Application - Austin, TX',
		bodyPreview: 'Tyler, We received a promising franchise application from the Austin market. The applicant has strong retail experience and meets our financial requirements...',
		from: { emailAddress: { name: 'Mike Chen', address: 'mike@frenchiesnailspa.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(1),
		isRead: false,
		hasAttachments: true,
		importance: 'high',
		flag: { flagStatus: 'flagged' },
		classification: {
			bucket: 'frenchies',
			overlayTags: ['action_required'],
			confidence: 0.94,
			reasonCode: 'DOMAIN_MATCH',
			reasonText: 'Sender domain frenchiesnailspa.com matches Frenchies rule',
			signals: { senderDomain: 'frenchiesnailspa.com' },
			matchedRules: ['frenchies-domain']
		}
	},
	{
		id: 'demo-frenchies-2',
		conversationId: 'demo-conv-frenchies-2',
		subject: 'Grand Opening Photos - Denver Location',
		bodyPreview: 'Hi Tyler! Attached are the photos from the Denver grand opening last weekend. Turnout was amazing! Over 200 customers...',
		from: { emailAddress: { name: 'Jessica Park', address: 'jessica@frenchiesnailspa.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(1),
		isRead: true,
		hasAttachments: true,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'frenchies',
			overlayTags: ['fyi'],
			confidence: 0.91,
			reasonCode: 'DOMAIN_MATCH',
			reasonText: 'Sender domain matches Frenchies rule',
			signals: { senderDomain: 'frenchiesnailspa.com' },
			matchedRules: ['frenchies-domain']
		}
	},
	// The Lash Lounge
	{
		id: 'demo-lash-lounge-1',
		conversationId: 'demo-conv-lash-1',
		subject: 'RE: Supply Chain Update - Lash Extensions',
		bodyPreview: 'Update on the supply chain situation: Our backup supplier in Korea has confirmed they can fill the gap. Lead times will be 2 weeks longer but quality is comparable...',
		from: { emailAddress: { name: 'Amanda Roberts', address: 'amanda@thelashlounge.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [{ emailAddress: { name: 'Procurement', address: 'procurement@thelashlounge.com' } }],
		receivedDateTime: hoursAgo(4),
		isRead: false,
		hasAttachments: false,
		importance: 'high',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'the_lash_lounge',
			overlayTags: ['waiting_on'],
			confidence: 0.93,
			reasonCode: 'DOMAIN_MATCH',
			reasonText: 'Sender domain thelashlounge.com matches Lash Lounge rule',
			signals: { senderDomain: 'thelashlounge.com' },
			matchedRules: ['lash-lounge-domain']
		}
	},
	// Bishops
	{
		id: 'demo-bishops-1',
		conversationId: 'demo-conv-bishops-1',
		subject: 'Store Remodel Proposal - Portland Location',
		bodyPreview: 'Hey Tyler, Attached is the remodel proposal for the Portland flagship store. The design team incorporated the updated brand guidelines...',
		from: { emailAddress: { name: 'David Kim', address: 'david@bishopscuts.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(6),
		isRead: false,
		hasAttachments: true,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'bishops',
			overlayTags: ['action_required'],
			confidence: 0.89,
			reasonCode: 'DOMAIN_MATCH',
			reasonText: 'Sender domain bishopscuts.com matches Bishops rule',
			signals: { senderDomain: 'bishopscuts.com' },
			matchedRules: ['bishops-domain']
		}
	},
	// Subscriptions - Newsletters
	{
		id: 'demo-newsletter-1',
		conversationId: 'demo-conv-newsletter-1',
		subject: 'Morning Brew ☕ - AI is Reshaping Business',
		bodyPreview: 'Good morning! Today\'s top story: How AI tools are transforming small business operations. Plus: Fed signals rate pause...',
		from: { emailAddress: { name: 'Morning Brew', address: 'crew@morningbrew.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(10),
		isRead: true,
		hasAttachments: false,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'subscriptions_kept',
			overlayTags: ['read_later'],
			confidence: 0.97,
			reasonCode: 'SUBSCRIPTION_DETECTED',
			reasonText: 'Newsletter detected, previously marked as kept',
			signals: { senderDomain: 'morningbrew.com' },
			matchedRules: ['newsletter-morning-brew']
		}
	},
	{
		id: 'demo-newsletter-2',
		conversationId: 'demo-conv-newsletter-2',
		subject: 'Stratechery Weekly - The Future of SaaS',
		bodyPreview: 'This week I want to discuss the evolving landscape of B2B software and why the traditional SaaS model is under pressure...',
		from: { emailAddress: { name: 'Ben Thompson', address: 'ben@stratechery.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(2),
		isRead: false,
		hasAttachments: false,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'subscriptions_kept',
			overlayTags: ['read_later'],
			confidence: 0.96,
			reasonCode: 'SUBSCRIPTION_DETECTED',
			reasonText: 'Newsletter detected, previously marked as kept',
			signals: { senderDomain: 'stratechery.com' },
			matchedRules: ['newsletter-stratechery']
		}
	},
	// Receipts
	{
		id: 'demo-receipts-1',
		conversationId: 'demo-conv-receipts-1',
		subject: 'Your Amazon.com order has shipped',
		bodyPreview: 'Your package is on the way! Track your delivery: Office supplies order #112-7654321. Estimated delivery: Tomorrow by 8pm...',
		from: { emailAddress: { name: 'Amazon.com', address: 'ship-confirm@amazon.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(5),
		isRead: true,
		hasAttachments: false,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'receipts_invoices',
			overlayTags: [],
			confidence: 0.98,
			reasonCode: 'RECEIPT_DETECTED',
			reasonText: 'Shipping confirmation detected',
			signals: { senderDomain: 'amazon.com', subjectKeywords: ['order', 'shipped'] },
			matchedRules: ['amazon-receipts']
		}
	},
	{
		id: 'demo-receipts-2',
		conversationId: 'demo-conv-receipts-2',
		subject: 'Invoice #INV-2024-0892 from QuickBooks',
		bodyPreview: 'Invoice from ABC Consulting for November services. Amount due: $4,500.00. Due date: December 15, 2024...',
		from: { emailAddress: { name: 'QuickBooks', address: 'noreply@intuit.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(3),
		isRead: false,
		hasAttachments: true,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'receipts_invoices',
			overlayTags: ['action_required'],
			confidence: 0.95,
			reasonCode: 'INVOICE_DETECTED',
			reasonText: 'Invoice detected from accounting software',
			signals: { senderDomain: 'intuit.com', subjectKeywords: ['invoice'] },
			matchedRules: ['quickbooks-invoices']
		}
	},
	// Automations - Low Priority
	{
		id: 'demo-automation-1',
		conversationId: 'demo-conv-automation-1',
		subject: 'Your weekly GitHub digest',
		bodyPreview: 'This week in your repositories: 15 new stars, 3 new forks, 8 issues closed. Top trending: your-project got 10 new stars...',
		from: { emailAddress: { name: 'GitHub', address: 'noreply@github.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(1),
		isRead: true,
		hasAttachments: false,
		importance: 'low',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'automations_low_priority',
			overlayTags: [],
			confidence: 0.99,
			reasonCode: 'AUTOMATED_DIGEST',
			reasonText: 'Automated digest email from known service',
			signals: { senderDomain: 'github.com' },
			matchedRules: ['github-notifications']
		}
	}
];

// =============================================================================
// DAILY BRIEF
// =============================================================================

export const demoDailyBrief: DailyBrief = {
	date: today,
	urgent: demoEmails.filter((e) => e.classification.overlayTags.includes('urgent')),
	actionRequired: demoEmails.filter((e) => e.classification.overlayTags.includes('action_required')),
	waitingOn: demoEmails.filter((e) => e.classification.overlayTags.includes('waiting_on')),
	bucketSummary: [
		{
			bucket: 'htt_brands',
			totalCount: 24,
			unreadCount: 8,
			oldestUnread: daysAgo(2),
			topSenders: [
				{ email: 'sarah.mitchell@httbrands.com', count: 5 },
				{ email: 'ops@httbrands.com', count: 4 }
			]
		},
		{
			bucket: 'frenchies',
			totalCount: 18,
			unreadCount: 3,
			oldestUnread: daysAgo(1),
			topSenders: [
				{ email: 'mike@frenchiesnailspa.com', count: 6 },
				{ email: 'jessica@frenchiesnailspa.com', count: 4 }
			]
		},
		{
			bucket: 'the_lash_lounge',
			totalCount: 12,
			unreadCount: 2,
			oldestUnread: hoursAgo(4),
			topSenders: [{ email: 'amanda@thelashlounge.com', count: 3 }]
		},
		{
			bucket: 'bishops',
			totalCount: 9,
			unreadCount: 1,
			oldestUnread: hoursAgo(6),
			topSenders: [{ email: 'david@bishopscuts.com', count: 2 }]
		},
		{
			bucket: 'subscriptions_kept',
			totalCount: 45,
			unreadCount: 12,
			oldestUnread: daysAgo(3),
			topSenders: [
				{ email: 'crew@morningbrew.com', count: 7 },
				{ email: 'ben@stratechery.com', count: 4 }
			]
		},
		{
			bucket: 'receipts_invoices',
			totalCount: 67,
			unreadCount: 5,
			oldestUnread: daysAgo(3),
			topSenders: [
				{ email: 'ship-confirm@amazon.com', count: 15 },
				{ email: 'noreply@intuit.com', count: 8 }
			]
		},
		{
			bucket: 'automations_low_priority',
			totalCount: 134,
			unreadCount: 0,
			oldestUnread: undefined,
			topSenders: [
				{ email: 'noreply@github.com', count: 28 },
				{ email: 'no-reply@sns.amazonaws.com', count: 15 }
			]
		}
	],
	totalUnread: 31,
	totalProcessedToday: 47,
	insights: [
		'Email volume is 15% lower than last week',
		'HTT Brands has the most action items today',
		'3 messages are waiting on responses for over 48 hours'
	]
};

// =============================================================================
// TRIAGE QUEUE
// =============================================================================

export const demoTriageQueue: TriageItem[] = [
	{
		message: demoEmails[0], // HTT Brands urgent
		suggestedAction: 'accept',
		alternativeBuckets: [
			{ bucket: 'reference', confidence: 0.15, reason: 'Could be stored for reference' }
		],
		queuedAt: hoursAgo(2),
		priority: 1
	},
	{
		message: demoEmails[2], // Frenchies franchise
		suggestedAction: 'accept',
		alternativeBuckets: [
			{ bucket: 'reference', confidence: 0.1, reason: 'Could be filed as reference' }
		],
		queuedAt: hoursAgo(1),
		priority: 2
	},
	{
		message: demoEmails[4], // Lash Lounge supply chain
		suggestedAction: 'accept',
		alternativeBuckets: [
			{ bucket: 'htt_brands', confidence: 0.2, reason: 'Related to HTT brand operations' }
		],
		queuedAt: hoursAgo(4),
		priority: 3
	},
	{
		message: demoEmails[5], // Bishops remodel
		suggestedAction: 'accept',
		alternativeBuckets: [
			{ bucket: 'reference', confidence: 0.25, reason: 'Could be stored as reference material' }
		],
		queuedAt: hoursAgo(6),
		priority: 4
	},
	{
		message: {
			id: 'demo-triage-1',
			conversationId: 'demo-conv-triage-1',
			subject: 'Partnership Opportunity - Local Marketing Agency',
			bodyPreview: 'Hi Tyler, I\'m reaching out from BrandBoost Marketing. We specialize in franchise marketing and would love to discuss...',
			from: { emailAddress: { name: 'Alex Johnson', address: 'alex@brandboost.io' } },
			toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
			ccRecipients: [],
			receivedDateTime: hoursAgo(12),
			isRead: false,
			hasAttachments: true,
			importance: 'normal',
			flag: { flagStatus: 'notFlagged' },
			classification: {
				bucket: 'automations_needs_review',
				overlayTags: [],
				confidence: 0.65,
				reasonCode: 'UNCERTAIN',
				reasonText: 'Unknown sender, might be business opportunity or spam',
				signals: { senderDomain: 'brandboost.io' },
				matchedRules: []
			}
		},
		suggestedAction: 'reclassify',
		alternativeBuckets: [
			{ bucket: 'htt_brands', confidence: 0.35, reason: 'Could be relevant to marketing' },
			{ bucket: 'archive', confidence: 0.3, reason: 'Might be unsolicited' }
		],
		queuedAt: hoursAgo(12),
		priority: 5
	},
	{
		message: {
			id: 'demo-triage-2',
			conversationId: 'demo-conv-triage-2',
			subject: 'Quick question about the franchise agreement',
			bodyPreview: 'Hi, I\'m a prospective franchisee and had a question about section 4.2 of the FDD regarding territory exclusivity...',
			from: { emailAddress: { name: 'Rachel Torres', address: 'rachel.torres@gmail.com' } },
			toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
			ccRecipients: [],
			receivedDateTime: daysAgo(1),
			isRead: false,
			hasAttachments: false,
			importance: 'normal',
			flag: { flagStatus: 'notFlagged' },
			classification: {
				bucket: 'automations_needs_review',
				overlayTags: ['action_required'],
				confidence: 0.55,
				reasonCode: 'UNCERTAIN',
				reasonText: 'Personal email domain, mentions franchise',
				signals: { senderDomain: 'gmail.com', subjectKeywords: ['franchise'] },
				matchedRules: []
			}
		},
		suggestedAction: 'reclassify',
		alternativeBuckets: [
			{ bucket: 'frenchies', confidence: 0.4, reason: 'Likely franchise inquiry' },
			{ bucket: 'reference', confidence: 0.2, reason: 'Could be filed for later' }
		],
		queuedAt: daysAgo(1),
		priority: 6
	}
];

// =============================================================================
// RULES
// =============================================================================

export const demoRules: Rule[] = [
	{
		id: 'rule-htt-brands',
		name: 'HTT Brands Domain',
		description: 'Route all HTT Brands company emails',
		matchingCriteria: { senderDomain: ['httbrands.com'] },
		destination: { bucket: 'htt_brands', tags: [] },
		isActive: true,
		priority: 1,
		matchCount: 342,
		lastMatchedAt: hoursAgo(2),
		createdAt: daysAgo(90),
		updatedAt: daysAgo(30)
	},
	{
		id: 'rule-frenchies',
		name: 'Frenchies Domain',
		description: 'Route all Frenchies nail spa emails',
		matchingCriteria: { senderDomain: ['frenchiesnailspa.com', 'frenchiesmodern.com'] },
		destination: { bucket: 'frenchies', tags: [] },
		isActive: true,
		priority: 2,
		matchCount: 256,
		lastMatchedAt: hoursAgo(1),
		createdAt: daysAgo(90),
		updatedAt: daysAgo(45)
	},
	{
		id: 'rule-lash-lounge',
		name: 'The Lash Lounge Domain',
		description: 'Route all Lash Lounge emails',
		matchingCriteria: { senderDomain: ['thelashlounge.com'] },
		destination: { bucket: 'the_lash_lounge', tags: [] },
		isActive: true,
		priority: 3,
		matchCount: 189,
		lastMatchedAt: hoursAgo(4),
		createdAt: daysAgo(85),
		updatedAt: daysAgo(60)
	},
	{
		id: 'rule-bishops',
		name: 'Bishops Domain',
		description: 'Route all Bishops barbershop emails',
		matchingCriteria: { senderDomain: ['bishopscuts.com', 'bishopsbarbershop.com'] },
		destination: { bucket: 'bishops', tags: [] },
		isActive: true,
		priority: 4,
		matchCount: 134,
		lastMatchedAt: hoursAgo(6),
		createdAt: daysAgo(80),
		updatedAt: daysAgo(50)
	},
	{
		id: 'rule-amazon-receipts',
		name: 'Amazon Orders & Shipping',
		description: 'Auto-file Amazon shipping confirmations and receipts',
		matchingCriteria: {
			senderDomain: ['amazon.com'],
			subjectContains: ['order', 'shipped', 'delivered', 'receipt']
		},
		destination: { bucket: 'receipts_invoices', markAsRead: true },
		isActive: true,
		priority: 10,
		matchCount: 523,
		lastMatchedAt: hoursAgo(5),
		createdAt: daysAgo(120),
		updatedAt: daysAgo(30)
	},
	{
		id: 'rule-github-notifications',
		name: 'GitHub Notifications',
		description: 'Auto-file and mark read GitHub notifications',
		matchingCriteria: { senderDomain: ['github.com'] },
		destination: { bucket: 'automations_low_priority', markAsRead: true },
		isActive: true,
		priority: 15,
		matchCount: 1247,
		lastMatchedAt: daysAgo(1),
		createdAt: daysAgo(150),
		updatedAt: daysAgo(60)
	},
	{
		id: 'rule-urgent-keywords',
		name: 'Urgent Keywords',
		description: 'Tag emails with urgent keywords',
		matchingCriteria: { subjectContains: ['URGENT', 'ASAP', 'IMMEDIATE', 'TIME SENSITIVE'] },
		destination: { bucket: 'htt_brands', tags: ['urgent', 'action_required'] },
		isActive: true,
		priority: 0,
		matchCount: 45,
		lastMatchedAt: daysAgo(3),
		createdAt: daysAgo(100),
		updatedAt: daysAgo(20)
	}
];

// =============================================================================
// SUBSCRIPTIONS
// =============================================================================

export const demoSubscriptions: SubscriptionCard[] = [
	{
		id: 'sub-morning-brew',
		sender: 'Morning Brew',
		senderEmail: 'crew@morningbrew.com',
		domain: 'morningbrew.com',
		frequency: 'daily',
		lastReceived: hoursAgo(10),
		messageCount: 156,
		suggestedAction: 'keep',
		status: 'kept',
		unsubscribeLink: 'https://morningbrew.com/unsubscribe',
		exampleSubjects: [
			'Morning Brew ☕ - AI is Reshaping Business',
			'Morning Brew ☕ - The Fed\'s Next Move',
			'Morning Brew ☕ - Tesla\'s Big Announcement'
		]
	},
	{
		id: 'sub-stratechery',
		sender: 'Stratechery',
		senderEmail: 'ben@stratechery.com',
		domain: 'stratechery.com',
		frequency: 'weekly',
		lastReceived: daysAgo(2),
		messageCount: 48,
		suggestedAction: 'keep',
		status: 'kept',
		unsubscribeLink: 'https://stratechery.com/account',
		exampleSubjects: [
			'Stratechery Weekly - The Future of SaaS',
			'Stratechery Weekly - Apple\'s AI Strategy',
			'Stratechery Weekly - Aggregation Theory Update'
		]
	},
	{
		id: 'sub-linkedin',
		sender: 'LinkedIn',
		senderEmail: 'messages-noreply@linkedin.com',
		domain: 'linkedin.com',
		frequency: 'daily',
		lastReceived: hoursAgo(3),
		messageCount: 892,
		suggestedAction: 'unsubscribe',
		status: 'review',
		unsubscribeLink: 'https://linkedin.com/settings/communications',
		exampleSubjects: [
			'John Smith viewed your profile',
			'You have 5 new notifications',
			'Jobs you might be interested in'
		]
	},
	{
		id: 'sub-techcrunch',
		sender: 'TechCrunch',
		senderEmail: 'newsletters@techcrunch.com',
		domain: 'techcrunch.com',
		frequency: 'daily',
		lastReceived: hoursAgo(14),
		messageCount: 234,
		suggestedAction: 'review',
		status: 'pending',
		unsubscribeLink: 'https://techcrunch.com/newsletters/manage',
		exampleSubjects: [
			'TechCrunch Daily - Startup Funding Roundup',
			'TechCrunch Daily - The Week in AI',
			'TechCrunch Daily - Acquisition Alert'
		]
	},
	{
		id: 'sub-promotions-retail',
		sender: 'Best Buy',
		senderEmail: 'deals@bestbuy.com',
		domain: 'bestbuy.com',
		frequency: 'weekly',
		lastReceived: daysAgo(4),
		messageCount: 67,
		suggestedAction: 'unsubscribe',
		status: 'review',
		unsubscribeLink: 'https://bestbuy.com/unsubscribe',
		exampleSubjects: [
			'This Week\'s Deals - Up to 40% Off',
			'Flash Sale: TV Event',
			'Member Exclusive Offers Inside'
		]
	},
	{
		id: 'sub-saas-weekly',
		sender: 'SaaS Weekly',
		senderEmail: 'hello@saasweekly.io',
		domain: 'saasweekly.io',
		frequency: 'weekly',
		lastReceived: daysAgo(5),
		messageCount: 24,
		suggestedAction: 'keep',
		status: 'kept',
		unsubscribeLink: 'https://saasweekly.io/unsubscribe',
		exampleSubjects: [
			'SaaS Weekly #124 - PLG Strategies',
			'SaaS Weekly #123 - Pricing Experiments',
			'SaaS Weekly #122 - Churn Analysis'
		]
	}
];

// =============================================================================
// EMAIL GROUPS
// =============================================================================

export const demoGroups: EmailGroup[] = [
	{
		id: 'group-q4-budget',
		name: 'Q4 Marketing Budget Discussion',
		members: [
			{ name: 'Sarah Mitchell', address: 'sarah.mitchell@httbrands.com' },
			{ name: 'Tyler Granlund', address: 'tyler@example.com' },
			{ name: 'Finance Team', address: 'finance@httbrands.com' }
		],
		messageCount: 8,
		latestMessage: hoursAgo(2),
		oldestMessage: daysAgo(5),
		participantCount: 3,
		subject: 'Q4 Marketing Budget Approval Needed'
	},
	{
		id: 'group-austin-franchise',
		name: 'Austin Franchise Application',
		members: [
			{ name: 'Mike Chen', address: 'mike@frenchiesnailspa.com' },
			{ name: 'Tyler Granlund', address: 'tyler@example.com' },
			{ name: 'Legal', address: 'legal@frenchiesnailspa.com' }
		],
		messageCount: 5,
		latestMessage: hoursAgo(1),
		oldestMessage: daysAgo(7),
		participantCount: 3,
		subject: 'New Franchise Application - Austin, TX'
	},
	{
		id: 'group-supply-chain',
		name: 'Supply Chain Updates',
		members: [
			{ name: 'Amanda Roberts', address: 'amanda@thelashlounge.com' },
			{ name: 'Procurement', address: 'procurement@thelashlounge.com' },
			{ name: 'Tyler Granlund', address: 'tyler@example.com' }
		],
		messageCount: 12,
		latestMessage: hoursAgo(4),
		oldestMessage: daysAgo(14),
		participantCount: 3,
		subject: 'RE: Supply Chain Update - Lash Extensions'
	}
];

// =============================================================================
// MESSAGES (Paginated)
// =============================================================================

export function getDemoMessages(
	bucket?: StorageBucket,
	page = 1,
	pageSize = 50
): PaginatedResponse<ClassifiedMessage> {
	let filtered = demoEmails;
	if (bucket) {
		filtered = demoEmails.filter((e) => e.classification.bucket === bucket);
	}

	const start = (page - 1) * pageSize;
	const items = filtered.slice(start, start + pageSize);

	return {
		items,
		total: filtered.length,
		page,
		pageSize,
		hasMore: start + pageSize < filtered.length
	};
}

export function getDemoMessage(messageId: string): ClassifiedMessage | undefined {
	return demoEmails.find((e) => e.id === messageId) ?? demoEmails[0];
}

// =============================================================================
// MESSAGE DETAIL DATA (Attachments & Thread)
// =============================================================================

/**
 * Get demo attachments for a message detail view.
 * Returns realistic file attachments for demo purposes.
 */
export function getDemoAttachments(): Attachment[] {
	return [
		{
			id: 'att-demo-1',
			name: 'Q4_Marketing_Budget_2024.xlsx',
			contentType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
			size: 45678,
			isInline: false
		},
		{
			id: 'att-demo-2',
			name: 'Campaign_Timeline.pdf',
			contentType: 'application/pdf',
			size: 123456,
			isInline: false
		}
	];
}

/**
 * Get demo thread messages for conversation view.
 * Creates a realistic email thread based on the current message.
 */
export function getDemoThreadMessages(currentMessageId: string): ClassifiedMessage[] {
	const currentMessage = getDemoMessage(currentMessageId);
	if (!currentMessage) return [];

	const baseConversationId = currentMessage.conversationId || `demo-conv-thread-${currentMessageId}`;

	return [
		// First message in thread (2 days ago)
		{
			id: `thread-${currentMessageId}-1`,
			conversationId: baseConversationId,
			subject: currentMessage.subject.replace(/^RE: /i, '').replace(/^FW: /i, ''),
			bodyPreview: 'Hey team, let\'s discuss the Q4 marketing budget...',
			body: {
				contentType: 'text',
				content: 'Hey team, let\'s discuss the Q4 marketing budget. I think we need to increase our digital spend this quarter.\n\nThoughts?'
			},
			from: { emailAddress: { name: 'Mike Chen', address: 'mike@httbrands.com' } },
			toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
			ccRecipients: [],
			receivedDateTime: daysAgo(2),
			isRead: true,
			hasAttachments: false,
			importance: 'normal',
			flag: { flagStatus: 'notFlagged' },
			classification: currentMessage.classification
		},
		// Reply (1 day ago)
		{
			id: `thread-${currentMessageId}-2`,
			conversationId: baseConversationId,
			subject: `RE: ${currentMessage.subject.replace(/^RE: /i, '').replace(/^FW: /i, '')}`,
			bodyPreview: 'Can you send me the updated budget numbers for Q4?',
			body: {
				contentType: 'text',
				content: 'Can you send me the updated budget numbers for Q4? I\'ll need to review before our meeting on Friday.\n\n> Hey team, let\'s discuss the Q4 marketing budget.\n> I think we need to increase our digital spend this quarter.\n>\n> Thoughts?'
			},
			from: { emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } },
			toRecipients: [{ emailAddress: { name: 'Mike Chen', address: 'mike@httbrands.com' } }],
			ccRecipients: [],
			receivedDateTime: daysAgo(1),
			isRead: true,
			hasAttachments: false,
			importance: 'normal',
			flag: { flagStatus: 'notFlagged' },
			classification: currentMessage.classification
		},
		// Current message (most recent)
		currentMessage
	];
}

/**
 * Get demo message with full body content for detail view.
 * Enhances the base message with rich HTML body if not present.
 */
export function getDemoMessageForDetail(messageId: string): ClassifiedMessage | undefined {
	const message = getDemoMessage(messageId);
	if (!message) return undefined;

	// If the message doesn't have a full body, add one for the detail view
	if (!message.body || message.body.contentType === 'text') {
		return {
			...message,
			body: {
				contentType: 'html',
				content: `
					<p>Hi Tyler,</p>
					<p>${message.bodyPreview}</p>
					<p>Key highlights:</p>
					<ul>
						<li>Total budget: $125,000</li>
						<li>Digital advertising: $75,000</li>
						<li>Content production: $30,000</li>
						<li>Events &amp; sponsorships: $20,000</li>
					</ul>
					<p>The detailed breakdown is in the attached spreadsheet. Let me know if you have any questions.</p>
					<p>Best regards,<br>${message.from.emailAddress.name || 'Sender'}</p>
				`
			}
		};
	}

	return message;
}

// =============================================================================
// BUCKET SUMMARIES
// =============================================================================

export function getDemoBucketSummary(bucket: StorageBucket): BucketSummary | undefined {
	return demoDailyBrief.bucketSummary.find((s) => s.bucket === bucket);
}

export function getAllDemoBucketSummaries(): BucketSummary[] {
	return demoDailyBrief.bucketSummary;
}

// =============================================================================
// STATS
// =============================================================================

export const demoTriageStats = {
	totalProcessed: 1247,
	accepted: 1089,
	reclassified: 134,
	deferred: 24,
	accuracyRate: 0.87
};

export const demoSubscriptionStats = {
	total: demoSubscriptions.length,
	kept: demoSubscriptions.filter((s) => s.status === 'kept').length,
	unsubscribed: 12,
	pending: demoSubscriptions.filter((s) => s.status === 'pending').length,
	review: demoSubscriptions.filter((s) => s.status === 'review').length,
	frequencyBreakdown: {
		daily: 3,
		weekly: 3,
		monthly: 0,
		sporadic: 0
	}
};

export const demoUnreadCounts: Record<StorageBucket, number> = {
	htt_brands: 8,
	frenchies: 3,
	the_lash_lounge: 2,
	bishops: 1,
	subscriptions_review: 5,
	subscriptions_kept: 12,
	automations_low_priority: 0,
	automations_needs_review: 4,
	receipts_invoices: 5,
	reference: 2,
	archive: 0
};

export const demoWeeklySummary = {
	totalProcessed: 523,
	byBucket: {
		htt_brands: 67,
		frenchies: 43,
		the_lash_lounge: 28,
		bishops: 21,
		subscriptions_kept: 89,
		subscriptions_review: 34,
		automations_low_priority: 178,
		automations_needs_review: 12,
		receipts_invoices: 45,
		reference: 4,
		archive: 2
	},
	topSenders: [
		{ email: 'noreply@github.com', count: 89 },
		{ email: 'crew@morningbrew.com', count: 7 },
		{ email: 'sarah.mitchell@httbrands.com', count: 12 },
		{ email: 'ship-confirm@amazon.com', count: 23 }
	],
	busiestDay: 'Tuesday',
	averageDailyCount: 75
};

export const demoTriageQueueCount = {
	count: demoTriageQueue.length,
	urgent: 2
};

export const demoInsights = demoDailyBrief.insights ?? [];

// Export all demo emails for search
export { demoEmails };

// =============================================================================
// AUTOMATIONS DEMO DATA
// =============================================================================

/** Demo messages that need manual review (uncertain classification) */
export const demoAutomationsNeedsReview: ClassifiedMessage[] = [
	{
		id: 'demo-auto-review-1',
		conversationId: 'demo-conv-auto-review-1',
		subject: 'Security Alert: New sign-in to your AWS account',
		bodyPreview: 'A new sign-in to your AWS account was detected from a new device. If this was you, no action is needed...',
		from: { emailAddress: { name: 'AWS Security', address: 'no-reply@aws.amazon.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(1),
		isRead: false,
		hasAttachments: false,
		importance: 'high',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'automations_needs_review',
			overlayTags: ['urgent'],
			confidence: 0.72,
			reasonCode: 'SECURITY_ALERT',
			reasonText: 'Security alert from cloud provider - may need attention',
			signals: { senderDomain: 'aws.amazon.com', subjectKeywords: ['security', 'alert'] },
			matchedRules: []
		}
	},
	{
		id: 'demo-auto-review-2',
		conversationId: 'demo-conv-auto-review-2',
		subject: '[Action Required] Verify your email for new integration',
		bodyPreview: 'You recently added a new integration to your workspace. Please verify your email to complete the setup...',
		from: { emailAddress: { name: 'Slack', address: 'feedback@slack.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(3),
		isRead: false,
		hasAttachments: false,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'automations_needs_review',
			overlayTags: ['action_required'],
			confidence: 0.68,
			reasonCode: 'VERIFICATION_REQUEST',
			reasonText: 'Verification request may need manual action',
			signals: { senderDomain: 'slack.com', subjectKeywords: ['action required', 'verify'] },
			matchedRules: []
		}
	},
	{
		id: 'demo-auto-review-3',
		conversationId: 'demo-conv-auto-review-3',
		subject: 'Build failed: main branch - Project API',
		bodyPreview: 'Build #1247 failed on main branch. Error: Test suite timeout. Click to view logs and details...',
		from: { emailAddress: { name: 'CircleCI', address: 'builds@circleci.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(5),
		isRead: false,
		hasAttachments: false,
		importance: 'high',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'automations_needs_review',
			overlayTags: ['urgent'],
			confidence: 0.78,
			reasonCode: 'BUILD_FAILURE',
			reasonText: 'CI/CD failure notification - may need immediate attention',
			signals: { senderDomain: 'circleci.com', subjectKeywords: ['failed', 'build'] },
			matchedRules: []
		}
	}
];

/** Demo low-priority automation messages (safe to ignore) */
export const demoAutomationsLowPriority: ClassifiedMessage[] = [
	{
		id: 'demo-auto-low-1',
		conversationId: 'demo-conv-auto-low-1',
		subject: 'Your weekly GitHub digest',
		bodyPreview: 'This week in your repositories: 15 new stars, 3 new forks, 8 issues closed. Top trending: your-project got 10 new stars...',
		from: { emailAddress: { name: 'GitHub', address: 'noreply@github.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(1),
		isRead: true,
		hasAttachments: false,
		importance: 'low',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'automations_low_priority',
			overlayTags: [],
			confidence: 0.99,
			reasonCode: 'AUTOMATED_DIGEST',
			reasonText: 'Automated digest email from known service',
			signals: { senderDomain: 'github.com' },
			matchedRules: ['github-notifications']
		}
	},
	{
		id: 'demo-auto-low-2',
		conversationId: 'demo-conv-auto-low-2',
		subject: 'Your Vercel deployment is live',
		bodyPreview: 'Production deployment for mysa-mail completed successfully. View your site at...',
		from: { emailAddress: { name: 'Vercel', address: 'notifications@vercel.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(2),
		isRead: true,
		hasAttachments: false,
		importance: 'low',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'automations_low_priority',
			overlayTags: [],
			confidence: 0.98,
			reasonCode: 'DEPLOYMENT_SUCCESS',
			reasonText: 'Successful deployment notification',
			signals: { senderDomain: 'vercel.com' },
			matchedRules: ['vercel-notifications']
		}
	},
	{
		id: 'demo-auto-low-3',
		conversationId: 'demo-conv-auto-low-3',
		subject: 'Daily backup completed successfully',
		bodyPreview: 'Your daily database backup completed at 3:00 AM UTC. All 42 tables backed up. Total size: 2.3GB...',
		from: { emailAddress: { name: 'AWS RDS', address: 'no-reply@sns.amazonaws.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(8),
		isRead: true,
		hasAttachments: false,
		importance: 'low',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'automations_low_priority',
			overlayTags: [],
			confidence: 0.99,
			reasonCode: 'BACKUP_SUCCESS',
			reasonText: 'Routine backup notification',
			signals: { senderDomain: 'sns.amazonaws.com' },
			matchedRules: ['aws-notifications']
		}
	},
	{
		id: 'demo-auto-low-4',
		conversationId: 'demo-conv-auto-low-4',
		subject: 'Dependabot: 3 security updates available',
		bodyPreview: 'Dependabot has opened 3 pull requests to update dependencies with known vulnerabilities...',
		from: { emailAddress: { name: 'GitHub', address: 'noreply@github.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(12),
		isRead: true,
		hasAttachments: false,
		importance: 'low',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'automations_low_priority',
			overlayTags: [],
			confidence: 0.95,
			reasonCode: 'DEPENDABOT',
			reasonText: 'Automated dependency update notification',
			signals: { senderDomain: 'github.com' },
			matchedRules: ['github-notifications']
		}
	},
	{
		id: 'demo-auto-low-5',
		conversationId: 'demo-conv-auto-low-5',
		subject: 'Cloudflare: Weekly Analytics Summary',
		bodyPreview: 'Your weekly traffic report: 125K requests, 99.98% cache hit ratio, 0 security threats blocked...',
		from: { emailAddress: { name: 'Cloudflare', address: 'noreply@cloudflare.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(2),
		isRead: true,
		hasAttachments: false,
		importance: 'low',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'automations_low_priority',
			overlayTags: [],
			confidence: 0.98,
			reasonCode: 'ANALYTICS_DIGEST',
			reasonText: 'Weekly analytics summary',
			signals: { senderDomain: 'cloudflare.com' },
			matchedRules: ['cloudflare-notifications']
		}
	}
];

/** Demo automation stats */
export const demoAutomationStats = {
	totalAutomated: 134,
	routedToday: 23,
	timeSavedMinutes: 67
};

// =============================================================================
// RECEIPTS DEMO DATA
// =============================================================================

/** Demo receipt messages from common merchants */
export const demoReceiptMessages: ClassifiedMessage[] = [
	{
		id: 'demo-receipt-1',
		conversationId: 'demo-conv-receipt-1',
		subject: 'Your Amazon.com order has shipped - Order #112-7654321',
		bodyPreview: 'Your package is on the way! Track your delivery: Office supplies order. Estimated delivery: Tomorrow by 8pm...',
		from: { emailAddress: { name: 'Amazon.com', address: 'ship-confirm@amazon.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(5),
		isRead: true,
		hasAttachments: false,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'receipts_invoices',
			overlayTags: [],
			confidence: 0.98,
			reasonCode: 'RECEIPT_DETECTED',
			reasonText: 'Shipping confirmation detected',
			signals: { senderDomain: 'amazon.com', subjectKeywords: ['order', 'shipped'] },
			matchedRules: ['amazon-receipts']
		}
	},
	{
		id: 'demo-receipt-2',
		conversationId: 'demo-conv-receipt-2',
		subject: 'Your receipt from Apple - $129.00',
		bodyPreview: 'Thank you for your purchase. AirPods Pro (2nd generation) - $129.00. Order #W123456789...',
		from: { emailAddress: { name: 'Apple', address: 'no_reply@email.apple.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(2),
		isRead: true,
		hasAttachments: true,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'receipts_invoices',
			overlayTags: [],
			confidence: 0.99,
			reasonCode: 'RECEIPT_DETECTED',
			reasonText: 'Purchase receipt detected',
			signals: { senderDomain: 'apple.com', subjectKeywords: ['receipt'] },
			matchedRules: ['apple-receipts']
		}
	},
	{
		id: 'demo-receipt-3',
		conversationId: 'demo-conv-receipt-3',
		subject: 'Thanks for your Uber trip - $24.50',
		bodyPreview: 'Your trip with Uber on Nov 15. Total: $24.50. Trip from Downtown to Airport. Rating: 5 stars...',
		from: { emailAddress: { name: 'Uber Receipts', address: 'uber.us@uber.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(3),
		isRead: true,
		hasAttachments: false,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'receipts_invoices',
			overlayTags: [],
			confidence: 0.99,
			reasonCode: 'RECEIPT_DETECTED',
			reasonText: 'Ride receipt detected',
			signals: { senderDomain: 'uber.com', subjectKeywords: ['trip'] },
			matchedRules: ['uber-receipts']
		}
	},
	{
		id: 'demo-receipt-4',
		conversationId: 'demo-conv-receipt-4',
		subject: 'Invoice #INV-2024-0892 from QuickBooks - $4,500.00',
		bodyPreview: 'Invoice from ABC Consulting for November services. Amount due: $4,500.00. Due date: December 15, 2024...',
		from: { emailAddress: { name: 'QuickBooks', address: 'noreply@intuit.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(5),
		isRead: false,
		hasAttachments: true,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'receipts_invoices',
			overlayTags: ['action_required'],
			confidence: 0.95,
			reasonCode: 'INVOICE_DETECTED',
			reasonText: 'Invoice detected from accounting software',
			signals: { senderDomain: 'intuit.com', subjectKeywords: ['invoice'] },
			matchedRules: ['quickbooks-invoices']
		}
	},
	{
		id: 'demo-receipt-5',
		conversationId: 'demo-conv-receipt-5',
		subject: 'Your DoorDash order is confirmed - $32.47',
		bodyPreview: 'Order confirmed from Thai Palace. Estimated delivery: 35-45 minutes. Total: $32.47 including tip...',
		from: { emailAddress: { name: 'DoorDash', address: 'no-reply@doordash.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(1),
		isRead: true,
		hasAttachments: false,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'receipts_invoices',
			overlayTags: [],
			confidence: 0.97,
			reasonCode: 'RECEIPT_DETECTED',
			reasonText: 'Food delivery receipt detected',
			signals: { senderDomain: 'doordash.com', subjectKeywords: ['order'] },
			matchedRules: ['doordash-receipts']
		}
	},
	{
		id: 'demo-receipt-6',
		conversationId: 'demo-conv-receipt-6',
		subject: 'Payment received - Thank you! $250.00',
		bodyPreview: 'You received a payment of $250.00 from John Smith via PayPal. The money is now in your account...',
		from: { emailAddress: { name: 'PayPal', address: 'service@paypal.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(4),
		isRead: true,
		hasAttachments: false,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'receipts_invoices',
			overlayTags: [],
			confidence: 0.98,
			reasonCode: 'PAYMENT_RECEIVED',
			reasonText: 'Payment notification detected',
			signals: { senderDomain: 'paypal.com', subjectKeywords: ['payment'] },
			matchedRules: ['paypal-receipts']
		}
	},
	{
		id: 'demo-receipt-7',
		conversationId: 'demo-conv-receipt-7',
		subject: 'Spotify Premium - Receipt for $10.99',
		bodyPreview: 'Thanks for being a Premium member. Your monthly subscription has been renewed. Next billing: Dec 15...',
		from: { emailAddress: { name: 'Spotify', address: 'no-reply@spotify.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: daysAgo(7),
		isRead: true,
		hasAttachments: false,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'receipts_invoices',
			overlayTags: [],
			confidence: 0.99,
			reasonCode: 'SUBSCRIPTION_RECEIPT',
			reasonText: 'Subscription receipt detected',
			signals: { senderDomain: 'spotify.com', subjectKeywords: ['receipt', 'premium'] },
			matchedRules: ['subscription-receipts']
		}
	},
	{
		id: 'demo-receipt-8',
		conversationId: 'demo-conv-receipt-8',
		subject: 'Your Target order has been delivered - $87.23',
		bodyPreview: 'Great news! Your Target order has been delivered. Order total: $87.23. Items: Household essentials...',
		from: { emailAddress: { name: 'Target', address: 'orders@target.com' } },
		toRecipients: [{ emailAddress: { name: 'Tyler Granlund', address: 'tyler@example.com' } }],
		ccRecipients: [],
		receivedDateTime: hoursAgo(18),
		isRead: true,
		hasAttachments: false,
		importance: 'normal',
		flag: { flagStatus: 'notFlagged' },
		classification: {
			bucket: 'receipts_invoices',
			overlayTags: [],
			confidence: 0.98,
			reasonCode: 'DELIVERY_CONFIRMED',
			reasonText: 'Delivery confirmation detected',
			signals: { senderDomain: 'target.com', subjectKeywords: ['order', 'delivered'] },
			matchedRules: ['target-receipts']
		}
	}
];

/** Demo receipt stats */
export const demoReceiptStats = {
	total: 67,
	thisMonth: 12,
	totalAmount: 5038.69
};

// =============================================================================
// DASHBOARD CONVENIENCE EXPORTS
// =============================================================================

// These provide direct access to demo data for dashboard components
export const demoUrgentMessages = demoDailyBrief.urgent;
export const demoActionMessages = demoDailyBrief.actionRequired;
export const demoWaitingMessages = demoDailyBrief.waitingOn;
export const demoBucketSummaries = demoDailyBrief.bucketSummary;
export const demoTotalUnread = demoDailyBrief.totalUnread;
