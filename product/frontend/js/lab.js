// The Author Lab and the archive. Nothing here is part of the normal game.
import { h, button, tap, kicker, note, portrait, bar, stack, legend, line, clock } from './ui.js'
import { get } from './api.js'
import { S, go, person, keep } from './app.js'

const get_ = path => get(`/api/author/${S.slot}/${path}`)
const pct = x => `${Math.round(x * 100)}%`
const VOTE = ['Cooperative', 'Private concession', 'Postponement']
const table = (head, rows) => h('div', { class: 'scroll', tabindex: '0', role: 'region', 'aria-label': head[0] }, h('table', {}, h('thead', {}, h('tr', {}, head.map(x => h('th', { scope: 'col' }, x)))), h('tbody', {}, rows.map(r => h('tr', {}, r.map((x, i) => h(i ? 'td' : 'th', i ? {} : { scope: 'row' }, x)))))))
const chooser = (label, value, onchange, skip) => h('label', { class: 'chooser' }, label, h('select', { onchange: e => onchange(e.target.value) }, S.cast.people.filter(p => p.id !== skip).map(p => h('option', { value: p.id, selected: p.id === value }, p.name))))
const tabs = now => h('div', { class: 'daypick' }, [['', 'World'], [`/person/${S.game.life.person.id}`, 'Person'], [`/pair/${S.game.life.person.id}/${S.game.life.person.id === 'vit.beatriz' ? 'vit.eva' : 'vit.beatriz'}`, 'Two people']].map(([p, t]) => h('a', { href: `#/play/${S.slot}/lab${p}`, class: now === t ? 'on' : '' }, t)))

export async function labPage(kind = '', a, b) {
  if (!S.lab) return [h('h1', {}, 'Author Lab'), note('It is closed in this installation.')]
  if (kind === 'person') return sheetOf(a)
  if (kind === 'pair') return pairOf(a, b)
  const o = await get_('overview')
  return [h('h1', {}, 'Author Lab'), note('Everything below is hidden from the player, including feelings nobody has confessed.'), tabs('World'),
    table(['This world', ''], [['Seed', o.seed], ['Time', `${clock(o.time)} · minute ${o.minutes}`], ['Engine', `${o.engine} · snapshot ${o.schema} · ${o.mode}`], ['Life', o.autonomy], ['State', o.digest], ['Agenda', `${o.events} events, ${o.commands} commands`], ['Auction opportunity', o.options.auction ? 'on' : 'off'], ['Scheme', o.options.route], ['Political model', o.options.model]]),
    h('details', {}, h('summary', {}, 'Mechanisms'), h('p', {}, Object.entries(o.mechanisms).map(([k, v]) => `${k.replaceAll('_', ' ')} ${v ? 'on' : 'off'}`).join(' · ')), o.civic && table(['Political economy', ''], Object.entries(o.civic).map(([k, v]) => [k.replaceAll('_', ' '), String(v)]))),
    Object.keys(o.sympathies).length > 0 && h('details', {}, h('summary', {}, 'Sympathies, one by one'), table(['Person', 'Movement'], Object.entries(o.sympathies))),
    h('details', { open: true }, h('summary', {}, 'Ties between people'), table(['Two people', 'What', 'Climate', 'Step', 'Public'], o.ties.map(t => [`${t.a} and ${t.b}`, t.kind, t.climate, t.step, t.public ? 'yes' : 'no']))),
    h('details', { open: true }, h('summary', {}, 'The last events, all of them'), table(['When', 'What'], o.recent.map(e => [clock(e.when), `${e.headline}. ${e.text}`]))),
    h('div', { class: 'row' }, h('a', { class: 'btn', href: `/api/author/${S.slot}/export`, download: '' }, 'Export diagnostics'), button('Close the Lab', () => { S.labOn = false; keep('lab', 'off'); go(`play/${S.slot}/life`) }, 'quiet'))]
}
async function sheetOf(id) {
  const s = await get_('person/' + id)
  return [h('h1', {}, 'Author Lab'), tabs('Person'), chooser('Person', id, v => go(`play/${S.slot}/lab/person/${v}`)),
    h('section', { class: 'hero plain' }, portrait(s.person), h('h2', {}, s.person.name), h('p', {}, `${s.where}, ${s.doing}`), s.movement && note(`Sympathy: ${s.movement}`)),
    h('div', { class: 'two' }, h('div', {}, h('section', {}, h('h2', {}, 'What they would do now'), note(`Strategy ${s.choice.strategy}, temperature ${s.choice.temperature}. Score, chance and the strongest reasons.`), s.options.map(o => h('details', { class: 'score' }, h('summary', {}, o.label, h('small', {}, `${o.score.toFixed(2)} · ${pct(o.p)}`)), reasons(o.why)))),
      s.decisions.length > 0 && h('section', {}, h('h2', {}, 'Why they did what they did'), s.decisions.map(d => h('details', { class: 'score' }, h('summary', {}, d.label, h('small', {}, `${clock(d.when)} · ${d.by === 'player' ? 'your order' : d.p !== null ? pct(d.p) : ''}`)), reasons(d.why), d.others.length > 0 && note('Instead of: ' + d.others.map(o => `${o.label} (${pct(o.p)})`).join(', ')))))),
    h('div', {}, h('section', {}, h('h2', {}, 'Drives'), s.drives.slice(0, 9).map(d => bar(d.name, d.value, { before: d.start, text: `${d.value.toFixed(2)} · pushes ${d.push.toFixed(1)}` }))), h('section', {}, h('h2', {}, 'Temperament'), s.traits.map(t => bar(t.name, t.value, { before: t.start }))), h('section', {}, h('h2', {}, 'Feelings'), note('The mark is their own usual level.'), s.feelings.map(f => bar(f.name, f.value, { before: f.rest }))))),
    s.ballot && ballot(id, s.ballot),
    h('details', {}, h('summary', {}, 'Ties in both directions'), table(['With', 'Gives', 'Receives'], s.relations.map(r => [tap({ class: 'link', onclick: () => go(`play/${S.slot}/lab/pair/${id}/${r.id}`) }, r.name), brief(r.to), brief(r.back)]))),
    h('details', {}, h('summary', {}, 'Secrets'), s.secrets.map(k => h('p', {}, h('b', {}, k.title), ` ${k.text} `, h('small', {}, k.how)))), h('details', {}, h('summary', {}, 'Memories'), table(['When', 'Memory', 'Value'], s.memories.map(m => [clock(m.when), m.text, m.valence])))]
}
const brief = g => ['affection', 'trust', 'attraction', 'resentment'].map(k => `${k.slice(0, 3)} ${g.find(x => x.id === k).value.toFixed(2)}`).join(' · ')
const reasons = w => h('ul', { class: 'reasons' }, w.map(x => h('li', {}, h('span', {}, x.label), h('b', { class: x.value < 0 ? 'neg' : '' }, (x.value > 0 ? '+' : '') + x.value.toFixed(2)))))

// What would change this person's mind? The server computes; the sliders only ask.
function ballot(id, first) {
  const out = h('div'), values = first.weights.slice()
  let wait
  const show = b => out.replaceChildren(...b.rows.map((r, i) => bar(r.name, r.chance, { text: pct(r.chance), tone: 'c' + i })), table(['What counts', ...b.rows.map(r => r.name)], [...b.parts.map((p, i) => [p, ...b.rows.map(r => r.parts[i].toFixed(2))]), ['Total', ...b.rows.map(r => r.total.toFixed(2))]]))
  const inputs = first.parts.map((p, i) => { const o = h('output', {}, values[i].toFixed(2)); return h('label', { class: 'slide' }, h('span', {}, p, o), h('input', { type: 'range', min: 0, max: i < 2 ? 2 : 1.5, step: .05, value: values[i], oninput: e => { values[i] = +e.target.value; o.textContent = values[i].toFixed(2); clearTimeout(wait); wait = setTimeout(async () => { try { show(await get_(`ballot/${id}?weights=${values.join(',')}`)) } catch { /* the last reading stays on the page */ } }, 180) } })) })
  show(first)
  return h('section', { class: 'paper' }, kicker('One table, two ballots'), h('h2', {}, 'What would change this person’s mind?'), note(first.voted ? `They have already voted: ${first.voted}. This is how they would choose today.` : 'How they would choose if they voted now, and under other weights. It changes nothing in the world.'), inputs, out)
}
async function pairOf(a, b) {
  const p = await get_(`pair/${a}/${b}`)
  const side = x => h('section', {}, h('h2', {}, `${x.name} feels`), x.feelings.map(f => bar(f.name, f.value, { signed: ['affection', 'trust'].includes(f.id) })), h('details', {}, h('summary', {}, 'Deeper'), table(['Reading', ''], x.depth.map(d => [d.name, d.value.toFixed(2)]))), x.chemistry && table(['Attraction', ''], Object.entries(x.chemistry).map(([k, v]) => [k, v.toFixed(2)])), h('h3', {}, 'What stands in the way of a romance'), x.barriers.length ? h('ul', {}, x.barriers.map(t => h('li', {}, t))) : note('Nothing in this direction.'))
  return [h('h1', {}, 'Author Lab'), tabs('Two people'), h('div', { class: 'row' }, chooser('One', a, v => go(`play/${S.slot}/lab/pair/${v}/${b}`), b), chooser('Other', b, v => go(`play/${S.slot}/lab/pair/${a}/${v}`), a)),
    h('div', { class: 'faces' }, portrait(person(a)), portrait(person(b))), h('p', { class: 'lead' }, p.tie ? `${p.tie.kind}, ${p.tie.climate.toLowerCase()}. ${p.tie.step}. ${p.tie.public ? 'Public' : 'Not public'}.` : 'No romantic tie.'), h('div', { class: 'two' }, side(p.a), side(p.b)),
    h('details', { open: true }, h('summary', {}, 'Everything between them'), table(['When', 'What'], p.events.map(e => [clock(e.when), e.text])))]
}

// -- archive: volumes II and III of the Story Bible ------------------------------------------------------------------------------------
let voter = 'vit.eva', knob = 'margin', bill = 3
export function archivePage(d) {
  const again = () => window.dispatchEvent(new HashChangeEvent('hashchange')), v = d.voters.find(x => x.id === voter), name = person(voter).name
  const knobs = d.knobs.slice().sort((a, b) => b[knob] - a[knob]).slice(0, 8)
  return h('div', { class: 'sheetpage archive' }, h('div', { class: 'back' }, tap({ onclick: () => history.back() }, '‹ Back')), kicker('The Family & Civic Archive'), h('h1', { tabindex: '-1' }, 'Votes, money, ideas'), note('Recorded studies of the original town, with the European names of the same residents. They are about Port-Lune and nowhere else, and they say nothing about what will happen in your game.'),
    h('section', {}, kicker('EXP-07 · 600 full simulations'), h('h2', {}, 'Who gets the railway?'), d.towns.map(([t, r]) => h('div', { class: 'poll' }, h('small', {}, t), stack(r, VOTE))), legend(VOTE), note('Two hundred towns in each row. Without influence and gossip, the cooperative goes from 94 wins to 131.')),
    h('section', { class: 'paper' }, kicker('Character study · 25 adults'), h('h2', {}, 'One table, two ballots'), chooser('Resident', voter, x => { voter = x; again() }), v ? [VOTE.concat('Stayed home').map((o, i) => bar(o, v.row[i] / 200, { text: `${v.row[i]} of 200`, tone: 'c' + i })), note(`How ${name} voted in two hundred versions of the same week.`)] : note(`${name} is too young to vote.`)),
    h('section', {}, kicker('EXP-08 and EXP-16'), h('h2', {}, 'Can a family name pay a bill?'), h('label', { class: 'chooser' }, 'An unexpected expense of', h('select', { onchange: e => { bill = +e.target.value; again() } }, d.bills.bills.map((b, i) => h('option', { value: i, selected: i === bill }, `${b} crowns`)))),
      d.houses.map((x, i) => bar(S.cast.houses.find(k => k.id === x.id).name, d.bills.never[i][bill], { text: `${d.bills.median_days[i][bill] > 182 ? 'beyond 182' : d.bills.median_days[i][bill]} days · ${(d.bills.never[i][bill] * 100).toFixed(1)}% never`, tone: 'wine' })), note('Days until an ordinary household could pay, and how often half a year was not enough.'),
      table(['House', 'Ordinary week', 'Extra days in debt after 60 crowns'], d.houses.map(x => [S.cast.houses.find(k => k.id === x.id).name, `${x.weekly > 0 ? '+' : ''}${x.weekly.toFixed(1)}`, x.shock.toFixed(1)]))),
    h('section', {}, kicker('EXP-S · 648 simulations'), h('h2', {}, 'Which settings move the result?'), h('div', { class: 'daypick' }, [['margin', 'Vote margin'], ['turnout', 'Turnout'], ['debt', 'Debt']].map(([k, t]) => tap({ class: knob === k ? 'on' : '', 'aria-pressed': knob === k, onclick: () => { knob = k; again() } }, t))), knobs.map(k => bar(k.name, k[knob] / 2.1, { text: k[knob].toFixed(2) })), note('How strongly the result answers to each setting. Not in which direction.')),
    h('section', {}, kicker('Seed 42 · the industrial experiment'), h('h2', {}, 'Four possible Sundays'), d.sundays.map(s => h('article', { class: 'proposal' }, h('h3', {}, s.title), stack(s.votes, VOTE), h('p', {}, `${s.result}.${s.sales ? ` Sales ${s.sales[0]}, local contracts ${s.sales[1]}, rent ${s.sales[2]}. The works kept ${s.kept} crowns.` : ' No industrial scheme.'}`))), note('In the workers’ charter the first two options tied, and the rules postpone a tie.')),
    h('section', {}, kicker('Volume III'), h('h2', {}, 'A social laboratory'), d.essays.map(e => h('details', { class: 'essay' }, h('summary', {}, h('span', {}, h('small', {}, e.tag), h('b', {}, e.title))), e.blocks.map(b => [b.h && h('h3', {}, b.h), b.p.map(t => h('p', {}, t))])))))
}
