// Renders portrait models (JSON on stdin) to SVG files. The drawing itself lives in art.js.
function render(tag, props) {
  const inside = [props.children].flat(10).filter(x => x || x === 0).join('')
  if (!tag) return inside
  const attrs = Object.entries(props).filter(([k, v]) => !['children', 'style', 'key'].includes(k) && v != null)
    .map(([k, v]) => ' ' + (k === 'viewBox' ? k : k.replace(/[A-Z]/g, m => '-' + m.toLowerCase())) + '="' + v + '"').join('')
  return '<' + tag + attrs + '>' + inside + '</' + tag + '>'
}
const fs = require('fs'), path = require('path')
let clip = 'clip'
global.E = { jsx: render, jsxs: render }
global.y = { memo: x => x, useId: () => clip }
const draw = require('./art.js')
const IRIS = { blue: '#367797', grey: '#617580', green: '#3c7654', brown: '#673a20', hazel: '#9a652c' }
for (const p of JSON.parse(fs.readFileSync(0, 'utf8'))) {
  const f = p.features
  clip = 'c' + p.id.slice(4) + p.expression
  let svg = draw(p).replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ')
  svg = svg.replace(/<ellipse cx="(42.2|57.8)" cy="46.4"[^>]*><\/ellipse>/g, (_, x) => `<circle cx="${x}" cy="46.4" r="2.45" stroke="#291e18" stroke-width=".7" fill="${IRIS[f.eyes]}"/><circle cx="${x}" cy="46.4" r="1.12" fill="#18181b"/>`)
  if (f.detail === 'freckles') svg = svg.replace('</svg>', [36, 39, 41, 59, 61, 64].map(x => `<circle cx="${x}" cy="${50 + x % 3}" r=".67" fill="#a65e38"/>`).join('') + '</svg>')
  fs.writeFileSync(path.join(process.argv[2], `${p.id}.${p.expression}.svg`), svg)
}
