import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig({
	plugins: [sveltekit()],
	server: {
		port: 5173,
		strictPort: false,
		host: true
	},
	preview: {
		port: 4173
	},
	optimizeDeps: {
		// PERF: Exclude lucide-svelte from pre-bundling to reduce dev server memory
		exclude: ['lucide-svelte']
	},
	build: {
		target: 'esnext',
		// SECURITY: Disable source maps in production to prevent code exposure
		sourcemap: process.env.NODE_ENV !== 'production',
		rollupOptions: {
			output: {
				// PERF: Bundle lucide-icons into separate chunk to reduce main bundle size
				manualChunks: {
					'lucide-icons': ['lucide-svelte']
				}
			}
		}
	}
});
