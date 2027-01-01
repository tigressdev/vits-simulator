// The only way to the server. Every simulation rule lives there; this file carries requests and answers.
export class Problem extends Error {
  constructor(status, body) { super(body.error || 'The city is not answering.'); this.status = status; this.body = body }
}
export async function call(method, path, body) {
  let r
  try {
    r = await fetch(path, { method, credentials: 'same-origin', headers: method === 'GET' ? {} : { 'Content-Type': 'application/json' }, body: method === 'GET' ? undefined : JSON.stringify(body || {}) })
  } catch { throw new Problem(0, { error: 'There is no connection with Port-Lune. Nothing was lost.' }) }
  let data = {}
  try { data = await r.json() } catch { /* an empty or foreign answer becomes the generic message */ }
  if (!r.ok) throw new Problem(r.status, data)
  return data
}
export const get = path => call('GET', path)
export const post = (path, body) => call('POST', path, body)
export const del = (path, body) => call('DELETE', path, body)
