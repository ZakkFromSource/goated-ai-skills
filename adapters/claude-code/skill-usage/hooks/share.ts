// The pane's headline measures (Ticket 127): the unprompted share of skill
// loads, the usual share it is read against, and friction, the holds a writing
// turn met. Plain numbers from summaries and totals; view.tsx and picture.tsx
// put them in words and on the map.

import type { AllTime, Counts, Friction, Measures, Origin, Outcome } from '../types'
import { followCounts } from './meaning'

/** Loads the stack caused on its own: the agent chose the skill, a route line required it, or a subagent chose it. */
const FREE_ORIGINS: readonly Origin[] = ['self-initiated', 'router-routed', 'subagent']
/** Loads that came only after a hold asked for them. Loads the user caused (`user-slash`, `user-named`) are in neither part. */
const FORCED_ORIGINS: readonly Origin[] = ['hook-nudged']

/** Loads split into free and forced, the user's left out of both. */
export type Split = { free: number; forced: number }

const sum = (c: Counts<Origin> | undefined, origins: readonly Origin[]) => origins.reduce((n, o) => n + (c?.[o] ?? 0), 0)

/** One skill's loads by origin, split into free and forced. */
export const splitOf = (c: Counts<Origin> | undefined): Split => ({ free: sum(c, FREE_ORIGINS), forced: sum(c, FORCED_ORIGINS) })

/** Every skill's loads, split into free and forced. */
export function splitLoads(loads: Record<string, Counts<Origin>>): Split {
  const out: Split = { free: 0, forced: 0 }
  for (const c of Object.values(loads)) {
    const s = splitOf(c)
    out.free += s.free
    out.forced += s.forced
  }
  return out
}

/** The unprompted share as a whole percentage; null with no free or forced load to make it from, never a 0% or 100% from nothing. */
export const sharePercent = (s: Split): number | null => (s.free + s.forced === 0 ? null : Math.round((s.free / (s.free + s.forced)) * 100))

/** How many stored sessions a project needs before its usual share is its own rather than every project's. */
export const OWN_USUAL_FROM = 5

/**
 * The usual unprompted share a session is read against: this project's across its stored sessions once it has
 * `OWN_USUAL_FROM` or more, every project's before that; null with no free or forced load stored. `stored` holds the
 * stored sessions only, not the running one.
 */
export function usualShare(stored: AllTime | null, project: string | undefined): number | null {
  if (!stored) return null
  const own = project ? stored.byProject?.[project] : undefined
  return sharePercent(splitLoads(own && own.sessions >= OWN_USUAL_FROM ? own.loads : stored.loads))
}

const writingTurnCount = (m: Measures) => (m.writingTurns ? m.writingTurns.routed + m.writingTurns.late + m.writingTurns.none : 0)

/** One session's friction counts: its settled holds and writing turns, and its repeats only when the summary kept them. */
export function frictionOf(s: { nudges: Record<string, Counts<Outcome>> } & Measures): Friction {
  const turns = writingTurnCount(s)
  const settled = Object.values(s.nudges).reduce((n, c) => n + followCounts(c).settled, 0)
  return { settled, turns, ...(s.repeats !== undefined ? { repeats: s.repeats, repeatTurns: turns } : {}) }
}

/** Two friction counts added, either of which may be absent; repeats only from those that kept them. */
export function addFriction(into: Friction | undefined, from: Friction | undefined): Friction | undefined {
  if (!from) return into
  if (!into) return { ...from }
  const out: Friction = { settled: into.settled + from.settled, turns: into.turns + from.turns }
  if (into.repeats !== undefined || from.repeats !== undefined) {
    out.repeats = (into.repeats ?? 0) + (from.repeats ?? 0)
    out.repeatTurns = (into.repeatTurns ?? 0) + (from.repeatTurns ?? 0)
  }
  return out
}

/** Settled holds and repeats per writing turn: each null with no writing turn to divide by, and repeats with no count kept. */
export function perTurn(f: Friction | undefined): { holds: number | null; repeats: number | null } {
  if (!f) return { holds: null, repeats: null }
  return {
    holds: f.turns > 0 ? f.settled / f.turns : null,
    repeats: f.repeats !== undefined && (f.repeatTurns ?? 0) > 0 ? f.repeats / (f.repeatTurns ?? 1) : null,
  }
}

/** How many of the latest sessions the All time strip shows. */
export const RECENT_SESSIONS = 20

/** The latest `RECENT_SESSIONS` sessions of two lists, each as when it was stored and its split, oldest first. */
export function addRecent<R extends { t: number }>(into: readonly R[] | undefined, from: readonly R[] | undefined): R[] | undefined {
  if (!into && !from) return undefined
  return [...(into ?? []), ...(from ?? [])].sort((a, b) => a.t - b.t).slice(-RECENT_SESSIONS)
}
