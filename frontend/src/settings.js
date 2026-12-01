const THEME_KEY = 'asistente-upv-theme'
const MODEL_KEY = 'asistente-upv-model'
const AVATAR_KEY = 'asistente-upv-avatar'
const VOICE_KEY = 'asistente-upv-voices'
const EXPRESSIVE_KEY = 'asistente-upv-expressive'
const AUTOSPEAK_KEY = 'asistente-upv-autospeak'

// localStorage puede fallar (modo privado, permisos); en ese caso sigo sin guardar.
function read(key) {
  try { return localStorage.getItem(key) } catch { return null }
}

function write(key, value) {
  try { localStorage.setItem(key, value) } catch { /* sin almacenamiento: no pasa nada */ }
}

export function getSavedTheme() {
  return read(THEME_KEY) || 'dark'
}

export function setTheme(theme) {
  document.documentElement.dataset.theme = theme
  write(THEME_KEY, theme)
}

export function populateModels(selects, models, defaultModel) {
  const saved = read(MODEL_KEY)
  const selected = models.includes(saved) ? saved : models.includes(defaultModel) ? defaultModel : models[0]
  for (const select of selects) {
    select.replaceChildren()
    if (!models.length) {
      select.add(new Option('Sin modelos locales', ''))
      select.disabled = true
      continue
    }
    select.disabled = false
    for (const model of models) select.add(new Option(model, model))
    select.value = selected
  }
}

export function saveModel(model) {
  if (model) write(MODEL_KEY, model)
}

export function getSavedAvatar(avatars) {
  const saved = read(AVATAR_KEY)
  return avatars.find((avatar) => avatar.id === saved) || avatars[0]
}

export function saveAvatar(avatar) {
  write(AVATAR_KEY, avatar.id)
}

// Cada asistente puede tener una voz elegida por el usuario; si no, uso la de config.json.
export function getVoiceFor(avatar, voiceOptions) {
  try {
    const saved = JSON.parse(read(VOICE_KEY) || '{}')[avatar.id]
    if (voiceOptions.some((option) => option.id === saved)) return saved
  } catch { /* JSON dañado: vuelvo a la voz predeterminada */ }
  return avatar.voice
}

export function saveVoiceFor(avatar, voice) {
  let saved = {}
  try { saved = JSON.parse(read(VOICE_KEY) || '{}') } catch { saved = {} }
  saved[avatar.id] = voice
  write(VOICE_KEY, JSON.stringify(saved))
}

export function getFlag(name) {
  const key = name === 'expressive' ? EXPRESSIVE_KEY : AUTOSPEAK_KEY
  return read(key) !== 'false'
}

export function setFlag(name, value) {
  write(name === 'expressive' ? EXPRESSIVE_KEY : AUTOSPEAK_KEY, String(Boolean(value)))
}
