// Dibujo el Markdown pequeño que normaliza el backend (párrafos, viñetas, listas
// numeradas, **negritas**, enlaces y tablas simples). Antes la respuesta se ponía
// con textContent y por eso se veían los asteriscos tal cual.
// Construyo todo con nodos del DOM y nunca con innerHTML, para que el texto del
// modelo no pueda inyectar HTML.

const TABLE_SEPARATOR = /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/
const INLINE = /\*\*(.+?)\*\*|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)|`([^`]+)`|(https?:\/\/[^\s)]+|www\.[^\s)]+)/g

function appendInline(parent, text) {
  let last = 0
  for (const match of text.matchAll(INLINE)) {
    if (match.index > last) parent.append(text.slice(last, match.index))
    const [whole, bold, linkText, linkUrl, code, bareUrl] = match
    if (bold !== undefined) {
      const strong = document.createElement('strong')
      appendInline(strong, bold)
      parent.append(strong)
    } else if (linkText !== undefined) {
      parent.append(makeLink(linkText, linkUrl))
    } else if (code !== undefined) {
      const element = document.createElement('code')
      element.textContent = code
      parent.append(element)
    } else if (bareUrl !== undefined) {
      // Si la URL termina en punto o coma, ese signo es de la oración y no del enlace.
      const trailing = bareUrl.match(/[.,;:]+$/)?.[0] ?? ''
      const url = bareUrl.slice(0, bareUrl.length - trailing.length)
      parent.append(makeLink(url, url.startsWith('http') ? url : `https://${url}`))
      if (trailing) parent.append(trailing)
    } else {
      parent.append(whole)
    }
    last = match.index + whole.length
  }
  if (last < text.length) parent.append(text.slice(last))
  // Un asterisco que se haya escapado de la limpieza del backend no se muestra.
  for (const node of parent.childNodes) {
    if (node.nodeType === Node.TEXT_NODE) node.textContent = node.textContent.replaceAll('*', '')
  }
}

function makeLink(text, href) {
  const link = document.createElement('a')
  link.href = href
  link.target = '_blank'
  link.rel = 'noopener noreferrer'
  link.textContent = text
  return link
}

function splitRow(line) {
  return line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((cell) => cell.trim())
}

function buildTable(rows) {
  const table = document.createElement('table')
  let bodyRows = rows
  if (rows.length > 1 && TABLE_SEPARATOR.test(rows[1])) {
    const head = table.createTHead().insertRow()
    for (const cell of splitRow(rows[0])) {
      const th = document.createElement('th')
      appendInline(th, cell)
      head.append(th)
    }
    bodyRows = rows.slice(2)
  }
  const body = table.createTBody()
  for (const row of bodyRows) {
    if (TABLE_SEPARATOR.test(row)) continue
    const tr = body.insertRow()
    for (const cell of splitRow(row)) appendInline(tr.insertCell(), cell)
  }
  const wrapper = document.createElement('div')
  wrapper.className = 'table-wrap'
  wrapper.append(table)
  return wrapper
}

export function renderMarkdown(text) {
  const fragment = document.createDocumentFragment()
  const lines = text.replace(/\r\n?/g, '\n').split('\n')
  let paragraph = null
  let list = null
  let tableRows = []

  const closeParagraph = () => { paragraph = null }
  const closeList = () => { list = null }
  const flushTable = () => {
    if (tableRows.length) fragment.append(buildTable(tableRows))
    tableRows = []
  }

  for (const raw of lines) {
    const line = raw.trimEnd()
    const trimmed = line.trim()

    if (trimmed.startsWith('|') && trimmed.endsWith('|')) {
      closeParagraph(); closeList()
      tableRows.push(trimmed)
      continue
    }
    flushTable()

    if (!trimmed) { closeParagraph(); closeList(); continue }

    const bullet = trimmed.match(/^[-*•]\s+(.*)$/)
    const numbered = trimmed.match(/^(\d{1,2})[.)]\s+(.*)$/)
    if (bullet || numbered) {
      closeParagraph()
      const tag = bullet ? 'UL' : 'OL'
      if (!list || list.tagName !== tag) {
        list = document.createElement(tag)
        if (numbered && numbered[1] !== '1') list.start = Number(numbered[1])
        fragment.append(list)
      }
      const item = document.createElement('li')
      appendInline(item, bullet ? bullet[1] : numbered[2])
      list.append(item)
      continue
    }

    closeList()
    if (!paragraph) {
      paragraph = document.createElement('p')
      fragment.append(paragraph)
    } else {
      paragraph.append(document.createElement('br'))
    }
    appendInline(paragraph, trimmed)
  }
  flushTable()
  return fragment
}

// Texto plano (sin Markdown) para copiar al portapapeles.
export function toPlainText(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, '$1')
    .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '$1 ($2)')
    .replace(/`([^`]+)`/g, '$1')
    .replaceAll('*', '')
}
