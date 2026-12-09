import path from 'node:path';
import { generatePages, loadCatalog, renderHomeCards, renderSocial } from './catalog.js';

// Content Security Policy. Only our own scripts run; fonts from Google Fonts.
// Injected at build time only (Vite's dev server needs inline styles for HMR).
// frame-ancestors / HSTS can't be set from a <meta>; they live in public/_headers.
export const CSP = [
  "default-src 'self'",
  "script-src 'self'",
  "style-src 'self' https://fonts.googleapis.com",
  "font-src 'self' https://fonts.gstatic.com",
  "img-src 'self' data:",
  "connect-src 'self'",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  'upgrade-insecure-requests',
].join('; ');

const CARDS_MARKER = '<!--catalog:cards-->';
const SOCIAL_MARKER = /<!--catalog:social:(row|nav|list)-->/g;

export function catalogPlugin() {
  let root;
  return {
    name: 'kunooz-catalog',
    config(userConfig) {
      root = path.resolve(userConfig.root ?? process.cwd());
      const { collections } = generatePages(root);
      const input = { main: path.join(root, 'index.html') };
      for (const c of collections) input[`collection-${c.slug}`] = path.join(root, 'collections', c.slug, 'index.html');
      return { build: { rollupOptions: { input } } };
    },
    transformIndexHtml: {
      order: 'pre',
      handler(html) {
        html = html.replace(SOCIAL_MARKER, (_, variant) => renderSocial(variant));
        if (!html.includes(CARDS_MARKER)) return html;
        return html.replace(CARDS_MARKER, renderHomeCards(loadCatalog(root).collections));
      },
    },
    configureServer(server) {
      const contentDir = path.join(root, 'content');
      server.watcher.add(contentDir);
      server.watcher.on('all', (_event, file) => {
        if (!file.startsWith(contentDir)) return;
        try {
          generatePages(root);
          server.ws.send({ type: 'full-reload' });
        } catch (e) {
          server.config.logger.error(`[catalog] ${e.message}`);
        }
      });
    },
  };
}

export function cspPlugin() {
  return {
    name: 'kunooz-csp',
    apply: 'build',
    transformIndexHtml: {
      order: 'post',
      // Right after <meta charset>, before any stylesheet or script it governs.
      handler: (html) => html.replace(/<meta charset="UTF-8"\s*\/?>/i, (m) =>
        `${m}\n  <meta http-equiv="Content-Security-Policy" content="${CSP}" />` +
        '\n  <meta name="referrer" content="strict-origin-when-cross-origin" />'),
    },
  };
}
