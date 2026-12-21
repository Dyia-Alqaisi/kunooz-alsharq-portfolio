// Fetch only nearby models. Release each buffer after parsing starts.
export async function getBuffer(url) {
  const response = await fetch(url, { priority: 'low' });
  if (!response.ok) throw new Error(`${response.status} ${url}`);
  return response.arrayBuffer();
}
