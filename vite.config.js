import { defineConfig } from 'vite';
import { catalogPlugin, cspPlugin } from './build/vite-plugins.js';

// base = repo name so the build works on GitHub Pages (/kunooz-alsharq-portfolio/).
// All internal links are relative, so pages work under either base.
export default defineConfig({
  base: process.env.GITHUB_PAGES ? '/kunooz-alsharq-portfolio/' : '/',
  plugins: [catalogPlugin(), cspPlugin()],
  build: { sourcemap: false },
});
