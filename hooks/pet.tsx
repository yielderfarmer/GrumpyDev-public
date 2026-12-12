import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { PacoMood } from '../types'
import { BAND_FRAME_SECONDS, DEFAULT_MOOD, EARS, FRAMES } from './frames'

// 8 ticks a second moves Paco smoothly; his face still changes every
// BAND_FRAME_SECONDS. The terminal allows up to 30 band redraws a second.
const TICK_MS = 125
const TICKS_PER_FACE = Math.max(1, Math.round((BAND_FRAME_SECONDS * 1000) / TICK_MS))
// Widest the lane Paco paces across while he works, in columns.
const MAX_LANE = 24
// How long smug or angry stays up after a tool result before Paco moves on.
const REACTION_MS = 4000
const SLEEP_AFTER_MS = 5 * 60 * 1000
// Windows sessions may run shell commands through PowerShell instead of Bash.
const SHELLS = new Set(['Bash', 'PowerShell'])

const mood = atom({ plugin: 'paco-dev', key: 'mood' } as const, DEFAULT_MOOD as PacoMood)
const frame = atom({ plugin: 'paco-dev', key: 'frame' } as const, 0)

// Module variables reset on a reload; the drawn mood and frame live in $.state.
let isBusy = false
let toolsRunning = 0
let reaction: PacoMood | null = null
let reactionUntil = 0
let lastActivity = 0

function moodAt(now: number): PacoMood {
  if (reaction && now < reactionUntil) return reaction
  if (toolsRunning > 0 || isBusy) return 'typing'
  if (now - lastActivity >= SLEEP_AFTER_MS) return 'sleeping'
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

async function refresh($: EngineInterface) {
  const now = await $.clock.now()
  const next = moodAt(now)
  // Writing an unchanged value still redraws the band, so skip it.
  if ((await read($, mood)) !== next) await update($, mood, () => next)
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    lastActivity = await $.clock.now()
    $.clock.every(TICK_MS, async () => {
      await update($, frame, n => ((n ?? 0) + 1) % 1_000_000)
      await refresh($)
    })
    await refresh($)
    return next(e)
  })

  on('prompt.submit', async ($, e, next) => {
    isBusy = true
    lastActivity = await $.clock.now()
    await refresh($)
    return next(e)
  })

  on('tool.call', async ($, e, next) => {
    toolsRunning += 1
    lastActivity = await $.clock.now()
    await refresh($)
    try {
      const ran = await next(e)
      const hasFailed = ran.deny !== undefined || ran.isError === true
      if (hasFailed) {
        reaction = 'angry'
      } else if (SHELLS.has(String(e.tool))) {
        reaction = 'smug'
      }
      if (hasFailed || SHELLS.has(String(e.tool))) {
        reactionUntil = (await $.clock.now()) + REACTION_MS
      }
      return ran
    } finally {
      toolsRunning = Math.max(0, toolsRunning - 1)
      lastActivity = await $.clock.now()
      await refresh($)
    }
  })

  on('turn.complete', async ($, e, next) => {
    isBusy = false
    toolsRunning = 0
    lastActivity = await $.clock.now()
    await refresh($)
    return next(e)
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)

    const m = await read($, mood)
    const n = await read($, frame)
    const frames = FRAMES[m] ?? FRAMES[DEFAULT_MOOD] ?? []
    const i = Math.floor(n / TICKS_PER_FACE) % Math.max(frames.length, 1)
    const [face, caption] = frames[i] ?? ['', '']
    const pad = ' '.repeat(offsetAt(m, n, e.props.bodyColumns))
    const { Box, Text } = $.ui.resolve(e)

    return (
      <Box flexDirection="column">
        <Text mono wrap="truncate">{pad}{EARS}</Text>
        <Text mono wrap="truncate">
          {pad}{face} <Text dimColor>Paco: {caption}</Text>
        </Text>
      </Box>
    )
  })
}
