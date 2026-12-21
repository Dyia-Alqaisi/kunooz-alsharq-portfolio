// Start network work before Three.js loads. Only retain bytes until the decoder takes them.
export function prefetchJewels(grid) {
  const pending = new Map();
  const download = async (url, priority) => {
    const response = await fetch(url, { priority });
    if (!response.ok) throw new Error(`${response.status} ${url}`);
    return response.arrayBuffer();
  };
  const cards = grid.querySelectorAll('[data-card][data-model]');
  cards.forEach((card, i) => {
    const url = import.meta.env.BASE_URL + card.dataset.model;
    if (pending.has(url)) return;
    const bytes = download(url, i < 2 ? 'auto' : 'low');
    // A failed fetch may settle before the 3D module is ready. Retry on demand.
    bytes.catch(() => pending.delete(url));
    pending.set(url, bytes);
  });
  return (url) => {
    const bytes = pending.get(url);
    pending.delete(url);
    return bytes ?? download(url, 'auto');
  };
}
