import adapterNode from '@sveltejs/adapter-node';
import adapterAuto from '@sveltejs/adapter-auto';
import adapterVercel from '@sveltejs/adapter-vercel';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

// Detect deployment environment
const isVercel = process.env.VERCEL === '1';
const isDocker = process.env.USE_NODE_ADAPTER === 'true';

/** @type {import('@sveltejs/kit').Config} */
const config = {
	preprocess: vitePreprocess(),

	kit: {
		adapter: isVercel 
			? adapterVercel() 
			: isDocker 
				? adapterNode({ out: 'build' }) 
				: adapterAuto(),
		alias: {
			$lib: './src/lib',
			$components: './src/lib/components',
			$stores: './src/lib/stores',
			$utils: './src/lib/utils',
			$types: './src/lib/types',
			$auth: './src/lib/auth',
			$api: './src/lib/api'
		}
	}
};

export default config;
