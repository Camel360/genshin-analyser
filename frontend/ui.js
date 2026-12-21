export const escape = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[char]));
export const avatar = (c, size = '') => `<span class="avatar ${escape(c.element.toLowerCase())} ${size}" aria-hidden="true">${escape(c.name.split(' ').map(part => part[0]).join('').slice(0, 2))}</span>`;
export async function api(path, options) {
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : `Request failed (${response.status}). Check the local server.`);
  return data;
}
