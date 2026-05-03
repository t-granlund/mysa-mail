<script lang="ts">
	import './launch.css';

	const pillars = [
		{
			title: 'Briefing OS',
			detail:
				'Daily intelligence stitched from mail, calendar, todos, approvals, and operational context.',
			metric: 'DBOS-backed',
			accent: 'from-sky-400 to-cyan-300'
		},
		{
			title: 'Attention Engine',
			detail:
				'Triage queues, confidence scoring, undoable decisions, and review flows built for high-signal inbox work.',
			metric: 'Human-in-loop',
			accent: 'from-violet-400 to-fuchsia-300'
		},
		{
			title: 'Operational Memory',
			detail:
				'Runs, decisions, changelog entries, and subscriptions are captured so the assistant gets safer over time.',
			metric: 'Auditable',
			accent: 'from-amber-300 to-orange-400'
		}
	];

	const architecture = [
		{
			tier: 'Experience Layer',
			stack: 'SvelteKit · Playwright · Theme + keyboard systems',
			notes:
				'Fast app shell, demo-mode smoke coverage, command palette, undo surface, and launch-grade docs.'
		},
		{
			tier: 'API Layer',
			stack: 'FastAPI · route contracts · security headers · rate limits',
			notes:
				'Typed dependency seams, briefing routes, websocket events, and staged integration gates.'
		},
		{
			tier: 'Workflow Layer',
			stack: 'DBOS · scheduled workflows · approval expiry',
			notes:
				'Durable workflows for personal briefings and approval timers that survive process restarts instead of forgetting like a goldfish.'
		},
		{
			tier: 'Service Layer',
			stack: 'Graph · CalDAV · providers · storage adapters',
			notes:
				'External integrations kept behind service boundaries so product flows are testable and swappable.'
		}
	];

	const gates = [
		{ label: 'Backend tests', value: '374 passed', tone: 'green' },
		{ label: 'Frontend E2E', value: '15 passed', tone: 'blue' },
		{ label: 'Svelte check', value: '0 warnings', tone: 'violet' },
		{ label: 'Repo MyPy debt', value: '106 remaining', tone: 'amber' }
	];

	const roadmap = [
		'Make repo-wide MyPy a real gate, one package at a time.',
		'Reconcile calendar API route contracts with the active CalendarService surface.',
		'Reduce frontend lint warnings without muting useful security/a11y signal.',
		'Split oversized modules only where cohesion improves, not because line-count cosplay.'
	];
</script>

<svelte:head>
	<title>Mysa Mail Launch Guide | Product + Technical Brief</title>
	<meta
		name="description"
		content="A launch-grade technical guide for Mysa Mail: personal briefing, triage, durable workflows, and integration gates."
	/>
</svelte:head>

<section class="launch-page" aria-labelledby="launch-title">
	<div class="aurora aurora-one"></div>
	<div class="aurora aurora-two"></div>
	<div class="grid-glow"></div>

	<div class="content-shell">
		<header class="hero-panel">
			<div class="eyebrow">
				<span class="pulse-dot"></span>
				Mysa Mail Technical Preview · Develop Build
			</div>

			<div class="hero-grid">
				<div class="hero-copy">
					<p class="kicker">Personal operations, redesigned.</p>
					<h1 id="launch-title">Your inbox just learned how to brief the room.</h1>
					<p class="hero-text">
						Mysa Mail is evolving from email client into a personal operating layer: daily
						briefings, durable workflows, decision history, inbox triage, and service seams that are
						finally getting typed instead of “trusted” like that one production script nobody wants
						to discuss.
					</p>

					<div class="hero-actions" aria-label="Primary review actions">
						<a class="primary-action" href="/">Open dashboard</a>
						<a class="secondary-action" href="#technical-guide">Read technical guide</a>
					</div>
				</div>

				<div class="device-card" aria-label="Product preview card">
					<div class="device-topbar">
						<span></span><span></span><span></span>
					</div>
					<div class="orbital-core">
						<div class="halo halo-a"></div>
						<div class="halo halo-b"></div>
						<div class="core-mark">M</div>
					</div>
					<div class="mini-brief">
						<div>
							<span>Morning Brief</span>
							<strong>7 signals ready</strong>
						</div>
						<div>
							<span>Approval Queue</span>
							<strong>Durable expiry</strong>
						</div>
						<div>
							<span>Type Health</span>
							<strong>24 errors cleared</strong>
						</div>
					</div>
				</div>
			</div>
		</header>

		<section class="metrics-strip" aria-label="Current validation status">
			{#each gates as gate}
				<article class="metric-card {gate.tone}">
					<span>{gate.label}</span>
					<strong>{gate.value}</strong>
				</article>
			{/each}
		</section>

		<section class="pillar-grid" aria-label="Product pillars">
			{#each pillars as pillar}
				<article class="pillar-card">
					<div class="pillar-shine bg-gradient-to-br {pillar.accent}"></div>
					<span>{pillar.metric}</span>
					<h2>{pillar.title}</h2>
					<p>{pillar.detail}</p>
				</article>
			{/each}
		</section>

		<section id="technical-guide" class="guide-panel">
			<div class="section-heading">
				<p>Technical Guide</p>
				<h2>Built like a product. Explained like an architecture review.</h2>
			</div>

			<div class="architecture-stack">
				{#each architecture as layer, index}
					<article class="architecture-row">
						<div class="layer-index">0{index + 1}</div>
						<div>
							<h3>{layer.tier}</h3>
							<strong>{layer.stack}</strong>
							<p>{layer.notes}</p>
						</div>
					</article>
				{/each}
			</div>
		</section>

		<section class="briefing-panel">
			<div>
				<p class="panel-label">What shipped into the integration line</p>
				<h2>Durable personal briefing foundation.</h2>
				<p>
					The current develop line includes DBOS-backed briefing infrastructure, CalDAV todo
					integration seams, storage for briefing runs, CLI/API access points, and scheduled
					workflow coverage. Translation: the assistant can start behaving like an actual
					operational teammate, not just a chat box with a calendar allergy.
				</p>
			</div>
			<div class="briefing-glass">
				<span>Next briefing run</span>
				<strong>Ready for review</strong>
				<ul>
					<li>Email signals classified</li>
					<li>Calendar/todo context plumbed</li>
					<li>Approval workflows persisted</li>
					<li>Quality gates documented</li>
				</ul>
			</div>
		</section>

		<section class="roadmap-panel">
			<div class="section-heading compact">
				<p>Reality Check</p>
				<h2>The sky is the limit. The backlog is the floor.</h2>
			</div>
			<div class="roadmap-list">
				{#each roadmap as item}
					<div class="roadmap-item">
						<span></span>
						<p>{item}</p>
					</div>
				{/each}
			</div>
		</section>
	</div>
</section>
