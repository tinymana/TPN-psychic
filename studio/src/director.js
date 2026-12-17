// The vision mixer. Reads the script and cuts the show. Same segment, same cuts, every time.
//   a card turns over: overhead.  something unexpected: a slow push in.  a foolish question: nobody speaks, nobody cuts.
const hash = s => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return (h >>> 0) / 4294967296 }
/** The producer's seven buttons. */
export const CUTS = { 1: 'main', 2: 'linda', 3: 'spread', 4: 'ball', 5: 'xcu', 6: 'CARD', 7: 'wide' }
/** Returns shots: {s, e, cam, full?, card?}. cam is one of the parlour's cameras, or 'card' for a card that fills the screen. */
export function direct(seg) {
  const out = [], L = seg.lines.filter(l => !l.do), C = seg.cards || []; let rank = -1
  const cut = (s, cam, o = {}) => { s = Math.max(0, +s.toFixed(2)); const p = out.at(-1), pri = o.pri || 0; if (p && s - p.s < (pri > 1 ? .5 : 1.25)) { if (pri >= rank) out.pop(); else return } else if (p && p.cam === cam && p.card === o.card && pri < 1) return; out.push({ s, cam, ...o }); rank = pri }
  if (seg.kind === 'opening') return [{ s: 0, e: seg.drop, cam: 'main', full: 'opening' }, { s: seg.drop, e: seg.drop + 4.4, cam: 'main', full: 'logo' }, { s: seg.drop + 4.4, e: seg.dur, cam: 'wide', full: 'ending' }]
  if (seg.lead > 1) cut(0, 'wide', { full: 'card' }); cut(Math.max(0, seg.lead - .2), seg.kind === 'welcome' ? 'push' : 'main', { pri: 1 })
  // everything that happens, in order
  const E = [...L.map((l, i) => ({ at: l.s, l, i })), ...seg.cues.map(c => ({ at: c.s, c }))].sort((a, b) => a.at - b.at); let prev = '', onCard = 0, single = 'linda', sinceMain = 0
  const solo = r => r < .30 ? 'linda' : r < .46 ? 'side' : r < .62 ? 'side2' : r < .86 ? 'main' : 'linda_l'
  for (const e of E) {
    if (e.c) { const c = e.c, r = hash(seg.id + c.s.toFixed(1))
      if (c.do === 'shuffle') { cut(c.s + .05, r < .55 ? 'hands' : 'main', { pri: 1 }); if (c.d > 3.4) cut(c.s + c.d * .6, r < .55 ? 'linda' : 'hands', { pri: 1 }) }
      else if (c.do === 'deal') cut(c.s, 'spread', { pri: 2 }); else if (c.do === 'reveal') { cut(c.s - .1, 'spread', { pri: 2 }); onCard = +c.arg }
      else if (c.do === 'ball' && /^(on|show|static)/.test(c.arg)) cut(c.s + .1, /^on/.test(c.arg) ? 'ballwide' : 'ball', { pri: 2 }); else if (c.do === 'phone' && c.arg.startsWith('ring')) cut(c.s + .1, 'phone', { pri: 1 }); else if (c.do === 'phone' && c.arg === 'pickup') cut(c.s + .5, 'linda', { pri: 1 })
      else if (c.do === 'candle') { cut(c.s - .1, 'candle', { pri: 2 }); cut(c.s + 1.9, 'linda', { pri: 1 }) } else if (c.do === 'cookie') { cut(c.s, 'hands', { pri: 2 }) } else if (c.do === 'zodiac') cut(c.s, 'linda_r', { pri: 1 }); else if (c.do === 'question' && c.arg !== 'off') cut(c.s, 'linda', { pri: 1 })
      else if (c.do === 'beat' && +c.arg >= 1.1) { const p = L.findLast(l => l.e <= c.s + .05), q = p?.look === 'cards' && out.at(-1)?.cam === 'spread'; if (!q) cut(Math.max(out.at(-1).s + 1.25, c.s + .04), +c.arg >= 1.9 ? 'slow' : 'xcu', { pri: 1, hold: 1 }) }
      prev = c.do; continue }
    const l = e.l, r = hash(seg.id + e.i), d = l.e - l.s, at = l.s - .12; if (l.who !== 'linda') continue
    if (l.card && l.card !== out.at(-1)?.card && onCard === l.card && d > 1.6 && !out.some(s => s.card === l.card)) { cut(Math.max(at, out.at(-1).s + 1.5), 'card', { card: l.card, pri: 2 }); const h = Math.min(Math.max(2.6, d * .5), 4.2); if (l.e - l.s > h + .9) cut(l.s + h, l.mood === 'shocked' || l.mood === 'suspicious' ? 'slow' : 'linda', { pri: 1 }); prev = 'card'; continue }
    const last = out.at(-1), busy = last.cam === 'card' && at < last.s + 2.4
    if (last.cam === 'slow' && l.mood !== 'laugh' && d < 4 && prev === 'beat') { prev = 'line'; continue }                          // let the push in finish
    if (busy) { prev = 'line'; continue }
    if (l.act === 'camlean' || l.mood === 'whisper') cut(at, 'xcu', { pri: 1 }); else if (l.look === 'ball') cut(at, r < .5 ? 'ballwide' : 'ball', { pri: 1 }); else if (/shocked/.test(l.mood)) cut(at, 'slow', { pri: 1 }); else if (l.look === 'phone') cut(at, 'phone', { pri: 1 })
    else if (last.cam === 'spread' || last.cam === 'card' || last.cam === 'hands' || last.cam === 'ball') cut(at, 'linda', { pri: 1 }); else if (prev !== 'line' || hash(e.i + seg.id) < .36) { single = solo(r); cut(at, single) }
    if (d > 6.5 && out.at(-1).s < l.s + d * .5 - 1.5) cut(l.s + d * .55, out.at(-1).cam === 'linda' ? (r < .5 ? 'main' : 'side') : 'linda'); prev = 'line' }
  return out.map((s, i) => ({ ...s, e: out[i + 1]?.s ?? seg.dur }))
}
export const shotAt = (S, t) => { let a = S[0]; for (const s of S) if (s.s <= t) a = s; return a }
