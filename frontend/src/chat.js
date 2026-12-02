import { sendMessage } from './api.js'
import { renderMarkdown, toPlainText } from './markdown.js'

const SUGGESTIONS = [
  ['Oferta educativa', '¿Qué carreras ofrece la UPV?', 'book'],
  ['Admisión 2026', '¿Cuánto cuesta el examen de admisión y cuándo es?', 'calendar'],
  ['Becas', '¿Qué becas institucionales hay y qué promedio piden?', 'award'],
  ['Transporte', '¿Cuánto cuesta el transporte escolar y qué rutas hay?', 'bus'],
]

// Íconos del sprite SVG de index.html (<symbol id="i-…">).
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  svg.setAttribute('class', 'icon')
  svg.setAttribute('aria-hidden', 'true')
  const use = document.createElementNS('http://www.w3.org/2000/svg', 'use')
  use.setAttribute('href', `#i-${name}`)
  svg.append(use)
  return svg
}

const timeFormat = new Intl.DateTimeFormat('es-MX', { hour: '2-digit', minute: '2-digit' })

export class ChatController {
  constructor({ form, input, messages, modelSelect, getAssistant, getVoiceOptions, avatarController, toast }) {
    this.form = form
    this.input = input
    this.messages = messages
    this.modelSelect = modelSelect
    this.getAssistant = getAssistant
    this.getVoiceOptions = getVoiceOptions
    this.avatarController = avatarController
    this.toast = toast
    this.busy = false
    this.form.addEventListener('submit', (event) => this.submit(event))
    this.input.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault()
        this.form.requestSubmit()
      }
    })
    // Delegación de eventos: las sugerencias funcionan aunque la bienvenida se vuelva a dibujar.
    this.messages.addEventListener('click', (event) => {
      const suggestion = event.target.closest('[data-prompt]')
      if (suggestion) this.ask(suggestion.dataset.prompt)
    })
  }

  ask(prompt) {
    this.input.value = prompt
    this.input.dispatchEvent(new Event('input'))
    this.form.requestSubmit()
  }

  renderWelcome() {
    const assistant = this.getAssistant()
    this.messages.replaceChildren()
    const card = document.createElement('div')
    card.className = 'welcome-card'
    const badge = document.createElement('span')
    badge.className = 'welcome-badge'
    badge.textContent = assistant?.name?.[0] ?? 'U'
    const title = document.createElement('h2')
    title.textContent = '¿En qué te ayudo hoy?'
    const text = document.createElement('p')
    text.textContent = assistant?.greeting ?? 'Estoy aquí para orientarte con información de la UPV.'
    const suggestions = document.createElement('div')
    suggestions.className = 'suggestions'
    for (const [label, prompt, iconName] of SUGGESTIONS) {
      const button = document.createElement('button')
      button.type = 'button'
      button.dataset.prompt = prompt
      const text = document.createElement('span')
      const strong = document.createElement('strong')
      strong.textContent = label
      const small = document.createElement('small')
      small.textContent = prompt
      text.append(strong, small)
      button.append(icon(iconName), text)
      suggestions.append(button)
    }
    card.append(badge, title, text, suggestions)
    this.messages.append(card)
  }

  // Si la conversación no ha empezado, la bienvenida cambia al cambiar de asistente.
  refreshWelcome() {
    if (this.messages.querySelector('.welcome-card')) this.renderWelcome()
  }

  addMessage(role, text, { sources = [], speechText = '', assistant = null, error = false } = {}) {
    this.messages.querySelector('.welcome-card')?.remove()
    const article = document.createElement('article')
    article.className = `message ${role}${error ? ' error' : ''}`

    const header = document.createElement('div')
    header.className = 'message-header'
    if (role === 'assistant') {
      const dot = document.createElement('span')
      dot.className = 'message-avatar'
      dot.textContent = assistant?.name?.[0] ?? 'U'
      header.append(dot)
      // La burbuja conserva el color de quien respondió aunque después se cambie de asistente.
      if (assistant?.accent) article.style.setProperty('--accent', assistant.accent)
    }
    const label = document.createElement('span')
    label.className = 'message-label'
    label.textContent = role === 'user' ? 'Tú' : assistant?.name ?? 'Asistente UPV'
    const time = document.createElement('time')
    time.textContent = timeFormat.format(new Date())
    header.append(label, time)

    const body = document.createElement('div')
    body.className = 'message-body'
    if (role === 'assistant') body.append(renderMarkdown(text))
    else body.textContent = text
    article.append(header, body)

    if (sources.length) {
      const sourceList = document.createElement('div')
      sourceList.className = 'source-list'
      const heading = document.createElement('span')
      heading.textContent = 'Fuentes consultadas'
      sourceList.append(heading)
      for (const source of sources) {
        const chip = document.createElement('span')
        chip.className = 'source-chip'
        chip.textContent = source.title
        chip.title = source.file
        sourceList.append(chip)
      }
      article.append(sourceList)
    }

    if (role === 'assistant' && !error) article.append(this.messageActions(text, speechText, assistant))
    this.messages.append(article)
    this.scrollToEnd()
    return article
  }

  messageActions(text, speechText, assistant) {
    const actions = document.createElement('div')
    actions.className = 'message-actions'
    const listen = document.createElement('button')
    listen.type = 'button'
    listen.append(icon('speaker'), 'Escuchar')
    listen.title = 'Volver a escuchar esta respuesta'
    listen.addEventListener('click', () => {
      this.avatarController.unlock()
      this.speak(speechText || toPlainText(text), assistant ?? this.getAssistant())
    })
    const copy = document.createElement('button')
    copy.type = 'button'
    const copyLabel = document.createElement('span')
    copyLabel.textContent = 'Copiar'
    copy.append(icon('copy'), copyLabel)
    copy.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(toPlainText(text))
        copyLabel.textContent = 'Copiado'
        setTimeout(() => { copyLabel.textContent = 'Copiar' }, 1600)
      } catch {
        this.toast('No se pudo copiar al portapapeles.')
      }
    })
    actions.append(listen, copy)
    return actions
  }

  addTyping(assistant) {
    this.messages.querySelector('.welcome-card')?.remove()
    const typing = document.createElement('div')
    typing.className = 'typing'
    typing.setAttribute('role', 'status')
    const dots = document.createElement('span')
    dots.className = 'typing-dots'
    dots.append(document.createElement('i'), document.createElement('i'), document.createElement('i'))
    const label = document.createElement('small')
    label.textContent = `${assistant?.name ?? 'La asistente'} está consultando la base de conocimiento…`
    typing.append(dots, label)
    this.messages.append(typing)
    this.scrollToEnd()
    return typing
  }

  scrollToEnd() {
    this.messages.scrollTo({ top: this.messages.scrollHeight, behavior: 'smooth' })
  }

  async speak(text, assistant) {
    const { voice, expressive } = this.getVoiceOptions(assistant)
    try {
      await this.avatarController.speak(text, assistant, { voice, expressive })
    } catch (error) {
      if (error.name !== 'AbortError') this.toast(`La respuesta está lista, pero no se pudo generar la voz: ${error.message}`)
    }
  }

  async submit(event) {
    event.preventDefault()
    if (this.busy) return
    const message = this.input.value.trim()
    if (!message) return
    if (!this.modelSelect.value) {
      this.toast('Instala o inicia Ollama y descarga un modelo local antes de enviar preguntas.')
      return
    }
    const assistant = this.getAssistant()
    this.avatarController.unlock()
    this.avatarController.stop()
    this.addMessage('user', message)
    this.input.value = ''
    this.input.dispatchEvent(new Event('input'))
    this.setBusy(true)
    const typing = this.addTyping(assistant)
    try {
      const result = await sendMessage(message, this.modelSelect.value, assistant?.id)
      typing.remove()
      this.addMessage('assistant', result.answer, {
        sources: result.sources,
        speechText: result.speech_text,
        assistant,
      })
      if (this.getVoiceOptions(assistant).autoSpeak) this.speak(result.speech_text || toPlainText(result.answer), assistant)
    } catch (error) {
      typing.remove()
      this.addMessage('assistant', `No pude completar la consulta. ${error.message}`, { assistant, error: true })
    } finally {
      this.setBusy(false)
      this.input.focus()
    }
  }

  setBusy(value) {
    this.busy = value
    const button = this.form.querySelector('#send-button')
    button.disabled = value
    button.classList.toggle('loading', value)
  }

  clear() {
    this.avatarController.stop()
    this.renderWelcome()
    this.input.focus()
  }
}
