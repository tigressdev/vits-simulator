// The screens of a running game.
import { h, button, tap, kicker, note, ornament, portrait, medal, bar, line, stack, legend, clock, toast } from './ui.js'
import { S, go, send, page, ask, person, autonomy } from './app.js'
import { interact, interaction, queue, city, later, want } from './agency.js'

const open = id => go(`play/${S.slot}/person/${id}`)
const VOTE = ['Cooperative', 'Private concession', 'Postponement']
const TONE = { warm: '♥', cold: '❄', memory: '✎', money: '¤', note: '•' }

function faces(people, max = 5) {
  return h('span', { class: 'mini' }, people.slice(0, max).map(x => tap({ 'aria-label': person(x).name, onclick: e => { e.stopPropagation(); open(x) } }, portrait(person(x), 'small'))), people.length > max && h('small', {}, `+${people.length - max}`))
}
const story = e => h('article', { class: 'story' }, h('h3', {}, e.headline), h('p', {}, e.text), h('footer', {}, h('small', {}, clock(e.when)), e.people.length > 0 && faces(e.people)))
const memory = m => h('li', { class: 'memory ' + m.tone }, h('p', {}, m.text), h('footer', {}, h('small', {}, `${clock(m.when)}${m.source === 'Lived' ? '' : ' · ' + m.source.toLowerCase()}${m.sure ? '' : ' · uncertain'}`), m.about.length > 0 && faces(m.about, 4)))

// -- life ----------------------------------------------------------------------------------------------------------------
export function outcome() {
  const o = S.outcome
  if (!o || !o.lines.length && !o.events.length) return null
  return h('section', { class: 'outcome', 'aria-label': 'What came of it' }, kicker('What came of it'),
    h('ul', {}, o.lines.map(x => h('li', { class: x.kind }, h('i', { 'aria-hidden': 'true' }, TONE[x.kind]), x.text))), o.events.slice(0, 3).map(story), tap({ class: 'x', 'aria-label': 'Put away', onclick: e => { S.outcome = null; e.target.closest('section').remove() } }, '×'))
}
function act(o) {
  const start = now => want({ type: 'act', act: o.act, target: o.target, place: o.place }, now)
  return h('div', { class: 'actrow' }, tap({ class: 'act', onclick: () => start(true) }, o.target && portrait(person(o.target), 'small'), h('span', {}, h('b', {}, o.label), o.where && h('small', {}, o.where))), later(o.label, () => start(false)))
}
function todo() {
  const m = S.game.menu, g = S.game
  if (g.settings.autonomy === 'autonomous') return h('section', {}, h('h2', {}, 'Living alone'), h('p', {}, `${g.life.person.name} is making every decision alone. Press play and watch, or take part.`), button('Take part', autonomy))
  if (!m) return null
  const order = ['People', 'Romance', 'Boundaries', 'City', 'Work', 'Home and self']
  const first = order.find(name => m.options.some(o => o.group === name))
  return h('section', { class: 'todo' }, h('h2', {}, 'What now?'), note(`What ${g.life.person.name} could do at this moment. The first ones are what comes most naturally to them.`),
    order.map(name => {
      const list = m.options.filter(o => o.group === name)
      if (!list.length) return null
      const all = S.filter[name] === 'all', some = all ? list : list.slice(0, 5)
      return h('details', { open: S.filter[name + '?'] ?? name === first, ontoggle: e => { S.filter[name + '?'] = e.target.open } }, h('summary', {}, name, h('small', {}, list.length)),
        h('div', { class: 'acts' }, some.map(act),
          list.length > 5 && button(all ? 'Fewer' : `${list.length - 5} more`, e => { S.filter[name] = all ? '' : 'all'; e.target.closest('.todo').replaceWith(todo()) }, 'quiet')))
    }),
    m.unavailable.length > 0 && h('details', { class: 'shut' }, h('summary', {}, 'Not possible now', h('small', {}, m.unavailable.length)), h('ul', {}, m.unavailable.map(x => h('li', {}, h('b', {}, x.label), h('small', {}, x.reason))))))
}
async function life() {
  const g = S.game, l = g.life, p = l.person
  return [
    g.weekOver && h('section', { class: 'call' }, h('h2', {}, g.week === 1 ? 'The first week is over' : `Week ${g.week} is over`), button('Read how it went', () => go(`play/${S.slot}/summary`), 'wine')),
    g.question && h('section', { class: 'call' }, kicker('A decision is waiting'), h('h2', {}, g.question.title), button('Decide', ask, 'wine')),
    h('div', { class: 'two' }, h('div', {},
      h('section', { class: 'hero' }, portrait(p, 'big'), h('h1', {}, p.fullName), h('p', { class: 'epithet' }, p.epithet), h('p', { class: 'role' }, `${p.age} · ${p.role}`),
        h('p', { class: 'now' }, h('b', {}, l.where), `, ${l.doing}`, l.until && h('small', {}, ` until ${l.until}`)), h('p', { class: 'mood' }, h('b', {}, l.mood.word), ` · ${l.mood.text}`)),
      outcome(), queue(),
      l.here.length > 0 && h('section', {}, h('h2', {}, 'In the same room'), h('div', { class: 'medals' }, l.here.map(x => medal(x, () => open(x.id), x.doing)))),
      todo()),
    h('div', {},
      h('section', { class: 'paper' }, h('h2', {}, 'On their mind'), l.wants.map(w => h('p', { class: 'want' }, `“${w}”`)), l.memories.length > 0 && [kicker('What keeps coming back'), h('ul', { class: 'memories' }, l.memories.map(memory))]),
      h('section', {}, h('h2', {}, 'What drives them'), l.drives.map(d => bar(d.name, d.value, { text: d.met < .35 ? 'hungry for it' : d.met > .7 ? 'satisfied' : 'present' }))),
      h('section', {}, h('h2', {}, 'The body'), h('div', { class: 'needs' }, l.needs.map(n => h('div', { class: n.value < 25 ? 'low' : '' }, bar(n.name, n.value / 100, { text: n.word }))))),
      h('section', {}, h('h2', {}, 'Days ahead'), l.agenda.length ? h('ul', { class: 'agenda' }, l.agenda.map(a => h('li', {}, h('b', {}, a.label), h('small', {}, `${a.start.weekday} ${a.start.time}–${a.end.time} · ${a.where}`)))) : note('Nothing on the calendar.'),
        note(`${l.purse} crowns in the purse${l.job && !l.job.active ? ' · out of work' : ''}`), l.project && bar(l.project.name[0].toUpperCase() + l.project.name.slice(1), l.project.progress, { text: Math.round(l.project.progress * 100) + '%' })),
      h('details', { class: 'arc' }, h('summary', {}, 'An open question'), h('p', {}, p.question))))]
}

// -- ties ------------------------------------------------------------------------------------------------------------------
const tieLine = t => t && h('p', { class: 'tie' }, h('b', {}, t.kind), ` · ${t.climate.toLowerCase()}${t.kind === 'Getting closer' ? ' · ' + t.step.toLowerCase() : ''}`, t.boundary && h('small', {}, t.boundary))
async function ties() {
  const r = await page('relationships')
  return [h('h1', {}, 'Ties'), note(`How ${r.person.name} feels about people. What they feel in return is theirs to say.`),
    h('div', { class: 'tielist' }, r.people.map(x => tap({ class: 'tiecard', onclick: () => open(x.id) }, portrait(x), h('span', {}, h('b', {}, x.name), x.kin && h('em', {}, x.kin), h('small', {}, x.words.join(' · ')), x.tie && h('small', { class: 'tie' }, x.tie.kind), h('small', { class: 'change' }, x.change))))),
    r.strangers.length > 0 && h('section', {}, h('h2', {}, 'Still strangers'), h('div', { class: 'medals' }, r.strangers.map(x => medal(x, () => open(x.id)))))]
}
async function someone(id) {
  const p = await page('people/' + id), r = p.relation
  const before = k => r.before ? r.before.find(x => x.id === k).value : null
  return [h('div', { class: 'back' }, tap({ onclick: () => history.back() }, '‹ Back')),
    h('div', { class: 'two' }, h('div', {},
      h('section', { class: 'hero' }, portrait(p, 'big'), h('h1', {}, p.fullName), h('p', { class: 'epithet' }, p.epithet), h('p', { class: 'role' }, `${p.age} · ${p.role}`), r && interact(p), p.kin && h('p', { class: 'mood' }, `${S.game.life.person.name}’s ${p.kin}`), h('p', { class: 'now' }, h('b', {}, p.where), p.doing && `, ${p.doing}`), h('blockquote', {}, `“${p.voice}”`)),
      p.self && [h('p', { class: 'lead' }, p.dossier), h('p', {}, p.bio)],
      r && h('section', { class: 'paper' }, h('h2', {}, `What ${S.game.life.person.name} feels`), h('p', { class: 'words' }, r.words.join(', ')), tieLine(r.tie), r.feelings.map(f => bar(f.name, f.value, { signed: ['affection', 'trust'].includes(f.id), before: before(f.id), tone: f.id })), note(`${r.change}. The small mark shows where each feeling stood at the beginning. Only ${p.name} knows the other side.`)),
      r && button(`Accompany ${p.name}`, () => send({ type: 'switch', person: id }).then(ok => ok && (toast(`You are with ${p.name} now.`), go(`play/${S.slot}/life`))))),
    r && h('div', {}, r.known.length > 0 && h('section', {}, h('h2', {}, `What ${S.game.life.person.name} knows`), r.known.map(secret)), h('section', {}, h('h2', {}, 'Remembered'), r.memories.length ? h('ul', { class: 'memories' }, r.memories.map(memory)) : note('No memory of this person yet.')), r.events.length > 0 && h('section', {}, h('h2', {}, 'Together'), r.events.slice(0, 12).map(story))))]
}
const secret = k => h('article', { class: 'secret' }, h('h3', {}, k.title), h('p', {}, k.text), h('small', {}, `${k.how}${k.public ? ' · everybody knows' : ''}${k.sure ? '' : ' · not certain'}`))

// -- houses ---------------------------------------------------------------------------------------------------------------
async function houses() {
  const r = await page('houses')
  return [h('h1', {}, 'The Houses of Port-Lune'), h('div', { class: 'houselist' }, r.houses.map(x => tap({ class: 'housecard ' + x.id.replace('.', '-'), onclick: () => go(`play/${S.slot}/house/${x.id}`) },
    h('span', { class: 'seal', 'aria-hidden': 'true' }, x.crest), h('span', {}, kicker(`House ${x.number} · ${x.epithet}`), h('h2', {}, x.name), h('p', { class: 'motto' }, `“${x.motto}”`), h('span', { class: 'row of' }, x.members.map(m => portrait(m, 'small'))), x.own && h('small', {}, `Home · ${x.state.toLowerCase()}, ${x.cash} crowns`)))))]
}
async function house(id) {
  const x = await page('houses/' + id), rows = Math.max(...x.tree.map(t => t.generation)) + 1, a = x.accounts
  return [h('div', { class: 'back' }, tap({ onclick: () => go(`play/${S.slot}/houses`) }, '‹ The houses')),
    h('section', { class: 'hero house' }, h('span', { class: 'seal big', 'aria-hidden': 'true' }, x.crest), kicker(`House ${x.number} · ${x.epithet}`), h('h1', {}, x.name), h('p', { class: 'motto' }, `“${x.motto}”`)), h('p', { class: 'lead' }, x.summary),
    h('section', { class: 'album' }, h('h2', {}, 'The family album'), Array.from({ length: rows }, (_, g) => h('div', { class: 'generation' }, x.tree.filter(t => t.generation === g).map(t => tap({ class: 'photo', onclick: () => open(t.id) }, portrait(t, 'photo'), h('b', {}, t.name), h('small', {}, t.id === S.game.life.person.id ? 'you' : t.kin || `${t.age} years old`))))),
      h('details', {}, h('summary', {}, 'Who is who'), h('ul', { class: 'kin' }, x.tree.filter(t => t.parents.length).map(t => h('li', {}, `${t.name}, ${t.age}: child of ${t.parents.map(q => person(q).name).join(' and ')}`))), x.couples.map(c => h('p', {}, `${person(c[0]).name} and ${person(c[1]).name} are married.`)))),
    h('div', { class: 'two' }, h('section', {}, h('h2', {}, x.title), h('blockquote', {}, `“${x.quote}”`, h('cite', {}, x.quoteBy)), h('p', {}, x.biography), h('p', {}, x.public_history), h('p', {}, x.everyday), x.conflict && h('p', { class: 'conflict' }, x.conflict)),
      a ? h('section', { class: 'paper' }, h('h2', {}, 'The household book'), h('p', { class: 'figure' }, h('b', {}, `${a.cash} crowns`), h('small', {}, a.state)), a.debt > 0 && note(`Debts of ${a.debt} crowns`), note(`An ordinary day costs about ${a.daily} crowns. The walls are worth ${a.property}.`),
        line(a.history.map(d => d.cash), `Cash at the end of each day, from ${a.history.at(0)?.cash} to ${a.history.at(-1)?.cash} crowns`), h('ul', { class: 'moves' }, a.moves.map(m => h('li', {}, h('span', {}, m.who, h('small', {}, `${m.label} · ${clock(m.when)}`)), h('b', { class: m.amount < 0 ? 'neg' : '' }, `${m.amount > 0 ? '+' : ''}${m.amount}`))))) : h('section', { class: 'paper' }, h('h2', {}, x.wealth), note('The household book of another family stays in its drawer.'))),
    x.chronicle.length > 0 && h('section', {}, h('h2', {}, 'Lately'), x.chronicle.map(story))]
}

// -- gazette ----------------------------------------------------------------------------------------------------------------
async function gazette() {
  const { days } = await page('gazette')
  if (!days.length) return [h('div', { class: 'masthead' }, h('h1', {}, 'The Port-Lune Gazette')), h('p', { class: 'lead' }, 'The first edition is still on the press.')]
  const want = days.some(x => x.day === S.filter.day) ? S.filter.day : days[0].day, d = days.find(x => x.day === want), lead = d.facts[0]
  return [h('div', { class: 'masthead' }, h('p', {}, `No. ${d.day} · ${d.weekday}`), h('h1', {}, 'The Port-Lune Gazette'), h('p', {}, 'Printed by Céleste Sorel · Adjectives charged separately')),
    h('div', { class: 'daypick', role: 'group', 'aria-label': 'Editions' }, days.map(x => tap({ 'aria-pressed': x.day === want, class: x.day === want ? 'on' : '', onclick: () => { S.filter.day = x.day === days[0].day ? 0 : x.day; window.dispatchEvent(new HashChangeEvent('hashchange')) } }, x.weekday.slice(0, 3)))),
    lead && h('article', { class: 'leadstory' }, kicker({ politics: 'Politics', economy: 'Economy', society: 'Society', front: 'Front page' }[lead.section] || 'Today'), h('h2', {}, lead.headline), h('p', {}, lead.text), h('footer', {}, h('small', {}, clock(lead.when)), lead.people.length > 0 && faces(lead.people, 8))),
    h('div', { class: 'columns' }, d.facts.slice(1).map(story)), !lead && note('A quiet day. The presses printed the market menu.'),
    d.rumours.length > 0 && h('section', { class: 'rumours' }, h('h2', {}, 'It is said'), note('Unconfirmed. The Gazette repeats; it does not vouch.'), d.rumours.map(r => h('p', {}, r.text, h('small', {}, ` ${clock(r.when)}`)))),
    d.personal.length > 0 && h('section', { class: 'paper' }, h('h2', {}, `${S.game.life.person.name}’s own page`), note('Not in the paper. Only what they lived.'), d.personal.map(story))]
}

// -- republic -----------------------------------------------------------------------------------------------------------------
async function republic() {
  const r = await page('republic'), i = r.industry, voted = r.options.map(o => o.votes ?? 0)
  return [h('h1', {}, 'The Republic'), h('section', { class: 'hero plain' }, kicker('The future of Royal Station'), h('h2', {}, r.result ? `${r.result}` : r.daysLeft ? `${r.daysLeft} ${r.daysLeft === 1 ? 'day' : 'days'} to the vote` : 'The city votes today'), h('p', {}, r.result ? `Turnout ${Math.round(r.turnout * 100)}% of ${r.eligible} adults.` : `${r.voteDay}, ${r.hours[0]} to ${r.hours[1]}, at the station. One adult, one vote.`), r.result && [stack(voted, VOTE), legend(VOTE)]),
    r.you && h('p', { class: 'lead' }, r.you.voted ? `${S.game.life.person.name} has voted.` : `${S.game.life.person.name} ${r.you.sure === 'undecided' ? 'is undecided, with a slight preference for' : r.you.sure === 'certain' ? 'is certain: ' : 'leans towards'} the ${r.you.leaning.toLowerCase()}.`),
    h('div', { class: 'two' }, h('div', {}, h('section', {}, h('h2', {}, 'Three proposals'), r.options.map((o, n) => h('article', { class: 'proposal' }, h('h3', {}, h('i', { class: 'c' + n }), o.name), h('p', {}, o.text)))),
      r.polls.length > 0 && h('section', {}, h('h2', {}, 'Public opinion'), note('Ballots people would cast if they voted that evening.'), r.polls.map(p => h('div', { class: 'poll' }, h('small', {}, `Day ${p.day}`), stack(p.shares, VOTE))), legend(VOTE)),
      r.assemblies.length > 0 && h('section', {}, h('h2', {}, 'Assemblies'), r.assemblies.map(a => h('article', { class: 'story' }, h('h3', {}, clock(a.when)), h('p', {}, `${a.present} people. ${Object.entries(a.split).map(([k, v]) => `${k} ${v}`).join(', ')}.`))))),
    h('div', {}, h('section', { class: 'paper' }, h('h2', {}, 'The crack in the north wing'), bar('Width', r.crack.now / r.crack.closing, { text: `${r.crack.now} mm`, tone: 'wine' }), note(r.crack.closed ? 'The wing is closed.' : `At ${r.crack.closing} mm the wing has to close.`), note(`Station fee: ${r.fee} crowns a day for each household. One Vitcoin: ${r.market.price} crowns.`)),
      r.facts.length > 0 && h('section', {}, h('h2', {}, 'What the city now knows'), r.facts.slice().reverse().map(f => h('article', { class: 'story' }, h('h3', {}, f.title), h('p', {}, f.text), h('small', {}, clock(f.when))))),
      i ? industry(i) : h('section', {}, h('h2', {}, 'Industry'), note('No industrial scheme this week. Families earn, spend and owe as they always did.'))))]
}
export function industry(i) {
  const last = i.history.at(-1)
  return h('section', { class: 'paper' }, h('h2', {}, i.title), h('p', {}, i.story), last ? [kicker('Sympathies, yesterday evening'), i.movements.map((m, n) => bar(m, last.counts[n] / 25, { text: String(last.counts[n]) })), kicker('Why people accept authority'), i.authority.map((m, n) => bar(m, last.authority[n] / 25, { text: String(last.authority[n]) })),
    note(`${last.active} organising${last.strike ? ' · the works stood half still' : ''}. So far: ${Math.round(i.output)} crowns in orders, ${Math.round(i.pay)} in local contracts, ${Math.round(i.rent)} in rent.`), line(i.history.map(d => d.active), `People organising each evening, now ${last.active}`), note('An experiment, not a model of a real society. A sympathy is not a vote.')] : note('The first evening has not come yet.'))
}

// -- memories --------------------------------------------------------------------------------------------------------------------
async function memories() {
  const r = await page('memories'), f = S.filter.mem || 'all', list = r.memories.filter(m => f === 'all' || m.tone === f || f === 'before' && m.when.day === 0)
  const set = v => { S.filter.mem = v; window.dispatchEvent(new HashChangeEvent('hashchange')) }
  return [h('h1', {}, 'Memories'), note(`As ${r.person.name} remembers them, which is not always how things went.`),
    r.important.length > 0 && h('section', {}, h('h2', {}, 'The people in them'), h('div', { class: 'medals' }, r.important.map(x => medal(x, () => open(x.id), `${x.count} memories`)))),
    h('div', { class: 'daypick', role: 'group', 'aria-label': 'Show' }, [['all', 'All'], ['warm', 'Good'], ['sore', 'Painful'], ['before', 'Before']].map(([k, t]) => tap({ class: f === k ? 'on' : '', 'aria-pressed': f === k, onclick: () => set(k) }, t))),
    h('div', { class: 'two' }, h('ul', { class: 'memories' }, list.slice(0, 80).map(memory), !list.length && h('li', {}, 'Nothing of this kind yet.')),
      h('div', {}, r.decisions.length > 0 && h('section', { class: 'paper' }, h('h2', {}, 'Decisions'), r.decisions.map(c => h('p', {}, h('b', {}, c.title), h('br'), c.label, h('small', {}, ` · ${clock(c.when)}`)))), r.secrets.length > 0 && h('section', {}, h('h2', {}, `What ${r.person.name} knows`), r.secrets.map(secret))))]
}

// -- summary, switch ----------------------------------------------------------------------------------------------------------------
async function summary(week) {
  const s = await page('summary' + (week ? `?week=${week}` : ''))
  const moved = list => list.map(x => h('article', { class: 'tiecard' }, portrait(x), h('span', {}, h('b', {}, x.name), h('small', {}, x.words.join(' · ')), h('small', { class: 'change' }, x.change))))
  return [h('section', { class: 'hero' }, portrait(s.person, 'big'), kicker(s.title), h('h1', {}, s.person.name), ornament(), h('p', { class: 'lead' }, s.text)),
    h('section', {}, h('h2', {}, 'What will be told'), s.moments.map(story)),
    h('div', { class: 'two' }, h('div', {}, s.closer.length > 0 && h('section', {}, h('h2', {}, 'Closer'), moved(s.closer)), s.cooler.length > 0 && h('section', {}, h('h2', {}, 'Further'), moved(s.cooler)), s.choices.length > 0 && h('section', {}, h('h2', {}, 'You decided'), s.choices.slice(-8).map(c => h('p', {}, h('b', {}, c.title), ' ', c.label)))),
      h('div', {}, h('section', { class: 'paper' }, h('h2', {}, 'Three memories'), h('ul', { class: 'memories' }, s.memories.map(memory))), s.money.before !== null && h('p', {}, `The ${s.money.house} household had ${s.money.before} crowns at the end of the first day, and has ${s.money.after} now.`), s.city && h('section', {}, h('h2', {}, s.city.result), stack(s.city.options.map(o => o.votes ?? 0), VOTE), legend(VOTE)))),
    h('section', { class: 'arc big' }, kicker('The question stays open'), h('h2', {}, s.question.text), s.question.traces.map(t => h('p', {}, h('small', {}, `${clock(t.when)} · ${t.title}. `), t.text)), !s.question.traces.length && note('Nothing this week came near it.')),
    h('div', { class: 'begin' }, button(`Begin week ${s.week + 1}`, () => send({ type: 'onward' }).then(ok => ok && go(`play/${S.slot}/life`)), 'wine'), button('Accompany somebody else', () => go(`play/${S.slot}/switch`)))]
}
async function switcher() {
  return [h('h1', {}, 'Accompany somebody'), note('The world, the hour and everything that happened stay as they are. You will know what they know, and nothing else.'), S.cast.houses.map(x => h('section', {}, h('h2', {}, x.name), h('div', { class: 'medals' }, S.cast.people.filter(p => p.house === x.id).map(p => medal(p, () => p.id === S.game.life.person.id ? go(`play/${S.slot}/life`) : send({ type: 'switch', person: p.id }).then(ok => ok && go(`play/${S.slot}/life`)), p.epithet)))))]
}
export const screens = { life, ties, person: someone, houses, house, gazette, republic, memories, summary, switch: switcher, interact: interaction, city }
