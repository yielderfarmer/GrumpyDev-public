import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register, Timer } from 'claude-code'

import type { PacoMood } from '../types'
import { BAND_FRAME_SECONDS, DEFAULT_MOOD, EARS, FRAMES } from './frames'

// 8 ticks a second moves Paco smoothly; his face still changes every
// BAND_FRAME_SECONDS. The terminal allows up to 30 band redraws a second.
const TICK_MS = 125
const FACE_MS = BAND_FRAME_SECONDS * 1000
const TICKS_PER_FACE = Math.round(FACE_MS / TICK_MS)
// Widest the lane Paco paces across while he works, in columns.
const MAX_LANE = 24
// How long smug or angry stays up after a tool result before Paco moves on.
const REACTION_MS = 4000
const SLEEP_AFTER_MS = 5 * 60 * 1000
// Windows sessions may run shell commands through PowerShell instead of Bash.
const SHELLS = new Set(['Bash', 'PowerShell'])

const mood = atom({ plugin: 'paco-dev', key: 'mood' } as const, DEFAULT_MOOD as PacoMood)
const frame = atom({ plugin: 'paco-dev', key: 'frame' } as const, 0)

function newSession() {
  return {
    isBusy: false,
    toolsRunning: 0,
    reaction: null as PacoMood | null,
    reactionUntil: 0,
    lastActivity: 0,
    mood: null as PacoMood | null,
    moodSince: 0,
    tick: 0,
    timer: null as Timer | null,
    pending: Promise.resolve(),
  }
}
type Session = ReturnType<typeof newSession>

function moodAt(s: Session, now: number): PacoMood {
  if (s.reaction && now < s.reactionUntil) return s.reaction
  if (s.toolsRunning > 0 || s.isBusy) return 'typing'
  if (now - s.lastActivity >= SLEEP_AFTER_MS) return 'sleeping'
  return 'idle'
}

// Columns of padding before Paco at tick n: he paces while typing and
// shakes while angry. Exported for the tests.
export function offsetAt(m: PacoMood, n: number, columns: number): number {
  const lane = Math.max(0, Math.min(MAX_LANE, columns - 30))
  if (m === 'typing' && lane > 0) {
    const p = n % (2 * lane)
    return p < lane ? p : 2 * lane - p
  }
  if (m === 'angry') return n % 2
  return 0
}

function faceAt(m: PacoMood, tick: number) {
  const frames = FRAMES[m] ?? FRAMES[DEFAULT_MOOD] ?? []
  return frames[Math.floor(tick / TICKS_PER_FACE) % frames.length] ?? ['', '']
}

export function animationTime(now: number, since: number) {
  const elapsed = Math.max(0, now - since)
  return { elapsed, tick: Math.floor(elapsed / TICK_MS) }
}

let session = newSession()

function refresh($: EngineInterface, s: Session) {
  // Tool hooks can finish out of order. Serialize state writes per session.
  const pending = s.pending.then(async () => {
    if (s !== session) return
    s.timer?.cancel()
    const now = await $.clock.now()
    if (s !== session) return
    const nextMood = moodAt(s, now)
    const changed = s.mood !== nextMood
    if (changed) {
      s.mood = nextMood
      s.moodSince = now
      await update($, mood, () => nextMood)
    }

    const { elapsed, tick } = animationTime(now, s.moodSince)
    const moving = nextMood === 'typing' || nextMood === 'angry'
    const oldFace = faceAt(nextMood, s.tick)
    const newFace = faceAt(nextMood, tick)
    if (s !== session) return
    if (changed || (moving && tick !== s.tick) ||
        oldFace[0] !== newFace[0] || oldFace[1] !== newFace[1]) {
      s.tick = tick
      await update($, frame, () => tick)
    }

    const interval = moving ? TICK_MS : FACE_MS
    let delay = interval - (elapsed % interval)
    if (s.reaction && now < s.reactionUntil) {
      delay = Math.min(delay, s.reactionUntil - now)
    } else if (nextMood === 'idle') {
      delay = Math.min(delay, s.lastActivity + SLEEP_AFTER_MS - now)
    }
    if (s === session) {
      s.timer = $.clock.after(delay, () => { void refresh($, s).catch(() => {}) })
    }
  })
  s.pending = pending.catch(() => {})
  return pending
}


export const register: Register = (on, options) => {
  const configuredName = typeof options?.petName === 'string' ? options.petName.trim() : ''
  const name = configuredName && !/[\p{C}\p{Zl}\p{Zp}]/u.test(configuredName)
    ? Array.from(configuredName).slice(0, 80).join('')
    : 'Paco'
  on('session.start', async ($, e, next) => {
    session.timer?.cancel()
    const s = session = newSession()
    s.lastActivity = await $.clock.now()
    await refresh($, s)
    return next(e)
  })

  on('prompt.submit', async ($, e, next) => {
    const s = session
    s.isBusy = true
    s.lastActivity = await $.clock.now()
    await refresh($, s)
    return next(e)
  })

  on('tool.call', async ($, e, next) => {
    const s = session
    s.toolsRunning += 1
    s.lastActivity = await $.clock.now()
    await refresh($, s)
    try {
      const ran = await next(e)
      if (ran.deny !== undefined || ran.isError === true) {
        s.reaction = 'angry'
        s.reactionUntil = (await $.clock.now()) + REACTION_MS
      } else if (SHELLS.has(String(e.tool))) {
        s.reaction = 'smug'
        s.reactionUntil = (await $.clock.now()) + REACTION_MS
      }
      return ran
    } catch (error) {
      s.reaction = 'angry'
      s.reactionUntil = (await $.clock.now()) + REACTION_MS
      throw error
    } finally {
      s.toolsRunning = Math.max(0, s.toolsRunning - 1)
      s.lastActivity = await $.clock.now()
      await refresh($, s)
    }
  })

  on('turn.complete', async ($, e, next) => {
    const s = session
    s.isBusy = false
    s.toolsRunning = 0
    s.lastActivity = await $.clock.now()
    await refresh($, s)
    return next(e)
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)

    const m = await read($, mood)
    const n = await read($, frame)
    const [face, caption] = faceAt(m, n)
    const pad = ' '.repeat(offsetAt(m, n, e.props.bodyColumns))
    const { Box, Text } = $.ui.resolve(e)

    return (
      <Box flexDirection="column">
        <Text mono wrap="truncate">{pad}{EARS}</Text>
        <Text mono wrap="truncate">
          {pad}{face} <Text dimColor>{name}: {caption}</Text>
        </Text>
      </Box>
    )
  })
}
