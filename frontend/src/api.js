async function errorDetail(response, fallback) {
  try {
    const body = await response.json()
    return body.detail || fallback
  } catch {
    // Si el servidor no manda JSON, me quedo con el estado HTTP como mensaje.
    return fallback
  }
}

export async function fetchJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!response.ok) {
    throw new Error(await errorDetail(response, `Solicitud fallida (${response.status})`))
  }
  return response.json()
}

export async function sendMessage(message, model, assistant, conversationId) {
  return fetchJson('/api/chat', {
    method: 'POST',
    body: JSON.stringify({
      message,
      model,
      assistant,
      conversation_id: conversationId,
    }),
  })
}

export async function listConversations() {
  return fetchJson('/api/conversations')
}

export async function getConversation(conversationId) {
  return fetchJson(`/api/conversations/${encodeURIComponent(conversationId)}`)
}

export async function requestSpeechPlan(text, assistant, expressive) {
  return fetchJson('/api/speech/plan', {
    method: 'POST',
    body: JSON.stringify({ text, assistant, expressive }),
  })
}

export async function requestSpeech(text, voice, tone, assistant, signal) {
  const response = await fetch('/api/speech', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, voice, tone, assistant }),
    signal,
  })
  if (!response.ok) {
    throw new Error(await errorDetail(response, `No se pudo generar audio (${response.status})`))
  }
  return response
}
