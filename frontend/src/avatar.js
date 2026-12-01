import { Player } from '@livliv-dev/player'
import { createSpeech } from '@livliv-dev/player/voice'
import { requestSpeech, requestSpeechPlan } from './api.js'

// Controla el personaje LivLiv y su voz.
// La respuesta se divide en fragmentos con tono propio (pregunta, entusiasmo, énfasis...).
// Pido el audio de todos los fragmentos en paralelo, pero los encolo en orden; al empezar
// cada uno, la asistente hace el gesto que le toca (inclinar la cabeza, asentir, sonreír).
export class AvatarController {
  constructor({ canvas, indicator, placeholder, onSpeakingChange }) {
    this.canvas = canvas
    this.indicator = indicator
    this.placeholder = placeholder
    this.onSpeakingChange = onSpeakingChange || (() => {})
    this.player = new Player(canvas, { lang: 'es', followPointer: 'canvas' })
    this.speech = createSpeech(this.player)
    this.speech.onIdle = () => { if (this.pending === 0) this.setSpeaking(false) }
    this.pending = 0
    this.turn = 0
    this.abort = null
  }

  async load(avatar) {
    this.stop()
    this.placeholder.hidden = false
    this.placeholder.querySelector('p').textContent = `Cargando a ${avatar.name}…`
    await this.player.load(`/models/${encodeURIComponent(avatar.file)}`, { continueMotion: false })
    this.placeholder.hidden = true
    this.player.setExpression('smile', 0.5)
  }

  unlock() {
    this.speech.unlock()
  }

  greet() {
    this.player.act('hop', 0.6)
    this.player.setExpression('smile', 1)
  }

  async speak(text, avatar, { voice, expressive }) {
    this.stop()
    const turn = ++this.turn
    this.abort = new AbortController()
    const { signal } = this.abort

    const { segments } = await requestSpeechPlan(text, avatar.id, expressive)
    if (turn !== this.turn || !segments.length) return

    // Todas las solicitudes salen a la vez; así el primer fragmento suena pronto y los demás
    // ya están listos cuando les toca.
    const clips = segments.map((segment) =>
      requestSpeech(segment.text, voice, segment.tone, avatar.id, signal).then((response) => response.blob()),
    )
    this.pending = segments.length
    let failures = 0

    for (const [index, segment] of segments.entries()) {
      let blob
      try {
        blob = await clips[index]
      } catch (error) {
        if (turn !== this.turn) return
        failures += 1
        this.pending -= 1
        if (failures === segments.length) throw error
        continue
      }
      if (turn !== this.turn) return
      this.speech.say(blob, {
        onStart: () => {
          this.setSpeaking(true)
          this.gesture(segment)
        },
        onEnd: () => this.finishClip(turn),
        onFail: () => this.finishClip(turn),
      })
    }
  }

  finishClip(turn) {
    if (turn !== this.turn) return
    this.pending = Math.max(0, this.pending - 1)
    if (this.pending === 0) this.setSpeaking(false)
  }

  gesture(segment) {
    this.player.setExpression('smile', segment.smile ?? 0.5)
    if (segment.gesture) this.player.act(segment.gesture, segment.tone === 'entusiasmo' ? 0.7 : 0.9)
  }

  stop() {
    this.turn += 1
    this.abort?.abort()
    this.abort = null
    this.pending = 0
    this.speech.stop()
    this.setSpeaking(false)
  }

  get speaking() {
    return !this.indicator.hidden
  }

  setSpeaking(isSpeaking) {
    if (this.indicator.hidden === !isSpeaking) return
    this.indicator.hidden = !isSpeaking
    if (!isSpeaking) this.player.setExpression('smile', 0.5)
    this.onSpeakingChange(isSpeaking)
  }

  dispose() {
    this.stop()
    this.player.dispose()
  }
}
