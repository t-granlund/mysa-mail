#!/usr/bin/env npx ts-node
/**
 * QA Checklist - Automated E2E Verification Script
 * 
 * Run with: npx ts-node scripts/qa-checklist.ts
 * 
 * This script performs static analysis to verify all key changes are in place.
 * No runtime testing - just file content verification.
 */

import * as fs from 'fs';
import * as path from 'path';
import { fileURLToPath } from 'url';

// ESM compatibility: get __dirname equivalent
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// =============================================================================
// Types
// =============================================================================

interface CheckResult {
	name: string;
	passed: boolean;
	details?: string;
	error?: string;
}

interface CheckSection {
	title: string;
	results: CheckResult[];
}

// =============================================================================
// Utility Functions
// =============================================================================

const ROOT = path.resolve(__dirname, '..');

function resolvePath(relativePath: string): string {
	return path.join(ROOT, relativePath);
}

function fileExists(relativePath: string): boolean {
	return fs.existsSync(resolvePath(relativePath));
}

function readFile(relativePath: string): string | null {
	try {
		return fs.readFileSync(resolvePath(relativePath), 'utf-8');
	} catch {
		return null;
	}
}

function fileContains(relativePath: string, searchString: string): boolean {
	const content = readFile(relativePath);
	return content ? content.includes(searchString) : false;
}

function searchInDirectory(dir: string, pattern: RegExp, extensions: string[] = ['.ts', '.svelte']): string[] {
	const matches: string[] = [];
	const fullDir = resolvePath(dir);
	
	if (!fs.existsSync(fullDir)) return matches;
	
	function walk(currentDir: string) {
		const entries = fs.readdirSync(currentDir, { withFileTypes: true });
		
		for (const entry of entries) {
			const fullPath = path.join(currentDir, entry.name);
			
			if (entry.isDirectory() && !entry.name.startsWith('.') && entry.name !== 'node_modules') {
				walk(fullPath);
			} else if (entry.isFile() && extensions.some(ext => entry.name.endsWith(ext))) {
				const content = fs.readFileSync(fullPath, 'utf-8');
				if (pattern.test(content)) {
					matches.push(path.relative(ROOT, fullPath));
				}
			}
		}
	}
	
	walk(fullDir);
	return matches;
}

// =============================================================================
// Check Functions
// =============================================================================

function checkCriticalFilesExist(): CheckResult[] {
	const criticalFiles = [
		'src/lib/components/ui/Icon.svelte',
		'src/lib/components/ui/Modal.svelte',
		'src/lib/components/error/DemoModeBanner.svelte',
		'src/lib/components/error/index.ts',
		'src/lib/keyboard/shortcuts.ts',
		'src/lib/keyboard/handler.ts',
		'src/lib/stores/theme.ts',
		'src/lib/api/client.ts',
		'src/lib/api/demoData.ts',
		'src/routes/(app)/+layout.svelte',
		'src/routes/(app)/+page.svelte',
		'src/routes/(app)/triage/+page.svelte',
		'src/routes/(app)/messages/[id]/+page.svelte',
		'src/routes/(app)/rules/+page.svelte',
		'src/routes/(app)/subscriptions/+page.svelte',
		'src/routes/(app)/automations/+page.svelte',
		'src/routes/(app)/changelog/+page.svelte',
		'src/routes/(app)/search/+page.svelte',
	];

	return criticalFiles.map(file => ({
		name: `File exists: ${file}`,
		passed: fileExists(file),
		error: fileExists(file) ? undefined : 'File not found'
	}));
}

function checkNoNativeConfirm(): CheckResult {
	// Search for native confirm() calls (excluding comments and strings)
	// Pattern: confirm( at word boundary, not preceded by // or in a string
	const matches = searchInDirectory('src', /(?<!\w)confirm\s*\(/g);
	
	// Filter out false positives (comments, string literals, etc.)
	const realMatches = matches.filter(file => {
		const content = readFile(file) || '';
		const lines = content.split('\n');
		
		return lines.some(line => {
			// Skip comments
			if (line.trim().startsWith('//') || line.trim().startsWith('*')) return false;
			// Skip strings and function definitions
			if (line.includes('function confirm') || line.includes('const confirm')) return false;
			// Check for actual confirm( usage
			return /(?<!\w)confirm\s*\(/.test(line) && !line.includes('//');
		});
	});

	return {
		name: 'No native confirm() calls',
		passed: realMatches.length === 0,
		details: realMatches.length === 0 
			? 'All confirmations use Modal component' 
			: undefined,
		error: realMatches.length > 0 
			? `Found confirm() in: ${realMatches.join(', ')}` 
			: undefined
	};
}

function checkDemoModeBannerImports(): CheckResult[] {
	const keyPages = [
		{ file: 'src/routes/(app)/+layout.svelte', name: 'App Layout' },
		{ file: 'src/routes/(app)/+page.svelte', name: 'Dashboard' },
		{ file: 'src/routes/(app)/triage/+page.svelte', name: 'Triage' },
		{ file: 'src/routes/(app)/messages/[id]/+page.svelte', name: 'Message Detail' },
	];

	return keyPages.map(({ file, name }) => {
		const hasImport = fileContains(file, 'DemoModeBanner');
		return {
			name: `DemoModeBanner in ${name}`,
			passed: hasImport,
			details: hasImport ? 'Import found' : undefined,
			error: hasImport ? undefined : 'DemoModeBanner not imported'
		};
	});
}

function checkIconNameExport(): CheckResult {
	const iconFile = readFile('src/lib/components/ui/Icon.svelte');
	const hasExport = iconFile?.includes('export type IconName =');
	
	return {
		name: 'IconName type exported from Icon.svelte',
		passed: !!hasExport,
		details: hasExport ? 'Type export found in module context' : undefined,
		error: hasExport ? undefined : 'IconName type not exported'
	};
}

function checkThemeStoreExists(): CheckResult {
	const themeStore = readFile('src/lib/stores/theme.ts');
	const hasTheme = themeStore?.includes('themeStore') && themeStore?.includes('setTheme');
	
	return {
		name: 'Theme store properly configured',
		passed: !!hasTheme,
		details: hasTheme ? 'Theme store with setTheme found' : undefined,
		error: hasTheme ? undefined : 'Theme store missing or incomplete'
	};
}

function checkKeyboardShortcuts(): CheckResult[] {
	const shortcutsFile = readFile('src/lib/keyboard/shortcuts.ts');
	
	const expectedShortcuts = [
		{ key: "'g d'", desc: 'Go to Dashboard' },
		{ key: "'g t'", desc: 'Go to Triage' },
		{ key: "'Ctrl+k'", desc: 'Command palette' },
		{ key: "'?'", desc: 'Show shortcuts' },
		{ key: "'/'", desc: 'Focus search' },
		{ key: "'Ctrl+z'", desc: 'Undo' },
	];

	return expectedShortcuts.map(({ key, desc }) => ({
		name: `Keyboard shortcut: ${key} (${desc})`,
		passed: shortcutsFile?.includes(key) ?? false,
		error: shortcutsFile?.includes(key) ? undefined : `Shortcut ${key} not found`
	}));
}

function checkErrorComponentsExport(): CheckResult {
	const indexFile = readFile('src/lib/components/error/index.ts');
	const exports = [
		'DemoModeBanner',
		'ErrorBoundary',
		'ErrorDisplay',
		'NetworkError',
		'OfflineBanner'
	];
	
	const missingExports = exports.filter(exp => !indexFile?.includes(exp));
	
	return {
		name: 'Error components properly exported',
		passed: missingExports.length === 0,
		details: missingExports.length === 0 ? 'All error components exported' : undefined,
		error: missingExports.length > 0 ? `Missing exports: ${missingExports.join(', ')}` : undefined
	};
}

function checkUndoSystem(): CheckResult {
	const undoManager = readFile('src/lib/undo/undoManager.ts');
	const undoIndex = readFile('src/lib/undo/index.ts');
	
	// Check for key undo system components
	const hasUndoableAction = undoManager?.includes('UndoableAction');
	const hasUndoStore = undoManager?.includes('undoStack') || undoManager?.includes('undoStore');
	const hasSetupShortcut = undoIndex?.includes('setupGlobalUndoShortcut');
	const hasUndo = hasUndoableAction && (hasUndoStore || hasSetupShortcut);
	
	return {
		name: 'Undo system implemented',
		passed: !!hasUndo,
		details: hasUndo ? 'UndoManager with UndoableAction found' : undefined,
		error: hasUndo ? undefined : 'Undo system missing or incomplete'
	};
}

function checkAccessibilityProvider(): CheckResult {
	const a11yProvider = fileExists('src/lib/components/shared/A11yProvider.svelte');
	const liveRegion = fileExists('src/lib/components/shared/LiveRegion.svelte');
	const skipLink = fileExists('src/lib/components/shared/SkipLink.svelte');
	
	return {
		name: 'Accessibility components exist',
		passed: a11yProvider && liveRegion && skipLink,
		details: a11yProvider && liveRegion && skipLink ? 'A11yProvider, LiveRegion, SkipLink found' : undefined,
		error: !a11yProvider || !liveRegion || !skipLink ? 'Missing accessibility components' : undefined
	};
}

// =============================================================================
// Report Generation
// =============================================================================

const COLORS = {
	reset: '\x1b[0m',
	green: '\x1b[32m',
	red: '\x1b[31m',
	yellow: '\x1b[33m',
	cyan: '\x1b[36m',
	bold: '\x1b[1m',
	dim: '\x1b[2m',
};

function printHeader(title: string) {
	console.log('');
	console.log(`${COLORS.bold}${COLORS.cyan}${'═'.repeat(60)}${COLORS.reset}`);
	console.log(`${COLORS.bold}${COLORS.cyan}  ${title}${COLORS.reset}`);
	console.log(`${COLORS.bold}${COLORS.cyan}${'═'.repeat(60)}${COLORS.reset}`);
	console.log('');
}

function printSection(section: CheckSection) {
	console.log(`${COLORS.bold}📋 ${section.title}${COLORS.reset}`);
	console.log(`${COLORS.dim}${'─'.repeat(50)}${COLORS.reset}`);
	
	for (const result of section.results) {
		const icon = result.passed ? `${COLORS.green}✓${COLORS.reset}` : `${COLORS.red}✗${COLORS.reset}`;
		const name = result.passed ? result.name : `${COLORS.red}${result.name}${COLORS.reset}`;
		
		console.log(`  ${icon} ${name}`);
		
		if (result.details) {
			console.log(`    ${COLORS.dim}${result.details}${COLORS.reset}`);
		}
		if (result.error) {
			console.log(`    ${COLORS.red}↳ ${result.error}${COLORS.reset}`);
		}
	}
	
	console.log('');
}

function printSummary(sections: CheckSection[]) {
	const allResults = sections.flatMap(s => s.results);
	const passed = allResults.filter(r => r.passed).length;
	const failed = allResults.filter(r => !r.passed).length;
	const total = allResults.length;
	
	console.log(`${COLORS.bold}${'═'.repeat(60)}${COLORS.reset}`);
	console.log(`${COLORS.bold}  SUMMARY${COLORS.reset}`);
	console.log(`${COLORS.bold}${'═'.repeat(60)}${COLORS.reset}`);
	console.log('');
	
	const passRate = Math.round((passed / total) * 100);
	const bar = '█'.repeat(Math.floor(passRate / 5)) + '░'.repeat(20 - Math.floor(passRate / 5));
	
	console.log(`  ${COLORS.green}Passed:${COLORS.reset} ${passed}`);
	console.log(`  ${COLORS.red}Failed:${COLORS.reset} ${failed}`);
	console.log(`  ${COLORS.cyan}Total:${COLORS.reset}  ${total}`);
	console.log('');
	console.log(`  [${passRate >= 80 ? COLORS.green : passRate >= 50 ? COLORS.yellow : COLORS.red}${bar}${COLORS.reset}] ${passRate}%`);
	console.log('');
	
	if (failed === 0) {
		console.log(`  ${COLORS.green}${COLORS.bold}🎉 All checks passed! Ready for UAT.${COLORS.reset}`);
	} else {
		console.log(`  ${COLORS.yellow}${COLORS.bold}⚠️  ${failed} check(s) need attention.${COLORS.reset}`);
	}
	
	console.log('');
	
	return failed === 0;
}

// =============================================================================
// Main
// =============================================================================

function main() {
	printHeader('🐶 Mysa Mail QA Checklist');

	const sections: CheckSection[] = [
		{
			title: 'Critical Files',
			results: checkCriticalFilesExist()
		},
		{
			title: 'UI Patterns',
			results: [
				checkNoNativeConfirm(),
				checkIconNameExport(),
				checkErrorComponentsExport(),
			]
		},
		{
			title: 'Demo Mode',
			results: checkDemoModeBannerImports()
		},
		{
			title: 'Features',
			results: [
				checkThemeStoreExists(),
				checkUndoSystem(),
				checkAccessibilityProvider(),
			]
		},
		{
			title: 'Keyboard Shortcuts',
			results: checkKeyboardShortcuts()
		},
	];

	for (const section of sections) {
		printSection(section);
	}

	const success = printSummary(sections);
	process.exit(success ? 0 : 1);
}

main();
