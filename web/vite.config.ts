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
	build: {
		target: 'esnext',
		// SECURITY: Disable source maps in production to prevent code exposure
		sourcemap: process.env.NODE_ENV !== 'production'
	}
});
