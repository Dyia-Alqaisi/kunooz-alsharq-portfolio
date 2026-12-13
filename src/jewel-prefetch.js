// Early, low-priority downloads for the card 3D models (no Three.js here, so it costs nothing to import).
// main.js starts these while the intro loader plays; card-jewels.js later takes the same promises,
// so each file is fetched once and is usually already in memory when the visitor reaches the cards.

const buffers = new Map();

/** The model's bytes: the download already in flight, or a new one. A failed download is forgotten so it can be retried. */
export function getBuffer(url) {
  if (!buffers.has(url)) {
    const p = fetch(url, { priority: 'low' }).then((r) => {
      if (!r.ok) throw new Error(`${r.status} ${url}`);
      return r.arrayBuffer();
    });
    p.catch(() => buffers.delete(url));
    buffers.set(url, p);
  }
  return buffers.get(url);
}

/** Download models two at a time in the given order. */
export function prefetchJewels(urls) {
  const queue = [...urls];
  const run = () => {
    const url = queue.shift();
    if (url) getBuffer(url).catch(() => {}).finally(run);
  };
  run();
  run();
}
