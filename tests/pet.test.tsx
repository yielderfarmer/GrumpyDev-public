import { expect, mock, test } from 'claude-code/testing'

import { BAND_FRAME_SECONDS, FRAMES } from '../hooks/frames'
import { animationTime, register } from '../hooks/pet'

const BAND = {
  plugin: 'paco-dev',
  component: 'AbovePrompt',
  requestId: 'band',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: false,
    maxRows: 10,
    bodyColumns: 60,
    scroll: { offset: 0, bodyRows: 10 },
    view: {},
  },
} as const

const faces = (mood: string) => (FRAMES[mood] ?? []).map(([face]) => face)

async function shownFace($: any): Promise<string> {
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  const row = await ui.find({ type: 'Text', text: /Paco:/ })
  await ui.unmount()
  return String(row?.text ?? '').split(' Paco:')[0]!.trim()
}

for (const surface of ['terminal', 'desktop'] as const) {
  test(`draws the idle pet on ${surface}`, async ($, on) => {
    mock.clock(on)
    on('session.start', (_, e) => ({ cwd: e.cwd }))
    await $.session.start({ cwd: '/', surface, isInteractive: true })

    const ui = await $.ui.mount({ ...BAND, surface })
    const row = await ui.find({ type: 'Text', text: /Paco:/ })
    expect(faces('idle').some(f => row?.text?.startsWith(f))).toBe(true)
    await ui.unmount()
  })
}

test('smug after a Bash call that succeeds, then idle, then asleep', async ($, on) => {
  const clock = mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('tool.call', () => ({ result: {} }))
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

  await $.tool.call({ tool: 'Bash', command: 'true' })
  expect(faces('smug')).toContain(await shownFace($))

  await clock.advance(5000)
  expect(faces('idle')).toContain(await shownFace($))

  await clock.advance(5 * 60 * 1000)
  expect(faces('sleeping')).toContain(await shownFace($))
})

test('angry after a Bash call that fails', async ($, on) => {
  mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('tool.call', () => ({ result: {}, isError: true }))
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

  await $.tool.call({ tool: 'Bash', command: 'exit 1' })
  expect(faces('angry')).toContain(await shownFace($))
})

test('angry after a non-shell tool throws', async ($, on) => {
  mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('tool.call', () => { throw new Error('test tool error') })
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  try {
    await $.tool.call({ tool: 'Read', file_path: '/test' })
  } catch {
    // The test runner may expose the thrown error instead of a failed result.
  }
  expect(faces('angry')).toContain(await shownFace($))
})

test('the idle pet blinks as the frames advance', async ($, on) => {
  const clock = mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

  const seen = new Set<string>()
  for (let i = 0; i < faces('idle').length; i++) {
    seen.add(await shownFace($))
    await clock.advance(BAND_FRAME_SECONDS * 1000)
  }
  expect(seen.size).toBe(new Set(faces('idle')).size)
})

test('idle skips redraws between face changes', async ($, on) => {
  const clock = mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  let writes = 0
  on('state.set', (_, e, next) => {
    if (e.plugin === 'paco-dev' && e.key === 'frame') writes += 1
    return next(e)
  })
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  const initial = writes
  await clock.advance(125)
  expect(writes).toEqual(initial)
  await clock.advance(875)
  expect(writes).toBeGreaterThan(initial)
})

test('starting again clears a previous angry reaction', async ($, on) => {
  mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('tool.call', () => ({ result: {}, isError: true }))
  const start = { cwd: '/', surface: 'terminal', isInteractive: true } as const
  await $.session.start(start)
  await $.tool.call({ tool: 'Bash', command: 'exit 1' })
  expect(faces('angry')).toContain(await shownFace($))
  await $.session.start(start)
  expect(faces('idle')).toContain(await shownFace($))
})

test('the band registers without configured options', () => {
  const events: string[] = []
  const recordEvent = (event: string) => { events.push(event) }
  register(recordEvent as unknown as Parameters<typeof register>[0],
    undefined as unknown as Parameters<typeof register>[1])
  expect(events).toContain('ui.render')
})

test('a clock rollback keeps animation time and its frame index nonnegative', () => {
  expect(animationTime(1000, 2000)).toEqual({ elapsed: 0, tick: 0 })
  expect(animationTime(2250, 2000)).toEqual({ elapsed: 250, tick: 2 })
})

test('the band uses the configured pet name', { options: { petName: '  Gerald  ' } }, async ($, on) => {
  mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect(await ui.find({ type: 'Text', text: /Gerald:/ })).toBeTruthy()
  await ui.unmount()
})

test('smug after a PowerShell call too, as Windows sessions use it', async ($, on) => {
  mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('tool.call', () => ({ result: {} }))
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

  await $.tool.call({ tool: 'PowerShell', command: 'echo hi' } as any)
  expect(faces('smug')).toContain(await shownFace($))
})

async function shownPad($: any): Promise<number> {
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  const row = await ui.find({ type: 'Text', text: /Paco:/ })
  await ui.unmount()
  const text = String(row?.text ?? '')
  return text.length - text.trimStart().length
}

test('Paco paces across the band while a turn runs', async ($, on) => {
  const clock = mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('prompt.submit', (_, e) => e)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.prompt.submit({ text: 'work', wait: false, origin: { kind: 'composer' } })

  const pads = new Set<number>()
  for (let i = 0; i < 10; i++) {
    expect(faces('typing').map(f => f.trim())).toContain(await shownFace($))
    pads.add(await shownPad($))
    await clock.advance(125)
  }
  expect(pads.size).toBeGreaterThan(5)
})

test('Paco shakes when angry and sits still when idle', async ($, on) => {
  const clock = mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('tool.call', () => ({ result: {}, isError: true }))
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })

  await $.tool.call({ tool: 'Bash', command: 'exit 1' })
  const angry = new Set<number>()
  for (let i = 0; i < 4; i++) {
    angry.add(await shownPad($))
    await clock.advance(125)
  }
  expect([...angry].sort()).toEqual([0, 1])

  await clock.advance(5000)
  const idle = new Set<number>()
  for (let i = 0; i < 4; i++) {
    idle.add(await shownPad($))
    await clock.advance(125)
  }
  expect([...idle]).toEqual([0])
})
