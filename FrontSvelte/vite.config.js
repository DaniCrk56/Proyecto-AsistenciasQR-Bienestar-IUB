import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';
import adapterNode from '@sveltejs/adapter-node';
import adapterStatic from '@sveltejs/adapter-static';

const esCapacitor = process.env.CAPACITOR_BUILD === 'true';

export default defineConfig({
    plugins: [
        sveltekit({
            adapter: esCapacitor
                ? adapterStatic({
                    pages: 'dist',
                    assets: 'dist',
                    fallback: 'index.html'
                })
                : adapterNode()
        })
    ],
    server: {
        proxy: {
            '/api': 'http://localhost:8000'
        }
    }
});
