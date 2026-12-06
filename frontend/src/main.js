import './styles.css'
import { fetchJson } from './api.js'
import { AvatarController } from './avatar.js'
import { ChatController } from './chat.js'
import { SpeechInput } from './speech-input.js'
import {
  getFlag,
  getSavedAvatar,
  getSavedTheme,
  getVoiceFor,
  populateModels,
  saveAvatar,
  saveModel,
  saveVoiceFor,
  setFlag,
  setTheme,
} from './settings.js'

const byId = (id) => document.getElementById(id)
const toast = (message) => {
  const element = byId('toast')
  element.textContent = message
  element.classList.add('visible')
  clearTimeout(toast.timer)
  toast.timer = setTimeout(() => element.classList.remove('visible'), 5000)
}

const modelSelect = byId('model-select')
const settingsModelSelect = byId('settings-model-select')
const settingsAvatarSelect = byId('settings-avatar-select')
const voiceSelect = byId('voice-select')

let avatars = []
let voiceOptions = []
let selectedAvatar

const voiceLabel = (voiceId) => voiceOptions.find((option) => option.id === voiceId)?.label ?? voiceId

const avatarController = new AvatarController({
  canvas: byId('avatar-canvas'),
  indicator: byId('speaking-indicator'),
  placeholder: byId('avatar-placeholder'),
  onSpeakingChange: (speaking) => {
    document.body.classList.toggle('is-speaking', speaking)
    byId('avatar-role').textContent = speaking
      ? `${selectedAvatar?.name ?? 'La asistente'} está hablando…`
      : selectedAvatar?.tagline ?? 'Lista para orientarte'
  },
})

const chat = new ChatController({
  form: byId('chat-form'),
  input: byId('message-input'),
  messages: byId('messages'),
  modelSelect,
  getAssistant: () => selectedAvatar,
  getVoiceOptions: (assistant) => ({
    voice: getVoiceFor(assistant, voiceOptions),
    expressive: getFlag('expressive'),
    autoSpeak: getFlag('autospeak'),
  }),
  avatarController,
  toast,
  clearButton: byId('clear-chat'),
  historyButton: byId('show-history'),
  historyDialog: byId('history-dialog'),
  historyList: byId('conversation-list'),
  historyStatus: byId('history-status'),
  getAvatarById: (avatarId) => avatars.find((avatar) => avatar.id === avatarId),
  onAssistantRestore: (avatar) => selectAvatar(avatar),
})

const speechInput = new SpeechInput({
  input: byId('message-input'),
  button: byId('mic-button'),
  status: byId('input-status'),
  onTranscript: () => {},
  onStart: () => avatarController.stop(),
})

function setInputMode(mode) {
  const voiceMode = mode === 'voice'
  byId('voice-mode').classList.toggle('active', voiceMode)
  byId('text-mode').classList.toggle('active', !voiceMode)
  byId('voice-mode').setAttribute('aria-pressed', String(voiceMode))
  byId('text-mode').setAttribute('aria-pressed', String(!voiceMode))
  byId('mic-button').hidden = !voiceMode
  byId('message-input').placeholder = voiceMode
    ? 'Dicta o escribe tu pregunta; puedes corregirla antes de enviarla…'
    : 'Escribe tu pregunta…'
  if (!voiceMode) speechInput.stop()
}

// Cada asistente tiene su color: lo uso como acento de toda la interfaz.
function applyAccent(avatar) {
  if (avatar.accent) document.documentElement.style.setProperty('--accent', avatar.accent)
}

function renderAssistantSwitch() {
  const container = byId('assistant-switch')
  container.replaceChildren()
  for (const avatar of avatars) {
    const button = document.createElement('button')
    button.type = 'button'
    button.className = 'assistant-option'
    button.dataset.id = avatar.id
    button.setAttribute('role', 'radio')
    button.style.setProperty('--option-accent', avatar.accent ?? 'var(--accent)')
    const initial = document.createElement('span')
    initial.className = 'assistant-initial'
    initial.textContent = avatar.name[0]
    const text = document.createElement('span')
    const name = document.createElement('strong')
    name.textContent = avatar.name
    const role = document.createElement('small')
    role.textContent = avatar.role
    text.append(name, role)
    button.append(initial, text)
    button.addEventListener('click', () => {
      if (avatar.id !== selectedAvatar?.id) selectAvatar(avatar, { greet: true })
    })
    container.append(button)
  }
}

function refreshVoiceSelect() {
  voiceSelect.replaceChildren()
  for (const option of voiceOptions) voiceSelect.add(new Option(option.label, option.id))
  voiceSelect.value = getVoiceFor(selectedAvatar, voiceOptions)
  byId('voice-help').textContent = `Voz de ${selectedAvatar.name}. Predeterminada: ${voiceLabel(selectedAvatar.voice)}.`
}

function selectAvatar(avatar, { greet = false } = {}) {
  selectedAvatar = avatar
  saveAvatar(avatar)
  applyAccent(avatar)
  for (const button of byId('assistant-switch').children) {
    const active = button.dataset.id === avatar.id
    button.classList.toggle('active', active)
    button.setAttribute('aria-checked', String(active))
  }
  settingsAvatarSelect.value = avatar.id
  byId('avatar-name').textContent = avatar.name
  byId('avatar-role').textContent = avatar.tagline
  byId('voice-label').textContent = `Voz: ${voiceLabel(getVoiceFor(avatar, voiceOptions))}`
  byId('speaking-label').textContent = `${avatar.name} está hablando`
  byId('chat-title').textContent = `Conversación con ${avatar.name}`
  byId('assistant-indicator').textContent = `Asistente: ${avatar.name}`
  document.title = `${avatar.name} · Asistente UPV`
  refreshVoiceSelect()
  chat.refreshWelcome()
  avatarController.load(avatar)
    .then(() => {
      if (greet && !chat.conversationStarted && selectedAvatar?.id === avatar.id) {
        chat.sayGreeting(avatar)
      }
    })
    .catch((error) => {
      byId('avatar-placeholder').querySelector('p').textContent = `No se pudo cargar a ${avatar.name}: ${error.message}`
      toast(`Error al cargar el avatar: ${error.message}`)
    })
}

function updateConnection(connected, message) {
  byId('connection-dot').classList.toggle('connected', connected)
  byId('connection-label').textContent = message
}

function applyTheme(theme) {
  setTheme(theme)
  byId('theme-select').value = theme
  const toggle = byId('theme-toggle')
  toggle.setAttribute('aria-label', theme === 'dark' ? 'Cambiar a tema claro' : 'Cambiar a tema oscuro')
}

async function initialize() {
  applyTheme(getSavedTheme())
  byId('expressive-toggle').checked = getFlag('expressive')
  byId('autospeak-toggle').checked = getFlag('autospeak')
  try {
    const config = await fetchJson('/api/settings')
    avatars = config.avatars
    voiceOptions = config.voice_options ?? []
    // Si una voz de config.json no está en la lista de opciones, la agrego para poder elegirla.
    for (const avatar of avatars) {
      if (!voiceOptions.some((option) => option.id === avatar.voice)) {
        voiceOptions.push({ id: avatar.voice, label: avatar.voice_label ?? avatar.voice })
      }
    }
    for (const avatar of avatars) settingsAvatarSelect.add(new Option(`${avatar.name} · ${avatar.role}`, avatar.id))
    renderAssistantSwitch()
    selectAvatar(getSavedAvatar(avatars), { greet: true })
    try {
      const result = await fetchJson('/api/models')
      populateModels([modelSelect, settingsModelSelect], result.models, config.default_model)
      updateConnection(true, `${result.models.length} modelo(s) local(es) disponible(s)`)
    } catch (error) {
      populateModels([modelSelect, settingsModelSelect], [], config.default_model)
      updateConnection(false, 'Ollama no está disponible')
      toast(error.message)
    }
  } catch (error) {
    updateConnection(false, 'No se pudo conectar con el servidor')
    byId('avatar-placeholder').querySelector('p').textContent = error.message
    chat.renderWelcome()
    toast(error.message)
  }
}

byId('voice-mode').addEventListener('click', () => setInputMode('voice'))
byId('text-mode').addEventListener('click', () => setInputMode('text'))
byId('clear-chat').addEventListener('click', () => chat.clear())
byId('stop-speech').addEventListener('click', () => avatarController.stop())
byId('theme-toggle').addEventListener('click', () => {
  applyTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark')
})
byId('theme-select').addEventListener('change', (event) => applyTheme(event.target.value))
byId('settings-toggle').addEventListener('click', () => byId('settings-dialog').showModal())
settingsAvatarSelect.addEventListener('change', () => {
  const avatar = avatars.find((item) => item.id === settingsAvatarSelect.value)
  if (avatar) selectAvatar(avatar, { greet: true })
})
voiceSelect.addEventListener('change', () => {
  saveVoiceFor(selectedAvatar, voiceSelect.value)
  byId('voice-label').textContent = `Voz: ${voiceLabel(voiceSelect.value)}`
})
byId('expressive-toggle').addEventListener('change', (event) => setFlag('expressive', event.target.checked))
byId('autospeak-toggle').addEventListener('change', (event) => {
  setFlag('autospeak', event.target.checked)
  if (!event.target.checked) avatarController.stop()
})
byId('test-voice').addEventListener('click', () => {
  avatarController.unlock()
  chat.speak(selectedAvatar.greeting, selectedAvatar)
})
for (const select of [modelSelect, settingsModelSelect]) {
  select.addEventListener('change', () => {
    modelSelect.value = select.value
    settingsModelSelect.value = select.value
    saveModel(select.value)
  })
}
byId('message-input').addEventListener('input', (event) => {
  event.target.style.height = 'auto'
  event.target.style.height = `${Math.min(event.target.scrollHeight, 160)}px`
})
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && avatarController.speaking) avatarController.stop()
})
window.addEventListener('beforeunload', () => avatarController.dispose())

setInputMode('voice')
initialize()
