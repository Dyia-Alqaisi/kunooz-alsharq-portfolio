import fs from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { generatePages, loadCatalog, renderHomeCards, renderSocial, stillPath } from './catalog.js';

// Content Security Policy. Only our own scripts run; fonts from Google Fonts.
// Injected at build time only (Vite's dev server needs inline styles for HMR).
// frame-ancestors / HSTS can't be set from a <meta>; they live in public/_headers.
export const CSP = [
  "default-src 'self'",
  // wasm-unsafe-eval + blob workers: the Draco decoder that unpacks the 3D card models
  "script-src 'self' 'wasm-unsafe-eval'",
  "worker-src 'self' blob:",
  "style-src 'self' https://fonts.googleapis.com",
  "font-src 'self' https://fonts.gstatic.com",
  "img-src 'self' data:",
  "connect-src 'self'",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  'upgrade-insecure-requests',
].join('; ');

// The admin page (Sveltia CMS) talks to the GitHub API and the login helper on
// Cloudflare Workers, previews uploaded photos as blob: URLs, and loads its
// Arabic UI text from unpkg. It gets its own, wider policy; the public site keeps CSP.
export const ADMIN_CSP = [
  "default-src 'self'",
  "script-src 'self'",
  "style-src 'self' 'unsafe-inline'",
  "font-src 'self' https://cdn.jsdelivr.net",
  "img-src 'self' blob: data: https://avatars.githubusercontent.com https://raw.githubusercontent.com",
  "media-src blob:",
  "frame-src blob:",
  "worker-src blob:",
  "manifest-src blob:",
  "connect-src 'self' blob: data: https://api.github.com https://www.githubstatus.com https://unpkg.com https://*.workers.dev",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join('; ');

const isAdmin = (file = '') => /[\\/]admin[\\/]index\.html$/.test(file);

const CARDS_MARKER = '<!--catalog:cards-->';
const SOCIAL_MARKER = /<!--catalog:social:(row|nav|list)-->/g;

export function catalogPlugin() {
  let root;
  return {
    name: 'kunooz-catalog',
    config(userConfig) {
      root = path.resolve(userConfig.root ?? process.cwd());
      const { collections } = generatePages(root);
      const input = { main: path.join(root, 'index.html'), admin: path.join(root, 'admin', 'index.html') };
      for (const c of collections) input[`collection-${c.slug}`] = path.join(root, 'collections', c.slug, 'index.html');
      return { build: { rollupOptions: { input } } };
    },
    transformIndexHtml: {
      order: 'pre',
      handler(html) {
        html = html.replace(SOCIAL_MARKER, (_, variant) => renderSocial(variant));
        if (!html.includes(CARDS_MARKER)) return html;
        const { collections, pieces } = loadCatalog(root);
        const stillExists = (slug) => fs.existsSync(path.join(root, 'public', stillPath(slug)));
        // Version the still and the live model independently, even on a repeat visit.
        const version = (asset) => {
          const file = path.join(root, 'public', asset);
          if (!fs.existsSync(file)) return '';
          return '?v=' + createHash('sha256').update(fs.readFileSync(file)).digest('hex').slice(0, 12);
        };
        return html.replace(CARDS_MARKER, renderHomeCards(collections, pieces, { stillExists, version }));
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
      // frame-ancestors is ignored in a <meta>, so it is dropped there (it is in _headers).
      handler: (html, ctx) => html.replace(/<meta charset="UTF-8"\s*\/?>/i, (m) =>
        `${m}\n  <meta http-equiv="Content-Security-Policy" content="${isAdmin(ctx.filename) ? ADMIN_CSP.replace("; frame-ancestors 'none'", '') : CSP}" />` +
        '\n  <meta name="referrer" content="strict-origin-when-cross-origin" />'),
    },
  };
}
