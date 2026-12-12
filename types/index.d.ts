export type PacoMood = 'idle' | 'typing' | 'angry' | 'smug' | 'sleeping'

declare module 'claude-code' {
  interface PluginState {
    'paco-dev': { mood: PacoMood; frame: number }
  }
}
