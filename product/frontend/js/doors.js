// Before the game: the harbour, the key, saved games and the choice of a life.
import { h, sheet, close, toast, button, tap, kicker, note, ornament, portrait, confirmBox } from './ui.js'
import { get, post, del } from './api.js'
import { S, go, draw, trouble } from './app.js'

export function welcome() {
  const enter = path => () => S.signedIn ? go(path) : key(() => go(path))
  const resume = async () => {
    if (!S.signedIn) return key(resume)
    try {
      const all = (await get('/api/saves')).slots.filter(s => !s.empty).sort((a, b) => b.saved - a.saved)
      if (all.length) { S.game = null; go(`play/${all[0].slot}/life`) } else { toast('No life has begun yet. Choose one.'); go('new') }
    } catch (e) { trouble(e) }
  }
  return h('div', { class: 'welcome' },
    h('div', { class: 'harbour' }, h('img', { src: '/assets/harbour.webp', alt: 'The harbour of Port-Lune at the end of the day, with the Royal Station above the water' })),
    h('section', { class: 'card' }, kicker('VITS · The First Republic'), h('h1', { tabindex: '-1' }, 'Port-Lune'), h('p', { class: 'sub' }, 'Five families. Thirty lives. One republic learning what comes after a crown.'), ornament(),
      h('p', { class: 'tale' }, 'Last night the queen left Port-Lune on the last train. This morning a clerk took down her portrait. By noon he had received three offers for the frame.'),
      h('div', { class: 'stackbtn' }, button('Begin a new life', enter('new'), 'wine'), button('Continue', resume), button('Saved games', enter('saves'), 'quiet')), h('p', { class: 'motto' }, '“The monarchy ended overnight. Its consequences did not.”')))
}

export function key(then) {
  const input = h('input', { type: 'password', id: 'key', autocomplete: 'current-password', maxlength: 400, required: true })
  const form = h('form', { onsubmit: async e => {
    e.preventDefault()
    try { const s = await post('/api/session', { key: input.value }); S.signedIn = true; S.lab = s.authorLab; close(); then() } catch (x) { toast(x.message, true); input.select() }
  } }, h('label', { for: 'key' }, 'The key to the house'), input, h('button', { class: 'btn wine' }, 'Enter'))
  sheet('The key', [kicker('Private playtest'), h('h2', {}, 'Port-Lune is behind a door'), form], { onclose: () => location.hash.length > 2 && go('') })
  input.focus()
}

// -- saved games ------------------------------------------------------------------------------------------------
export async function saves() {
  const { slots } = await get('/api/saves')
  return h('div', { class: 'sheetpage' }, top(), h('h1', { tabindex: '-1' }, 'Saved games'), note('Each step of the clock is saved. Nothing happens in Port-Lune while you are away.'),
    slots.map(s => s.empty ? h('article', { class: 'save empty' }, h('p', {}, `Place ${s.slot} is free`), h('div', { class: 'row' }, button('Begin here', () => { draft.slot = s.slot; go('new') }), button('Open a backup', () => restore(s)))) :
      h('article', { class: 'save' }, portrait({ id: s.person }), h('div', {}, h('h2', {}, `${s.name} ${s.house}`), h('p', {}, `${s.label} · day ${s.day}`), note(`${s.route} · ${s.autonomy} · seed ${s.seed}`), note(`Saved ${new Date(s.saved * 1000).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' })}`)),
        h('div', { class: 'row' }, button('Continue', () => { S.game = null; go(`play/${s.slot}/life`) }, 'wine'), button('Go back a day', () => days(s)), h('a', { class: 'btn', href: `/api/saves/${s.slot}/export`, download: '' }, 'Backup'), button('Restore', () => restore(s)),
          button('Delete', () => confirmBox('Delete this life?', `${s.name}’s story and its daily copies will be gone. A backup file, if you have one, still works.`, 'Delete it', async () => { try { await del(`/api/saves/${s.slot}`, { rev: s.rev }); if (S.slot === s.slot) S.game = null; draw() } catch (e) { trouble(e) } }), 'quiet')))))
}
const top = () => h('div', { class: 'back' }, tap({ onclick: () => history.length > 1 ? history.back() : go('') }, '‹ Back'))
async function days(s) {
  try {
    const all = (await get(`/api/saves/${s.slot}/days`)).days
    sheet('Go back', [h('h2', {}, 'Go back a day'), h('p', {}, 'The last three days keep a copy of their first saved moment. Going back replaces what came after.'),
      all.map(d => tap({ class: 'option', onclick: async () => { close(); try { await post(`/api/saves/${s.slot}/rewind`, { day: d.day, rev: s.rev }); S.game = null; go(`play/${s.slot}/life`) } catch (e) { trouble(e) } } }, h('b', {}, d.label), h('small', {}, `Day ${d.day}, with ${d.name}`)))])
  } catch (e) { trouble(e) }
}
function restore(s) {
  const input = h('input', { type: 'file', accept: '.json,application/json', onchange: async () => {
    try {
      const file = JSON.parse(await input.files[0].text())
      const send = async () => { try { await post(`/api/saves/${s.slot}/restore`, { file, replace: true }); S.game = null; go(`play/${s.slot}/life`) } catch (e) { trouble(e) } }
      s.empty ? send() : confirmBox('Replace this life?', `The backup will take the place of ${s.name}’s story.`, 'Replace it', send)
    } catch { toast('This file could not be read.', true) }
  } })
  input.click()
}

// -- a new life --------------------------------------------------------------------------------------------------------
const draft = { slot: 0, house: 'casa.varela', who: '', autonomy: 'hybrid', scenario: 'base', auction: true, model: 'reference', seed: 42, arcs: true }
export function fresh() {
  const c = S.cast, house = c.houses.find(x => x.id === draft.house), chosen = c.people.find(p => p.id === draft.who)
  const set = (k, v, top) => { draft[k] = v; draw().then(() => top && document.querySelector(top)?.scrollIntoView({ block: 'start' })) }
  if (chosen) return dossier(c, chosen, set)
  return h('div', { class: 'sheetpage' }, top(), kicker('Volume I · Family chronicles'), h('h1', { tabindex: '-1' }, 'Whose life?'), note('Choose a house, then a person. You can accompany somebody else at any moment, and the world will not start again.'),
    h('div', { class: 'crests', role: 'group', 'aria-label': 'Houses' }, c.houses.map(x => tap({ class: 'crest' + (x.id === draft.house ? ' on' : ''), 'aria-pressed': x.id === draft.house, onclick: () => set('house', x.id) }, h('i', { 'aria-hidden': 'true' }, x.crest), h('b', {}, x.name)))),
    h('section', { class: 'houseintro' }, kicker(`House ${house.number} · ${house.epithet}`), h('h2', {}, house.name), h('p', { class: 'motto' }, `“${house.motto}”`), h('p', {}, house.summary)),
    h('div', { class: 'castgrid' }, c.people.filter(p => p.house === draft.house).map(p => tap({ class: 'casting', onclick: () => set('who', p.id) }, portrait(p), h('b', {}, p.name), h('em', {}, p.epithet), h('small', {}, `${p.age} · ${p.role}`)))))
}
function dossier(c, p, set) {
  const pick = (k, list) => h('div', { class: 'choices', role: 'group' }, list.map(x => tap({ class: 'option' + (draft[k] === x.id ? ' on' : ''), 'aria-pressed': draft[k] === x.id, onclick: () => set(k, x.id) }, h('b', {}, x.title), h('small', {}, x.text))))
  const begin = async (slot, replace) => {
    try {
      const b = { slot, character: p.id, autonomy: draft.autonomy, seed: +draft.seed, scenario: draft.scenario, auction: draft.auction, model: draft.model, replace }
      document.body.classList.add('busy')
      const g = await post('/api/saves', b)
      S.game = null; S.outcome = null; draft.who = ''; draft.slot = 0
      go(`play/${g.slot}/life`)
    } catch (e) { trouble(e) } finally { document.body.classList.remove('busy') }
  }
  const start = async () => {
    if (!/^\d{1,6}$/.test(String(draft.seed))) return toast('The seed is a number from 0 to 999999.', true)
    try {
      const { slots } = await get('/api/saves'), free = slots.find(s => s.empty), want = slots.find(s => s.slot === draft.slot)
      if (want && want.empty) return begin(want.slot, false)
      if (free) return begin(free.slot, false)
      sheet('Every place is taken', [h('h2', {}, 'Every place is taken'), h('p', {}, 'Choose the life that gives way to this one.'), slots.map(s => tap({ class: 'option', onclick: () => confirmBox('Replace this life?', `${s.name}’s story will be gone.`, 'Replace it', () => begin(s.slot, true)) }, h('b', {}, s.name), h('small', {}, s.label)))])
    } catch (e) { trouble(e) }
  }
  const seed = h('input', { id: 'seed', inputmode: 'numeric', maxlength: 6, value: String(draft.seed), oninput: e => { draft.seed = e.target.value } })
  return h('div', { class: 'sheetpage dossier' }, h('div', { class: 'back' }, tap({ onclick: () => set('who', '') }, '‹ The families')),
    h('section', { class: 'hero' }, portrait(p, 'big'), kicker(`Character file · age ${p.age}`), h('h1', { tabindex: '-1' }, p.fullName), h('p', { class: 'epithet' }, p.epithet), h('p', { class: 'role' }, p.role), h('blockquote', {}, `“${p.voice}”`)),
    h('p', { class: 'lead' }, p.dossier), h('p', {}, p.bio),
    h('details', { class: 'arc', open: draft.arcs, ontoggle: e => { draft.arcs = e.target.open } }, h('summary', {}, 'An open question'), h('p', {}, p.question), note('A possibility, not a plan. The simulation does not know it.')),
    h('section', {}, h('h3', {}, 'Close to them'), h('div', { class: 'medals' }, p.close.map(id => c.people.find(x => x.id === id)).map(x => h('span', { class: 'medal' }, portrait(x), h('b', {}, x.name))))),
    h('section', {}, h('h3', {}, `How will ${p.name} live?`), pick('autonomy', c.autonomy)),
    h('section', {}, h('h3', {}, 'The week of the referendum'), note('An experiment with the local economy, separate from the vote on the station.'), pick('scenario', c.scenarios)),
    h('details', { class: 'more' }, h('summary', {}, 'For those who like to experiment'),
      h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: draft.auction, onchange: e => { draft.auction = e.target.checked } }), h('span', {}, h('b', {}, 'The auction opportunity'), h('small', {}, 'An invitation that could bring Eva and Béatrice into the same room. It decides nothing.'))),
      draft.scenario !== 'base' && [h('h3', {}, 'Political economy'), pick('model', c.models)],
      h('label', { for: 'seed' }, 'Seed'), seed, note('The same seed and the same choices give the same week.')),
    h('div', { class: 'begin' }, button(`Begin as ${p.name}`, start, 'wine')))
}
