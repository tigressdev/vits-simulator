// What the player asks for: interactions with one person, the queue, and the way across the city.
import { h, button, tap, kicker, note, portrait, sheet, close, svg } from './ui.js'
import { S, go, send, page, person, autonomy } from './app.js'
import { outcome } from './pages.js'

const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
const span = m => m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ''}`
export const meet = id => go(`play/${S.slot}/interact/${id}`)
export const interact = p => button(`Interact with ${p.name}`, () => meet(p.id), 'wine main')

/** Ask for something now, or put it at the end of the queue. */
export async function want(command, now) {
  const done = await send({ ...command, now })
  if (done) window.scrollTo({ top: 0, behavior: calm() })
  return done
}
/** The small button that adds something to the queue without letting time pass. */
export const later = (label, onclick) => tap({ class: 'plus', 'aria-label': `Add to the queue: ${label}`, onclick }, '+')

// -- one person ---------------------------------------------------------------------------------------------------------------
function choose(title, choices, then) {
  if (choices.length < 2) return then(choices[0] ? choices[0].via : '')
  sheet(title, [h('h2', {}, title), choices.map(c => tap({ class: 'option', onclick: () => { close(); then(c.via) } }, h('b', {}, c.label), c.note && h('small', {}, c.note)))])
}
function move(r, id, shared) {
  const why = r.reason === shared ? '' : r.reason || r.hint
  const start = now => choose(r.label, r.choices, via => want({ type: 'intend', what: r.id, target: id, via }, now))
  const facts = [r.whenName && !r.reason.includes(r.whenName) && r.whenName || !r.whenName && r.travel > 0 && `${span(r.travel)} away`, r.minutes > 0 && `about ${span(r.minutes)}`].filter(Boolean).join(' · ')
  const text = h('span', {}, h('b', {}, r.label), h('span', { class: 'state ' + r.state }, r.stateName), facts && r.can && h('small', {}, facts), why && h('small', {}, why), r.warning && h('small', { class: 'warn' }, r.warning), !r.can && why && r.instead && h('small', { class: 'instead' }, `Instead: ${r.instead}`))
  return r.can ? h('div', { class: 'actrow' }, tap({ class: 'act', onclick: () => start(r.can === 'now') }, text), r.can === 'now' && later(r.label, () => start(false))) : h('div', { class: 'act off' }, text)
}
/** A reason that holds for most of a group is said once. */
function group(g, id) {
  const count = {}
  for (const x of g.moves) if (x.reason) count[x.reason] = (count[x.reason] || 0) + 1
  const shared = Object.keys(count).find(k => count[k] > 2)
  return h('div', { class: 'acts' }, shared && h('p', { class: 'note' }, shared), [...g.moves].sort((a, b) => !a.can - !b.can).map(x => move(x, id, shared)))
}
function way(p, id) {
  const start = () => choose(p.label, p.choices, via => want({ type: 'intend', what: p.what, target: p.what === 'attend' ? '' : id, via: p.via || via }, p.can === 'now'))
  return tap({ class: 'option', onclick: start }, h('b', {}, p.label), h('small', {}, p.note))
}
export async function interaction(id) {
  const r = await page('interact/' + id), p = r.person, me = r.me, open = S.filter.move || ''
  const first = (r.groups.find(g => g.name === open) || r.groups.find(g => g.open) || { name: '' }).name
  return [h('div', { class: 'back' }, tap({ onclick: () => go(`play/${S.slot}/person/${id}`) }, `‹ ${p.name}’s page`)),
    h('section', { class: 'hero pair' }, h('div', { class: 'faces' }, portrait(me), portrait(p)), h('h1', {}, `${me.name} and ${p.name}`),
      h('p', { class: 'now' }, r.here ? `${p.name} is here.` : r.met ? `${p.name} is somewhere else.` : `${me.name} and ${p.name} have never met.`), r.work && note(`${p.name} works ${r.work}.`),
      note(r.contact === 'phone' ? `${me.name} has the number.` : r.contact === 'address' ? `${me.name} knows the address.` : `${me.name} has no number and no address for ${p.name}.`)),
    r.locked ? h('section', { class: 'call' }, h('h2', {}, `${me.name} is living alone`), h('p', {}, 'Take part to choose what happens next. Nobody else stops living their own life.'), button('Take part', autonomy, 'wine'))
      : [outcome(), queue(true),
        !r.here && r.paths.length > 0 && h('section', { class: 'ways' }, h('h2', {}, r.met ? `Ways to reach ${p.name}` : `Ways to meet ${p.name}`), r.paths.map(x => way(x, id))),
        h('section', { class: 'menu' }, h('h2', {}, `What to do with ${p.name}`), note(`${p.name} decides how to answer. A yes is never certain.`),
          r.groups.map(g => h('details', { open: g.name === first, ontoggle: e => { if (e.target.open) S.filter.move = g.name } }, h('summary', {}, g.name, h('small', {}, g.open ? `${g.open} of ${g.moves.length}` : 'not yet')), group(g, id))))],
    r.learned.length > 0 && h('section', { class: 'paper' }, h('h2', {}, `What ${p.name} has told ${me.name}`), h('ul', { class: 'memories' }, r.learned.map(x => h('li', {}, h('p', {}, x.text)))))]
}

// -- the queue --------------------------------------------------------------------------------------------------------------------
const MARK = { travelling: '→', together: '♥', alone: '•', waiting: '…' }
export function queue(short = false) {
  const q = S.game.queue, n = q.now, me = S.game.life.person
  if (S.game.settings.autonomy === 'autonomous' || short && !q.items.length) return null
  const lead = (x, i) => x.active || !i
  const tools = (x, first) => h('div', { class: 'row tools' }, first && button('See it through', () => want({ type: 'carry', item: x.id }), 'small'), x.up && tap({ class: 'tool', 'aria-label': `Earlier: ${x.label}`, onclick: () => send({ type: 'reorder', item: x.id, up: true }) }, '↑'), x.down && tap({ class: 'tool', 'aria-label': `Later: ${x.label}`, onclick: () => send({ type: 'reorder', item: x.id, up: false }) }, '↓'), tap({ class: 'tool', 'aria-label': `Cancel: ${x.label}`, onclick: () => send({ type: 'cancel', item: x.id }) }, '×'))
  const item = (x, i) => h('li', { class: x.active ? 'on' : '' }, h('span', { class: 'nr', 'aria-hidden': 'true' }, i + 1), h('div', {}, h('b', {}, x.label), h('span', { class: 'state ' + (x.active ? 'now' : 'later') }, x.state), x.minutes > 0 && h('small', { class: 'eta' }, `about ${span(x.minutes)}`), x.text && h('small', {}, x.text),
    lead(x, i) && tools(x, true)), !lead(x, i) && tools(x))
  return h('section', { class: 'queue paper' }, h('h2', {}, 'In the queue'),
    h('div', { class: 'doing ' + n.phase }, h('i', { 'aria-hidden': 'true' }, MARK[n.phase]), h('span', {}, h('b', {}, n.phaseName), h('small', {}, `${n.doing}${n.until ? ` until ${n.until}` : ''}`)), n.canStop && !q.items.some(x => x.active) && tap({ class: 'tool', 'aria-label': 'Stop what is happening now', onclick: () => send({ type: 'stop' }) }, '×')),
    q.items.length ? h('ol', {}, q.items.map(item)) : note(`Nothing asked for. ${me.name} follows their own mind. Tap an action to do it now, or + to add it here.`),
    !short && [h('div', { class: 'row' }, button('Go somewhere', () => go(`play/${S.slot}/city`)), button('See somebody', () => go(`play/${S.slot}/ties`))),
      q.done.length > 0 && h('details', { open: S.filter.done || null, ontoggle: e => { S.filter.done = e.target.open } }, h('summary', {}, 'What came of the last ones', h('small', {}, q.done.length)), h('ul', { class: 'past' }, q.done.map(d => h('li', {}, h('b', {}, d.label), h('span', { class: 'state ' + d.result }, d.resultName), h('small', {}, `${d.when.weekday} ${d.when.time}${d.text ? ' · ' + d.text : ''}`)))))])
}

// -- the city -----------------------------------------------------------------------------------------------------------------------
function map(places) {
  const pin = (p, i) => {
    const g = svg('g', { class: `pin ${p.kind}${p.here ? ' here' : ''}${p.can ? '' : ' shut'}` }, svg('circle', { cx: p.x * 3.6, cy: p.y * 2.5, r: 9 }), svg('text', { x: p.x * 3.6, y: p.y * 2.5 + 3.6 }, i + 1))
    g.addEventListener('click', () => { const row = document.getElementById('at-' + p.id.replace('.', '-')); row.closest('details').open = true; row.scrollIntoView({ block: 'center', behavior: calm() }); row.classList.add('found'); setTimeout(() => row.classList.remove('found'), 1600) })
    return g
  }
  return h('div', { class: 'map', 'aria-hidden': 'true' }, svg('svg', { viewBox: '0 0 360 240' }, svg('path', { class: 'sea', d: 'M0 196c40-14 74 6 112 2s70-20 112-10 86 12 136-8v60H0z' }), svg('path', { class: 'rail', d: 'M360 120 262 146 200 92 0 60' }), places.map(pin)))
}
export async function city() {
  const r = await page('city'), me = r.me, warned = (r.places.find(p => p.warning) || {}).warning, here = r.places.find(p => p.here)
  const travel = p => now => want({ type: 'intend', what: 'go', place: p.id }, now)
  const row = p => {
    const text = h('span', {}, h('b', {}, h('i', { class: 'pinned', 'aria-hidden': 'true' }, r.places.indexOf(p) + 1), p.name), p.here ? h('span', { class: 'state now' }, 'You are here') : h('small', {}, [p.can && `${span(p.travel)} away`, p.hours].filter(Boolean).join(' · ')), p.reason && !p.here && h('small', {}, p.reason), p.known.length > 0 && h('small', {}, `${p.kind === 'public' ? 'Works here' : 'Lives here'}: ${p.known.map(k => person(k).name).join(', ')}`))
    return h('div', { class: 'actrow', id: 'at-' + p.id.replace('.', '-') }, p.can ? [tap({ class: 'act', onclick: () => travel(p)(true) }, text), later('Go to ' + p.name, () => travel(p)(false))] : h('div', { class: 'act off' }, text))
  }
  const group = (name, list, open) => list.length > 0 && h('details', { open }, h('summary', {}, name, h('small', {}, list.length)), h('div', { class: 'acts' }, list.map(row)))
  return [h('h1', {}, 'Port-Lune'), note(here ? `${me.name} is ${here.at}.` : `${me.name} is on the way.`),
    r.locked ? h('section', { class: 'call' }, h('h2', {}, `${me.name} is living alone`), button('Take part', autonomy, 'wine')) : [outcome(), queue(true)],
    map(r.places), !r.locked && warned && h('p', { class: 'warn' }, warned),
    !r.locked && h('section', { class: 'menu' }, group('Around the city', r.places.filter(p => p.kind === 'public'), true), group('Home', r.places.filter(p => p.kind === 'home'), true), group('Other households', r.places.filter(p => p.kind === 'house'), false)),
    h('section', {}, h('h2', {}, 'Announced'), r.events.length ? r.events.map(e => h('article', { class: 'story' }, h('h3', {}, e.label), h('p', {}, `${e.when} until ${e.until} · ${e.where}`), !r.locked && (e.queued ? button('In the queue · take it out', () => send({ type: 'cancel', item: e.queued }), 'quiet') : button('Attend', () => want({ type: 'intend', what: 'attend', via: e.id }, false))))) : note('Nothing is announced for the next days.'))]
}
