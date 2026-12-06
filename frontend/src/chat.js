import { getConversation, listConversations, sendMessage } from './api.js'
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
  constructor({
    form,
    input,
    messages,
    modelSelect,
    getAssistant,
    getVoiceOptions,
    avatarController,
    toast,
    clearButton,
    historyButton,
    historyDialog,
    historyList,
    historyStatus,
    getAvatarById,
    onAssistantRestore,
  }) {
    this.form = form
    this.input = input
    this.messages = messages
    this.modelSelect = modelSelect
    this.getAssistant = getAssistant
    this.getVoiceOptions = getVoiceOptions
    this.avatarController = avatarController
    this.toast = toast
    this.clearButton = clearButton
    this.historyButton = historyButton
    this.historyDialog = historyDialog
    this.historyList = historyList
    this.historyStatus = historyStatus
    this.getAvatarById = getAvatarById
    this.onAssistantRestore = onAssistantRestore
    this.busy = false
    this.conversationId = null
    this.conversationStarted = false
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
    this.historyButton.addEventListener('click', () => this.openHistory())
    this.historyDialog.querySelector('#close-history').addEventListener('click', () => {
      this.historyDialog.close()
    })
    this.historyList.addEventListener('click', (event) => {
      const item = event.target.closest('[data-conversation-id]')
      if (item) this.loadConversation(item.dataset.conversationId)
    })
  }

  ask(prompt) {
    this.input.value = prompt
    this.input.dispatchEvent(new Event('input'))
    this.form.requestSubmit()
  }

  renderWelcome({ hasGreeting = false } = {}) {
    const assistant = this.getAssistant()
    this.messages.replaceChildren()
    const card = document.createElement('div')
    card.className = 'welcome-card'
    if (hasGreeting) card.classList.add('has-greeting')
    const badge = document.createElement('span')
    badge.className = 'welcome-badge'
    badge.textContent = assistant?.name?.[0] ?? 'U'
    const title = document.createElement('h2')
    title.textContent = '¿En qué te ayudo hoy?'
    const text = document.createElement('p')
    text.textContent = 'Elige una sugerencia o escribe tu pregunta sobre la UPV.'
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
    if (this.conversationStarted) {
      if (this.messages.querySelector('.welcome-card')) this.renderWelcome()
      return
    }
    this.showNewConversation()
  }

  showNewConversation({ speak = false } = {}) {
    const assistant = this.getAssistant()
    this.conversationId = null
    this.conversationStarted = false
    this.renderWelcome({ hasGreeting: Boolean(assistant?.greeting) })
    if (assistant?.greeting) {
      const greeting = this.addMessage('assistant', assistant.greeting, {
        assistant,
        keepWelcome: true,
      })
      const welcome = this.messages.querySelector('.welcome-card')
      if (welcome) this.messages.insertBefore(greeting, welcome)
      if (speak) this.sayGreeting(assistant)
    }
  }

  sayGreeting(assistant) {
    this.avatarController.unlock()
    this.avatarController.greet()
    this.speak(assistant.greeting, assistant)
  }

  addMessage(
    role,
    text,
    { sources = [], speechText = '', assistant = null, error = false, keepWelcome = false } = {},
  ) {
    if (!keepWelcome) this.messages.querySelector('.welcome-card')?.remove()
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
      const hasLocalSources = sources.some((source) => source.type === 'rag')
      const webSources = sources.filter((source) => source.type === 'web')
      heading.textContent = hasLocalSources
        ? webSources.length
          ? 'Documentación local y oficial de la UPV, complementada con búsqueda web'
          : 'Documentación local y oficial de la UPV'
        : 'Fuentes consultadas en la web'
      sourceList.append(heading)
      for (const source of webSources) {
        const chip = document.createElement('a')
        chip.className = 'source-chip'
        chip.textContent = `Web · ${source.title}`
        chip.title = source.url
        chip.href = source.url
        chip.target = '_blank'
        chip.rel = 'noopener noreferrer'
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
    label.textContent = `${assistant?.name ?? 'La asistente'} está consultando la base de conocimiento y, si hace falta, la web…`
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

  async openHistory() {
    if (!this.historyDialog.open) this.historyDialog.showModal()
    this.historyList.replaceChildren()
    this.historyStatus.textContent = 'Cargando conversaciones…'
    try {
      const { conversations } = await listConversations()
      if (!conversations.length) {
        this.historyStatus.textContent = 'Todavía no hay conversaciones guardadas.'
        return
      }
      this.historyStatus.textContent = `${conversations.length} conversación(es) disponibles.`
      for (const conversation of conversations) {
        const assistant = this.getAvatarById(conversation.assistant_id)
        const button = document.createElement('button')
        button.type = 'button'
        button.className = 'conversation-history-item'
        button.dataset.conversationId = conversation.conversation_id
        button.style.setProperty('--history-accent', assistant?.accent ?? 'var(--accent)')
        const title = document.createElement('strong')
        title.textContent = conversation.title
        const preview = document.createElement('small')
        preview.textContent = conversation.preview
        const assistantLabel = document.createElement('span')
        assistantLabel.className = 'conversation-assistant-label'
        assistantLabel.textContent = `Asistente: ${assistant?.name ?? 'No identificada'}`
        button.append(assistantLabel, title, preview)
        this.historyList.append(button)
      }
    } catch (error) {
      this.historyStatus.textContent = 'No se pudo cargar el historial.'
      this.toast(`No se pudieron cargar las conversaciones: ${error.message}`)
    }
  }

  async loadConversation(conversationId) {
    const items = [...this.historyList.querySelectorAll('[data-conversation-id]')]
    items.forEach((item) => { item.disabled = true })
    try {
      const conversation = await getConversation(conversationId)
      this.conversationStarted = true
      const assistant = this.getAvatarById(conversation.assistant_id)
      if (assistant) this.onAssistantRestore(assistant)
      this.conversationId = conversation.conversation_id
      this.messages.replaceChildren()
      for (const message of conversation.messages) {
        if (message.role === 'user' || message.role === 'assistant') {
          this.addMessage(message.role, message.content, {
            assistant: message.assistant_id
              ? this.getAvatarById(message.assistant_id)
              : assistant,
          })
        }
      }
      this.historyDialog.close()
      this.input.focus()
    } catch (error) {
      this.toast(`No se pudo abrir la conversación: ${error.message}`)
      await this.openHistory()
    } finally {
      items.forEach((item) => { item.disabled = false })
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
    this.conversationStarted = true
    this.avatarController.unlock()
    this.avatarController.stop()
    this.addMessage('user', message)
    this.input.value = ''
    this.input.dispatchEvent(new Event('input'))
    this.setBusy(true)
    const typing = this.addTyping(assistant)
    try {
      const result = await sendMessage(
        message,
        this.modelSelect.value,
        assistant?.id,
        this.conversationId,
      )
      this.conversationId = result.conversation_id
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
    this.clearButton.disabled = value
    this.historyButton.disabled = value
    const button = this.form.querySelector('#send-button')
    button.disabled = value
    button.classList.toggle('loading', value)
  }

  clear() {
    this.avatarController.stop()
    this.showNewConversation({ speak: true })
    this.input.focus()
  }
}
