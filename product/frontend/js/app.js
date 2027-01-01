// Address, session, the running game and its clock.
import { h, $, sheet, close, isOpen, toast, button, tap, kicker, clock, portrait } from './ui.js'
import { get, post, del } from './api.js'
import * as doors from './doors.js'
import * as pages from './pages.js'
import * as lab from './lab.js'

export const S = { signedIn: false, lab: false, labOn: read('lab') === 'on', slot: 0, game: null, outcome: null, playing: false, speed: read('speed') || 'normal', busy: false, cast: null, cache: new Map(), filter: {} }
export const SPEED = { slow: [15, 'Slow'], normal: [30, 'Normal'], fast: [180, 'Fast'] }
const TABS = [['life', 'Life', 'M12 3 4 9v11h5v-6h6v6h5V9z'], ['ties', 'Ties', 'M8 12a4 4 0 1 1 0-8 4 4 0 0 1 0 8zm8 1a3 3 0 1 1 0-6 3 3 0 0 1 0 6zM2 20c0-4 3-6 6-6s6 2 6 6zm13 0c0-2-.6-3.600-1.600-5 3.600-.8 7.600.8 7.600 5z'], ['houses', 'Houses', 'M4 21V8l8-5 8 5v13h-6v-6h-4v6z'],
  ['gazette', 'Gazette', 'M4 4h13v14a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2zm3 3v4h7V7zm0 6v1.500h7V13zm0 3v1.500h7V16zM18 8h3v10a1.500 1.500 0 0 1-3 0z'], ['republic', 'Republic', 'M12 2 3 7v2h18V7zM5 11v7h2.500v-7zm5.700 0v7h2.600v-7zm5.800 0v7H19v-7zM3 20v2h18v-2z'], ['memories', 'Memories', 'M6 3h12v18l-6-4-6 4z']]

function read(k) { try { return localStorage.getItem('port-lune.' + k) } catch { return null } }
export function keep(k, v) { try { localStorage.setItem('port-lune.' + k, v) } catch { /* private window: the choice lasts for this visit */ } }
export const go = path => { location.hash = '#/' + path }
export const person = id => ({ id, name: (S.cast && S.cast.people.find(p => p.id === id) || {}).name || '', house: (S.cast && S.cast.people.find(p => p.id === id) || {}).house })

// -- game ----------------------------------------------------------------------------------------------------
function take(g, outcome) {
  S.game = g
  S.slot = g.slot
  S.cache.clear()
  if (outcome !== undefined) S.outcome = outcome
  if (g.question || g.weekOver) pause()
}
export async function load(slot) { take(await get(`/api/saves/${slot}`), S.slot === slot ? undefined : null) }
export async function page(path) {
  const key = S.game.rev + path
  if (!S.cache.has(key)) S.cache.set(key, await get(`/api/saves/${S.slot}/${path}`))
  return S.cache.get(key)
}
export async function send(command, quiet = false) {
  if (S.busy) return false
  S.busy = true
  document.body.classList.add('busy')
  const was = S.game
  try {
    const g = await post(`/api/saves/${S.slot}/commands`, { rev: S.game.rev, ...command })
    take(g, command.type === 'advance' && quiet && !g.outcome.lines.length && !g.outcome.events.length ? S.outcome : g.outcome)
    await draw(quiet)
    if (g.question && !(was.question && command.type !== 'answer')) ask()
    return true
  } catch (e) {
    pause()
    if (e.status === 409) { await load(S.slot); await draw() }
    trouble(e)
    return false
  } finally { S.busy = false; document.body.classList.remove('busy') }
}
export function trouble(e) {
  if (e.status === 401 && S.signedIn) { S.signedIn = false; pause(); doors.key(draw); return }
  if (e.status === undefined) console.error(e)
  toast(e.status === undefined ? 'This page could not be drawn.' : e.message, true)
}

let ticking
export function play() {
  if (S.game.question) return ask()
  if (S.game.weekOver) return go(`play/${S.slot}/summary`)
  S.playing = true
  bar()
  clearTimeout(ticking)
  const step = async () => {
    if (!S.playing) return
    if (document.hidden) return pause()
    if (!isOpen() && !S.busy) await send({ type: 'advance', minutes: SPEED[S.speed][0] }, true)
    if (S.playing) ticking = setTimeout(step, 3600)
  }
  step()
}
export function pause() {
  clearTimeout(ticking)
  if (S.playing) { S.playing = false; bar() }
}
document.addEventListener('visibilitychange', () => { if (document.hidden) pause() })

export function ask() {
  const q = S.game.question
  if (!q) return
  const who = [q.person, ...q.others]
  const settle = async option => { close(); if (await send({ type: 'answer', option })) { go(`play/${S.slot}/life`); window.scrollTo(0, 0) } }
  sheet(q.title, [
    h('div', { class: 'faces' }, who.slice(0, 5).map(id => h('figure', {}, portrait(person(id)), h('figcaption', {}, person(id).name)))),
    kicker(q.kind === 'cena' ? 'A decision' : q.kind === 'voto' ? 'The referendum' : q.kind === 'resposta' ? 'Somebody is asking' : 'Time stands still'),
    h('h2', {}, q.title), q.opening && h('p', { class: 'opening' }, q.opening), h('p', { class: 'ask' }, q.prompt),
    h('div', { class: 'options' }, q.options.map(o => tap({ class: 'option', disabled: !o.available, onclick: () => settle(o.id) }, h('b', {}, o.label), (o.note || o.reason) && h('small', {}, o.available ? o.note : o.reason)))),
    button(q.alone, () => settle(''), 'quiet')
  ], { kind: 'letter' })
}

// -- frame ---------------------------------------------------------------------------------------------------
function bar() {
  const el = $('.timebar')
  if (!el || !S.game) return
  const g = S.game
  el.replaceChildren(
    tap({ class: 'go', 'aria-label': S.playing ? 'Pause' : 'Play', onclick: () => S.playing ? pause() : play() }, S.playing ? '❚❚' : '►'),
    tap({ class: 'when', onclick: times, 'aria-label': `${g.time.weekday} ${g.time.time}, day ${g.time.day}. Choose how far to go` }, h('b', {}, `${g.time.weekday}, ${g.time.time}`), h('small', {}, g.weekOver ? 'The week is over' : `Day ${g.time.day} · ${SPEED[S.speed][1]} · move time`)),
    g.question ? tap({ class: 'flag', onclick: ask }, 'Decide') : g.weekOver ? tap({ class: 'flag', onclick: () => go(`play/${S.slot}/summary`) }, 'The week') : tap({ class: 'step', onclick: () => send({ type: 'advance', minutes: 60 }) }, '+1 h'))
}
function times() {
  if (S.game.weekOver) return go(`play/${S.slot}/summary`)
  pause()
  const jump = (m, text) => tap({ class: 'option slim', onclick: () => { close(); S.game.question ? ask() : send({ type: 'advance', minutes: m }) } }, h('b', {}, text))
  sheet('Time', [h('h2', {}, 'Time'), h('p', {}, 'It stops by itself when a decision needs you, and never runs while you are away.'),
    kicker('Move forward'), h('div', { class: 'grid3' }, jump(15, '15 minutes'), jump(60, '1 hour'), jump(180, '3 hours'), jump(720, '12 hours'), jump(1440, '1 day')),
    kicker('Pace while playing'), h('div', { class: 'grid3' }, Object.entries(SPEED).map(([k, [, t]]) => tap({ class: 'option slim' + (S.speed === k ? ' on' : ''), 'aria-pressed': S.speed === k, onclick: () => { S.speed = k; keep('speed', k); close(); bar() } }, h('b', {}, t))))])
}
function menu() {
  pause()
  const item = (t, s, f) => tap({ class: 'option', onclick: () => { close(); f() } }, h('b', {}, t), h('small', {}, s))
  sheet('The house', [h('h2', {}, 'The house'),
    item('Accompany somebody else', `You are with ${S.game.life.person.name}. The world stays exactly as it is.`, () => go(`play/${S.slot}/switch`)),
    item(`How they live: ${S.game.settings.autonomyName}`, 'Choose how much you take part.', autonomy),
    item('The city', 'Places, opening hours and what is announced.', () => go(`play/${S.slot}/city`)),
    item('Saved games', 'Every step is saved. Copies, backups and other games.', () => go('saves')),
    S.lab && item(S.labOn ? 'Author Lab' : 'Open the Author Lab', 'For the person who writes: hidden feelings, scores, causes. It gives away everything.', () => { S.labOn = true; keep('lab', 'on'); go(`play/${S.slot}/lab`) }),
    item('The archive', 'Volumes II and III of the Story Bible: votes, money, ideas.', () => go('archive')),
    item('Leave', 'Close the session on this device.', async () => { try { await del('/api/session') } catch { /* leaving works even when the session is gone */ } S.signedIn = false; go('') })])
}
export function autonomy() {
  sheet('How they live', [h('h2', {}, 'How they live'), S.cast.autonomy.map(a => tap({ class: 'option' + (S.game.settings.autonomy === a.id ? ' on' : ''), onclick: () => { close(); send({ type: 'autonomy', level: a.id }) } }, h('b', {}, a.title), h('small', {}, a.text)))])
}
function frame(tab, body) {
  const g = S.game
  return h('div', { class: 'game' + (g.time.night ? ' night' : '') },
    h('header', { class: 'top' }, tap({ class: 'me', onclick: () => go(`play/${S.slot}/life`), 'aria-label': `${g.life.person.name}, go to Life` }, portrait(g.life.person), h('span', {}, h('b', {}, g.life.person.name), h('small', {}, g.settings.autonomyName))), h('div', { class: 'timebar' }), tap({ class: 'burger', 'aria-label': 'Menu', onclick: menu }, '☰')),
    h('main', { id: 'page', tabindex: '-1' }, body),
    h('nav', { class: 'tabs', 'aria-label': 'Sections' }, TABS.map(([id, name, d]) => {
      const p = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), q = document.createElementNS('http://www.w3.org/2000/svg', 'path')
      p.setAttribute('viewBox', '0 0 24 24'); p.setAttribute('aria-hidden', 'true'); q.setAttribute('d', d); p.append(q)
      return h('a', { href: `#/play/${S.slot}/${id}`, 'aria-current': tab === id ? 'page' : null }, p, name)
    })))
}

let turn = 0, last = ''
export async function draw(quiet = false) {
  const mine = ++turn, path = location.hash.slice(2), [a, slot, tab = 'life', ...rest] = path.split('/')
  const app = $('#app')
  const show = (el, top) => {
    if (mine !== turn) return
    const y = window.scrollY
    app.replaceChildren(el)
    bar()
    window.scrollTo(0, top ? 0 : y)
    if (top) { const p = $('#page') || app.querySelector('h1'); p && p.focus && p.focus({ preventScroll: true }) }
  }
  const moved = path !== last
  last = path
  if (moved && !quiet) close()
  try {
    if (a !== 'play') pause()
    if (!a) return show(doors.welcome(), true)
    if (!S.signedIn) return doors.key(draw)
    if (!S.cast) S.cast = await get('/api/catalogue')
    if (a === 'saves') return show(await doors.saves(), moved)
    if (a === 'new') return show(doors.fresh(), moved)
    if (a === 'archive') return show(lab.archivePage(await get('/api/archive')), moved)
    if (a !== 'play' || !/^\d$/.test(slot)) return go('')
    if (!S.game || S.slot !== +slot) await load(+slot)
    const make = { ...pages.screens, lab: lab.labPage }[tab]
    if (!make) return go(`play/${slot}/life`)
    show(frame(['house'].includes(tab) ? 'houses' : ['person', 'interact'].includes(tab) ? 'ties' : tab === 'city' ? 'life' : tab, await make(...rest)), moved)
    if (moved && S.game.question && tab === 'life' && !quiet) ask()
  } catch (e) {
    if (mine !== turn) return
    if (e.status === 404 && a === 'play') { S.game = null; go('saves') }
    trouble(e)
  }
}
const known = get('/api/session').then(s => { S.signedIn = s.signedIn; S.lab = s.authorLab }).catch(trouble)      // nothing is drawn before the door knows who is there
window.addEventListener('hashchange', () => known.then(() => draw()))
known.then(() => draw())
