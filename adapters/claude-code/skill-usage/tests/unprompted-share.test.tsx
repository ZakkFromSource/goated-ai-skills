// The pane leads with unprompted skill loads and the usual share (Ticket 127).

import { expect, test } from 'claude-code/testing'
import type { TestBody } from 'claude-code/testing'

import type { AllTime, Counts, Origin, SessionSummary, UsageEvent } from '../types'
import { addSession, allTimeOf, summarize } from '../hooks/classify'
import { loggedTotal } from '../hooks/usage-log'
import { reportText } from '../hooks/view'

const PANE = {
  plugin: 'skill-usage',
  component: 'Pane',
  requestId: 'skill-usage',
  props: { title: 'Skill usage', isFocused: false, bodyColumns: 60, placement: 'dock', scroll: { offset: 0, bodyRows: 80 }, view: {} },
} as const

/** A finished session's summary with these loads, and anything else given. */
const summary = (loads: Record<string, Counts<Origin>>, more: Partial<SessionSummary> = {}): SessionSummary => ({
  loads,
  nudges: {},
  router: 'off',
  lastUsed: {},
  version: 4,
  ...more,
})

/** Answers the mod's state from `stored`; the returned mount draws the pane on a surface. */
function rig(...[$, on, stored]: [...Parameters<TestBody>, Record<string, unknown>]) {
  on('clock.now', () => ({ value: 100_000 }))
  on('state.get', (_, request) => {
    const key = (request as { key: string }).key
    return { value: key in stored ? { value: stored[key], version: 1 } : { value: undefined, version: 0 } }
  })
  on('state.set', () => ({ value: { isSet: true, version: 2 } }))
  return async (surface: 'terminal' | 'desktop' = 'desktop') => {
    const ui = await $.ui.mount({ ...PANE, surface })
    const svgs = await ui.findAll({ type: 'Svg' })
    const texts = (await ui.findAll({ type: 'Text' })).map(t => t.text)
    await ui.unmount()
    return { still: String(svgs[0]?.props.source ?? ''), alt: String(svgs[0]?.props.alt ?? ''), texts }
  }
}

/** The Session tab drawn over a session resumed from `baseline`, with `allTime` the stored sessions. */
const sessionWith = (baseline: SessionSummary, allTime?: AllTime) => ({
  tab: 'session',
  events: { shape: 'events-4', value: [] },
  baseline: { shape: 'summary-1', value: baseline },
  ...(allTime ? { allTime: { shape: 'all-time-2', value: allTime } } : {}),
})

const CENTRE_TOP = /<text [^>]*>([^<]*unprompted)<\/text>/

test("the centre reads the session's unprompted share: loads the user caused count in neither part", async ($, on) => {
  const loads = { a: { 'self-initiated': 6 }, b: { 'router-routed': 2 }, c: { 'hook-nudged': 5 }, d: { 'user-named': 2 } }
  const { still } = await rig($, on, sessionWith(summary(loads)))()
  // 8 free of 13 free or forced: 62%.
  expect(CENTRE_TOP.exec(still)?.[1]).toBe('62% unprompted')
  // Distinct skills loaded, the user's included.
  expect(still).toContain('>4 loaded<')
  expect(still).not.toContain('handled')
})

test('near miss: more loads the user caused leave the share as it was', async ($, on) => {
  const loads = { a: { 'self-initiated': 6 }, b: { 'router-routed': 2, 'user-slash': 7 }, c: { 'hook-nudged': 5 }, d: { 'user-named': 9 } }
  const { still } = await rig($, on, sessionWith(summary(loads)))()
  expect(CENTRE_TOP.exec(still)?.[1]).toBe('62% unprompted')
})

// ---------- the empty ring, the usual share, and the ring's tone -------------------

/** Stored totals of `sessions` sessions with these loads, and of one project's when `project` is given. */
const stored = (sessions: number, loads: Record<string, Counts<Origin>>, project?: { key: string; sessions: number; loads: Record<string, Counts<Origin>> }): AllTime => ({
  sessions,
  loads,
  nudges: {},
  router: {},
  lastUsed: {},
  ...(project ? { byProject: { [project.key]: { sessions: project.sessions, loads: project.loads, nudges: {}, router: {}, lastUsed: {} } } } : {}),
})

const usualOf = (still: string) => [/>usual ([^<]*)</.exec(still)?.[1], /class="usual-tick" data-share="(\d+)"/.exec(still)?.[1]]

test("a session whose loads were all the user's shows an empty ring and a dash, with the usual share", async ($, on) => {
  const { still, alt } = await rig($, on, sessionWith(summary({ tdd: { 'user-slash': 3 } }), stored(2, { tdd: { 'self-initiated': 2, 'hook-nudged': 2 } })))()
  expect(CENTRE_TOP.exec(still)?.[1]).toBe('— unprompted')
  expect(still).not.toContain('share-ring')
  expect(usualOf(still)).toEqual(['50%', '50'])
  expect(alt).toContain('Unprompted share of skill loads: none counted yet')
  // Near miss: one free load fills the ring.
  expect(still).not.toContain('100% unprompted')
})

test('near miss: one free load draws the ring, full', async ($, on) => {
  const { still } = await rig($, on, sessionWith(summary({ tdd: { 'user-slash': 3, 'self-initiated': 1 } })))()
  expect(CENTRE_TOP.exec(still)?.[1]).toBe('100% unprompted')
  expect(still).toMatch(/class="share-ring"[^>]*stroke-dasharray="100 100"/)
  // With nothing stored, the usual is not known yet, and no tick is drawn.
  expect(usualOf(still)).toEqual(['—', undefined])
})

test('the usual share is every project’s while this project has fewer than 5 stored sessions', async ($, on) => {
  const all = stored(6, { a: { 'self-initiated': 1, 'hook-nudged': 1 } }, { key: 'p1', sessions: 4, loads: { a: { 'self-initiated': 1 } } })
  const { still } = await rig($, on, sessionWith(summary({}, { project: 'p1' }), all))()
  expect(usualOf(still)).toEqual(['50%', '50'])
})

test('the usual share is this project’s own once it has 5 stored sessions', async ($, on) => {
  const all = stored(6, { a: { 'self-initiated': 1, 'hook-nudged': 1 } }, { key: 'p1', sessions: 5, loads: { a: { 'self-initiated': 1 } } })
  const { still } = await rig($, on, sessionWith(summary({}, { project: 'p1' }), all))()
  expect(usualOf(still)).toEqual(['100%', '100'])
})

test('the ring is the load colour at a low share and a high one, never a good or bad tone', async ($, on) => {
  const low = summary({ a: { 'self-initiated': 1, 'hook-nudged': 9 } })
  const high = summary({ a: { 'self-initiated': 9, 'hook-nudged': 1 } })
  const state: Record<string, unknown> = sessionWith(low, stored(1, { a: { 'self-initiated': 3, 'hook-nudged': 1 } }))
  const draw = rig($, on, state)
  const ringOf = (still: string) => /<circle class="share-ring"[^>]*stroke="([^"]+)"[^>]*stroke-dasharray="(\d+) 100"/.exec(still)?.slice(1)
  const atLow = await draw()
  state.baseline = { shape: 'summary-1', value: high }
  const atHigh = await draw()
  // The load colour, not the green, amber or red of a rate.
  expect(ringOf(atLow.still)).toEqual(['#6cb6ff', '10'])
  expect(ringOf(atHigh.still)).toEqual(['#6cb6ff', '90'])
  // The tick sits at the usual share, 75%: three quarters round from the top, on the ring's left.
  expect(atLow.still).toMatch(/class="usual-tick" data-share="75" x1="169" y1="180" x2="161" y2="180"/)
})

// ---------- friction and the Hooks label --------------------------------------------

/** One turn's events: a prompt, a write, and the design hold shown `times` times, then answered by loading the skill. */
const heldTurn = (t: number, times: number) => [
  { kind: 'prompt', t, named: [] },
  { kind: 'write', t: t + 1 },
  ...Array.from({ length: times }, (_, i) => ({ kind: 'nudge', t: t + 2 + i, hook: 'design', named: ['software-design-principles'], holdKind: 'justified-skip' })),
  { kind: 'load', t: t + 10, skill: 'software-design-principles', via: 'tool', isSubagent: false },
]

const hooksLabelOf = (still: string) => [...(/<g class="hooks-label">(.*?)<\/g>/.exec(still)?.[1] ?? '').matchAll(/<text [^>]*>(.*?)<\/text>/g)].map(m => m[1])

test('a gate held three times in one turn and then answered counts as one settled hold and two repeats', async ($, on) => {
  const { still, alt } = await rig($, on, { tab: 'session', events: { shape: 'events-4', value: heldTurn(1, 3) } })()
  expect(hooksLabelOf(still)).toEqual(['100% · 1.0/turn', '+2.0 repeats'])
  expect(alt).toContain('Hooks: 100% handled · 1.0/turn · +2.0 repeats.')
})

test('near miss: a gate held once in each of three turns counts three settled holds and no repeats', async ($, on) => {
  const { still } = await rig($, on, { tab: 'session', events: { shape: 'events-4', value: [...heldTurn(1, 1), ...heldTurn(20, 1), ...heldTurn(40, 1)] } })()
  expect(hooksLabelOf(still)).toEqual(['100% · 1.0/turn', '+0.0 repeats'])
})

const olderSummary = summary({}, { nudges: { design: { followed: 2 } }, writingTurns: { routed: 0, late: 0, none: 2 } })

test('a summary stored before repeats were counted still reads, with no repeats figure', async ($, on) => {
  expect(hooksLabelOf((await rig($, on, sessionWith(olderSummary))()).still)).toEqual(['100% · 1.0/turn'])
})

test('near miss: a summary that kept its repeats shows the figure', async ($, on) => {
  expect(hooksLabelOf((await rig($, on, sessionWith({ ...olderSummary, repeats: 1 }))()).still)).toEqual(['100% · 1.0/turn', '+0.5 repeats'])
})

// ---------- badges, the Session tab's order, and the ledger --------------------------

test('the Hooks label counts unanswered holds in red; the red badge is gone and the other three badges show', async ($, on) => {
  const s = summary({}, { nudges: { design: { followed: 1, unanswered: 1, pending: 1 } }, refsUnloaded: 2, subagents: { spawns: 1, starts: 0, bodyReads: 0 } })
  const { still, alt } = await rig($, on, sessionWith(s))()
  expect(still).toMatch(/<g class="hooks-label"><text [^>]*>50%<\/text><text [^>]*><tspan fill="#e8654f">1 unanswered<\/tspan><\/text><\/g>/)
  // No red badge on Hooks' corner.
  expect(still).not.toMatch(/fill="#e8654f"\/><text/)
  // Waiting (amber), reads before loading (pink) and subagents started (blue) still show.
  expect(still).toContain('>×1</text>')
  expect(still).toMatch(/fill="#f07aa8" stroke="#ffa62b"[^>]*\/><text[^>]*>2<\/text>/)
  expect(still).toContain('spawn-badge')
  expect(alt).toContain('Hooks: 50% handled · 1 unanswered.')
  expect(alt).not.toContain('not followed')
})

test('near miss: with no hold unanswered, the Hooks label says nothing of it', async ($, on) => {
  const { still } = await rig($, on, sessionWith(summary({}, { nudges: { design: { followed: 1 } } })))()
  expect(hooksLabelOf(still)).toEqual(['100%'])
  expect(still).not.toContain('unanswered')
})

test('the Session tab shows the map, a summary line of Routes and Writing turns, the ledger, the feed, the hooks, then references', async ($, on) => {
  const s = summary(
    { tdd: { 'self-initiated': 1 } },
    {
      nudges: { design: { followed: 1 } },
      routes: { route: 1 },
      routeSkills: { tdd: { standard: 1 } },
      sideSessions: { 'mcp__ccd_session__start_session': { card: 1 } },
      writingTurns: { routed: 1, late: 0, none: 0 },
      holds: { strict: 1 },
      overrides: { 'skip tdd': 1 },
      subagents: { spawns: 1, starts: 0, bodyReads: 0 },
    },
  )
  const { texts } = await rig($, on, { ...sessionWith(s), events: { shape: 'events-4', value: [{ kind: 'prompt', t: 1, named: [] }] } })('terminal')
  const at = (text: string) => texts.indexOf(text)
  expect(at('Routes: 1 routed · Writing turns: 1 routed')).toBeGreaterThan(-1)
  expect(at('Routes: 1 routed · Writing turns: 1 routed')).toBeLessThan(at('Skills this session'))
  expect(at('Skills this session')).toBeLessThan(at('Activity'))
  expect(at('Activity')).toBeLessThan(at('Hooks this session'))
  expect(at('Hooks this session')).toBeLessThan(at('References this session'))
  // The parts that moved to All time are not on the Session tab.
  expect(texts.filter(t => /Routed skills|Side sessions|Adapter holds|Overrides|Subagents:/.test(t))).toEqual([])
})

/** The bars a mounted pane draws, as their colour and width. */
async function barsOf(...[$, on, stored]: [...Parameters<TestBody>, Record<string, unknown>]) {
  on('clock.now', () => ({ value: 100_000 }))
  on('state.get', (_, request) => {
    const key = (request as { key: string }).key
    return { value: key in stored ? { value: stored[key], version: 1 } : { value: undefined, version: 0 } }
  })
  on('state.set', () => ({ value: { isSet: true, version: 2 } }))
  const ui = await $.ui.mount({ ...PANE, surface: 'terminal' })
  const bars = (await ui.findAll({ type: 'Box' })).flatMap(b => (b.props.backgroundColor ? [[b.props.backgroundColor, b.props.width]] : []))
  const texts = (await ui.findAll({ type: 'Text' })).map(t => t.text)
  await ui.unmount()
  return { bars, texts }
}

test('a skill loaded twice by the agent and once after a hold shows a ledger bar of 2 free and 1 forced, "2/3"', async ($, on) => {
  const { bars, texts } = await barsOf($, on, sessionWith(summary({ tdd: { 'self-initiated': 2, 'hook-nudged': 1, 'user-named': 4 } })))
  expect(texts).toContain('2/3')
  // The user's four loads are in neither part, and a row says so.
  expect(texts).toContain('+4 by you')
  expect(bars).toEqual([['#4b93e4', '67%'], ['warning', '33%']])
})

test("near miss: a skill only the user loaded has an empty bar and 0/0", async ($, on) => {
  const { bars, texts } = await barsOf($, on, sessionWith(summary({ tdd: { 'user-slash': 2 } })))
  expect(texts).toContain('0/0')
  expect(bars).toEqual([])
})

// ---------- All time: the strip and the ledger --------------------------------------

/** 25 stored sessions, the i-th with i free loads and 25 - i forced, each with a route line that required tdd. */
function storedSessions(): AllTime {
  const list = Array.from({ length: 25 }, (_, n) => {
    const i = n + 1
    return [`s:${i}`, { t: i, summary: summary({ a: { 'self-initiated': i, 'hook-nudged': 25 - i } }, { routes: { route: 1 }, routeSkills: { tdd: { standard: 1 } } }) }] as const
  })
  const all = allTimeOf(list, null, 300, 's:none').total
  if (!all) throw new Error('no total')
  return all
}

test('All time opens with the strip of the last 20 sessions, with a line at the usual share, and shows the parts the Session tab dropped', async ($, on) => {
  const state = { tab: 'all', events: { shape: 'events-4', value: [] }, allTime: { shape: 'all-time-2', value: storedSessions() } }
  on('clock.now', () => ({ value: 100_000 }))
  on('state.get', (_, request) => {
    const key = (request as { key: string }).key
    return { value: key in state ? { value: (state as Record<string, unknown>)[key], version: 1 } : { value: undefined, version: 0 } }
  })
  on('state.set', () => ({ value: { isSet: true, version: 2 } }))
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  const svgs = await ui.findAll({ type: 'Svg' })
  const texts = (await ui.findAll({ type: 'Text' })).map(t => t.text)
  await ui.unmount()
  const strip = String(svgs[0]?.props.source)
  // The strip comes first: the oldest 6 stored sessions are left out; sessions 7 to 25 are bars, and the running one,
  // with no load, a dot.
  const bars = [...strip.matchAll(/class="strip-bar" data-share="(\d+)"/g)].map(m => Number(m[1]))
  expect(bars.length).toBe(19)
  expect(bars[0]).toBe(28)
  expect(bars.at(-1)).toBe(100)
  expect([...strip.matchAll(/class="strip-empty"/g)].length).toBe(1)
  // 325 free of 625: the usual 52%.
  expect(strip).toContain('class="strip-usual" data-share="52"')
  expect(String(svgs[0]?.props.alt)).toMatch(/^Unprompted share of the last 20 sessions, oldest first: 28%, /)
  expect(texts.indexOf('Unprompted share')).toBe(0)
  expect(texts.some(t => t.includes('Routed skills: tdd 25'))).toBe(true)
})

test("All time's ledger reads as the Session tab's: a skill loaded freely 5 times and after a hold 3 times shows 5 free and 3 forced, \"5/8\"", async ($, on) => {
  const all = stored(2, { tdd: { 'self-initiated': 3, subagent: 2, 'hook-nudged': 3 } })
  const { bars, texts } = await barsOf($, on, { tab: 'all', events: { shape: 'events-4', value: [] }, allTime: { shape: 'all-time-2', value: all } })
  expect(texts).toContain('Skills')
  expect(texts).toContain('5/8')
  // 5 and 3 of 8 round to 63% and 38%; the largest gives up the point over 100%, as every meter's does.
  expect(bars.slice(0, 2)).toEqual([['#4b93e4', '62%'], ['warning', '38%']])
})

// ---------- the report --------------------------------------------------------------

test('the report gives the unprompted share, its usual, and friction, for this session and all time', async () => {
  const session = summary({ a: { 'self-initiated': 6 }, b: { 'router-routed': 2 }, c: { 'hook-nudged': 5 }, d: { 'user-named': 2 } }, {
    nudges: { design: { followed: 1 } },
    writingTurns: { routed: 1, late: 0, none: 0 },
    repeats: 2,
  })
  const before = stored(3, { a: { 'self-initiated': 1, 'hook-nudged': 1 } })
  const text = reportText(addSession(before, session), null, null, { session, stored: before })
  expect(text).toContain('## Unprompted share\n\n- This session: 62% (8 free, 5 after a hold) · usual 50%\n- All time: 60% (9 free, 6 after a hold)')
  expect(text).toContain('## Friction\n\n- This session: 100% handled · 1.0/turn · +2.0 repeats\n- All time: 100% handled · 1.0/turn · +2.0 repeats')
  // Near miss: with no session given, only All time's lines.
  expect(reportText(before, null)).toContain('## Unprompted share\n\n- All time: 50% (1 free, 1 after a hold)')
})

test('sessions read from the GOATED usage log add to the share but nothing to friction', async () => {
  const events: UsageEvent[] = [
    { kind: 'prompt', t: 1, named: [] },
    { kind: 'nudge', t: 2, hook: 'design', named: ['software-design-principles'], holdKind: 'justified-skip' },
    { kind: 'load', t: 3, skill: 'software-design-principles', via: 'tool', isSubagent: false },
    { kind: 'load', t: 4, skill: 'tdd', via: 'tool', isSubagent: false },
  ]
  const logged = loggedTotal([{ adapter: 'another-adapter', session: 'x', project: 'p1', events }])
  expect(logged?.loads).toEqual({ 'software-design-principles': { 'hook-nudged': 1 }, tdd: { 'self-initiated': 1 } })
  expect(logged?.friction).toBeUndefined()
  expect(logged?.byProject?.p1?.friction).toBeUndefined()
  // It still joins the strip, at its last entry's time.
  expect(logged?.recent).toEqual([{ t: 4, free: 1, forced: 1 }])
  // Near miss: the same session heard by the mod counts its settled hold.
  const { timeline: _, ...heard } = summarize(events)
  expect(addSession(null, heard).friction).toEqual({ settled: 1, turns: 0, repeats: 0, repeatTurns: 0 })
})
