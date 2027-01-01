// Small building blocks. Text always enters the page as text, never as markup.
export function h(tag, props, ...kids) {
  const el = document.createElement(tag)
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue
    if (k === 'class') el.className = v
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v)
    else if (k === 'style') for (const [a, b] of Object.entries(v)) el.style.setProperty(a, b)
    else if (k === 'value') el.value = v
    else el.setAttribute(k, v === true ? '' : v)
  }
  add(el, kids)
  return el
}
export function add(el, kids) {
  for (const k of kids.flat(9)) if (k !== null && k !== undefined && k !== false && k !== '') el.append(k.nodeType ? k : String(k))
  return el
}
export const $ = s => document.querySelector(s)
export const NS = 'http://www.w3.org/2000/svg'
export function svg(tag, attrs, ...kids) {
  const el = document.createElementNS(NS, tag)
  for (const [k, v] of Object.entries(attrs || {})) el.setAttribute(k, v)
  for (const k of kids.flat(5)) if (k) el.append(k)
  return el
}

export const button = (text, onclick, kind = '', more = {}) => h('button', { type: 'button', class: 'btn ' + kind, onclick, ...more }, text)
export const tap = (attrs, ...kids) => h('button', { type: 'button', ...attrs }, ...kids)
export const kicker = text => h('p', { class: 'kicker' }, text)
export const note = text => h('p', { class: 'note' }, text)
export const ornament = () => h('div', { class: 'ornament', 'aria-hidden': 'true' }, '◆')
export const clock = w => w.day ? `${w.weekday} ${w.time}` : w.ago

export function portrait(p, size = '', face) {
  return h('span', { class: `portrait ${size} ${p.house ? p.house.replace('.', '-') : ''}` },
    h('img', { src: `/assets/portraits/${p.id}.${face || p.face || 'calm'}.svg`, alt: '', width: 128, height: 128, loading: size === 'big' ? 'eager' : 'lazy' }))
}
export function medal(p, onclick, extra) {
  return tap({ class: 'medal', onclick, 'aria-label': `${p.name}${extra ? ', ' + extra : ''}` }, portrait(p), h('b', {}, p.name), extra && h('small', {}, extra))
}
export function bar(label, value, { before, signed, text, tone = '' } = {}) {
  const at = v => signed ? (v + 1) / 2 * 100 : v * 100
  const fill = signed ? { left: Math.min(50, at(value)) + '%', width: Math.abs(at(value) - 50) + '%' } : { left: '0', width: Math.max(0, Math.min(100, at(value))) + '%' }
  return h('div', { class: 'bar ' + tone }, h('span', {}, label), h('b', {}, text ?? (signed && value > 0 ? '+' : '') + Math.round(value * 100)),
    h('div', { class: 'track' + (signed ? ' signed' : '') }, h('i', { style: fill, class: signed && value < 0 ? 'neg' : '' }), before !== undefined && before !== null && h('u', { style: { left: at(before) + '%' }, title: 'At the beginning' })))
}
// A line of values over days. The numbers are in the caption, so nobody needs to read the picture.
export function line(values, label, colour = 'var(--wine)') {
  if (values.length < 2) return null
  const lo = Math.min(...values), hi = Math.max(...values), d = hi - lo || 1
  const pts = values.map((v, i) => `${(i / (values.length - 1) * 296 + 2).toFixed(1)},${(52 - (v - lo) / d * 44).toFixed(1)}`)
  const s = svg('svg', { viewBox: '0 0 300 60', class: 'line', role: 'img', 'aria-label': label }, svg('polyline', { points: pts.join(' '), fill: 'none', 'stroke-width': 2.2, 'stroke-linejoin': 'round' }), svg('circle', { cx: pts.at(-1).split(',')[0], cy: pts.at(-1).split(',')[1], r: 3.5 }))
  s.style.color = colour
  return h('figure', { class: 'chart' }, s, h('figcaption', {}, label))
}
export function stack(rows, names) {
  const total = rows.reduce((a, b) => a + b, 0) || 1
  return h('div', { class: 'stack', role: 'img', 'aria-label': rows.map((v, i) => `${names[i]} ${v}`).join(', ') }, rows.map((v, i) => v > 0 && h('i', { class: 'c' + i, style: { 'flex-grow': v / total } }, v / total > .07 ? v : '')))
}
export const legend = names => h('p', { class: 'legend' }, names.map((n, i) => h('span', {}, h('i', { class: 'c' + i }), n)))

let back = null
export function sheet(title, body, { closable = true, kind = '', onclose } = {}) {
  close()
  back = document.activeElement
  const box = h('section', { class: 'sheet ' + kind, role: 'dialog', 'aria-modal': 'true', 'aria-label': title, tabindex: '-1' },
    closable && tap({ class: 'x', 'aria-label': 'Close', onclick: () => { close(); onclose && onclose() } }, '×'), body)
  const veil = h('div', { class: 'veil', onclick: e => { if (e.target === veil && closable) { close(); onclose && onclose() } } }, box)
  veil.addEventListener('keydown', e => {
    if (e.key === 'Escape' && closable) { close(); onclose && onclose() }
    if (e.key !== 'Tab') return
    const all = [...box.querySelectorAll('button,a,input,select,textarea')].filter(x => !x.disabled)
    if (!all.length) return
    if (e.shiftKey && (document.activeElement === all[0] || document.activeElement === box)) { e.preventDefault(); all.at(-1).focus() }
    else if (!e.shiftKey && document.activeElement === all.at(-1)) { e.preventDefault(); all[0].focus() }
  })
  $('#layer').replaceChildren(veil)
  document.body.classList.add('held')
  box.focus({ preventScroll: true })
  return box
}
export function close() {
  if (!$('#layer').firstChild) return
  $('#layer').replaceChildren()
  document.body.classList.remove('held')
  back && back.isConnected && back.focus({ preventScroll: true })
}
export const isOpen = () => !!$('#layer').firstChild
let timer
export function toast(text, bad = false) {
  const t = $('#toast')
  t.textContent = text
  t.className = 'on' + (bad ? ' bad' : '')
  clearTimeout(timer)
  timer = setTimeout(() => { t.className = '' }, 5200)
}
export function confirmBox(title, text, yes, onyes) {
  sheet(title, [h('h2', {}, title), h('p', {}, text), h('div', { class: 'row' }, button(yes, () => { close(); onyes() }, 'wine'), button('Keep things as they are', close))])
}
