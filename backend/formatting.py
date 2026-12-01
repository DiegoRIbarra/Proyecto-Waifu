"""Limpieza del formato de las respuestas del modelo.

El modelo local suele responder con Markdown "a medias": viñetas con `*`,
negritas con `**`, asteriscos sueltos o encabezados con `#`. Antes de esta
corrección el navegador mostraba esos símbolos tal cual y la voz los leía.

Aquí resolvemos dos cosas por separado:

* `normalize_answer()` deja un Markdown pequeño y predecible (párrafos,
  viñetas con "- ", listas numeradas, **negritas**, enlaces y tablas simples)
  que el frontend sabe dibujar sin mostrar asteriscos.
* `to_speech_text()` convierte ese texto en prosa plana para la voz: sin
  símbolos, con pausas donde había viñetas y sin leer direcciones web
  letra por letra.
"""

import re
import unicodedata


_BULLET = re.compile(r"^(\s*)(?:[*+•·▪●◦‣–—]|-(?!-))\s+(.*)$")
_NUMBERED = re.compile(r"^(\s*)(\d{1,2})[.)]\s+(.*)$")
_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
_HORIZONTAL_RULE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
_TABLE_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)*\|?\s*$")
_BOLD = re.compile(r"(\*\*|__)(?=\S)(.+?)(?<=\S)\1")
_ITALIC_STAR = re.compile(r"(?<![\w*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w*])")
_ITALIC_UNDERSCORE = re.compile(r"(?<![\w_])_(?=\S)([^_\n]+?)(?<=\S)_(?![\w_])")
_LINK = re.compile(r"\[([^\]\n]+)\]\((https?://[^)\s]+)\)")
_INLINE_CODE = re.compile(r"`([^`\n]+)`")
_CODE_FENCE = re.compile(r"^\s*```")
# El último segmento debe ser alfabético para no confundir cantidades como 750.00 con dominios.
_URL = re.compile(
    r"\b(?:https?://)?(?:www\.)?((?:[a-z0-9-]+\.)+[a-z]{2,})\b(/[^\s)]*)?",
    re.IGNORECASE,
)
_EMAIL = re.compile(r"\b([\w.+-]+)@([\w-]+(?:\.[\w-]+)+)\b")
_BOLD_PLACEHOLDER = "\u0000B\u0000"
_MONEY = re.compile(r"\$\s?(\d[\d,]*)(\.\d{2})?(?:\s*(?:MXN|M\.N\.|pesos))?", re.IGNORECASE)


def _speak_money(match: re.Match) -> str:
    # "$2,600.00 MXN" se lee "2600 pesos"; los centavos solo se dicen si no son cero.
    amount = match.group(1).replace(",", "")
    cents = match.group(2)
    if cents and cents != ".00":
        return f"{amount} pesos con {cents[1:]} centavos"
    return f"{amount} pesos"


def _clean_inline(text: str) -> str:
    """Deja solo **negritas** bien cerradas y quita cualquier asterisco suelto."""
    # Las negritas válidas se protegen para no borrarlas junto con los asteriscos sueltos.
    protected: list[str] = []

    def keep_bold(match: re.Match) -> str:
        protected.append(match.group(2).strip())
        return f"{_BOLD_PLACEHOLDER}{len(protected) - 1}{_BOLD_PLACEHOLDER}"

    text = _BOLD.sub(keep_bold, text)
    # La cursiva no aporta en un chat de trámites; se conserva solo el texto.
    text = _ITALIC_STAR.sub(r"\1", text)
    text = _ITALIC_UNDERSCORE.sub(r"\1", text)
    # Lo que quede con asteriscos es basura de formato (p. ej. "**Costo:" sin cerrar).
    text = text.replace("*", "")
    for index, value in enumerate(protected):
        text = text.replace(f"{_BOLD_PLACEHOLDER}{index}{_BOLD_PLACEHOLDER}", f"**{value}**")
    return re.sub(r"[ \t]{2,}", " ", text).strip()


def normalize_answer(text: str) -> str:
    """Normaliza el Markdown del modelo a un subconjunto que el chat sabe mostrar."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    output: list[str] = []
    for raw_line in lines:
        if _CODE_FENCE.match(raw_line) or _HORIZONTAL_RULE.match(raw_line):
            continue
        heading = _HEADING.match(raw_line)
        if heading:
            title = _clean_inline(heading.group(1)).strip("*").strip()
            if title:
                output.append(f"**{title.replace('**', '')}**")
            continue
        bullet = _BULLET.match(raw_line)
        if bullet:
            indent = "  " if len(bullet.group(1).replace("\t", "  ")) >= 2 else ""
            content = _clean_inline(bullet.group(2))
            if content:
                output.append(f"{indent}- {content}")
            continue
        numbered = _NUMBERED.match(raw_line)
        if numbered:
            content = _clean_inline(numbered.group(3))
            if content:
                output.append(f"{numbered.group(2)}. {content}")
            continue
        if raw_line.strip().startswith("|") and raw_line.strip().endswith("|"):
            if _TABLE_SEPARATOR.match(raw_line):
                output.append(raw_line.strip())
            else:
                cells = [_clean_inline(cell) for cell in raw_line.strip().strip("|").split("|")]
                output.append("| " + " | ".join(cells) + " |")
            continue
        output.append(_clean_inline(raw_line))

    normalized = "\n".join(output)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def _speak_url(match: re.Match) -> str:
    domain = match.group(1)
    # "siisu.upvictoria.edu.mx" se dice "siisu punto upvictoria punto edu punto mx".
    return " punto ".join(domain.split("."))


def _speak_email(match: re.Match) -> str:
    user = match.group(1).replace(".", " punto ").replace("_", " guion bajo ")
    domain = " punto ".join(match.group(2).split("."))
    return f"{user} arroba {domain}"


def _strip_emoji(text: str) -> str:
    return "".join(
        character for character in text
        if unicodedata.category(character) not in {"So", "Cs", "Co"}
    )


def _close_sentence(text: str) -> str:
    text = text.strip()
    if text and text[-1] not in ".!?:;…":
        text += "."
    return text


def to_speech_text(text: str) -> str:
    """Convierte la respuesta en prosa limpia para la síntesis de voz."""
    normalized = normalize_answer(text)
    spoken_lines: list[str] = []
    lines = normalized.split("\n")
    for position, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        if _TABLE_SEPARATOR.match(stripped):
            continue
        if stripped.startswith("|"):
            following = lines[position + 1].strip() if position + 1 < len(lines) else ""
            if _TABLE_SEPARATOR.match(following):
                # El encabezado de una tabla ("Trámite | Costo") no se lee: suena raro en voz alta.
                continue
            cells = [cell.strip() for cell in stripped.strip("|").split("|") if cell.strip()]
            stripped = f"{cells[0]}: {', '.join(cells[1:])}" if len(cells) > 1 else "".join(cells)
        bullet = re.match(r"^-\s+(.*)$", stripped)
        if bullet:
            stripped = bullet.group(1)
        numbered = re.match(r"^(\d{1,2})\.\s+(.*)$", stripped)
        if numbered:
            stripped = f"{numbered.group(1)}: {numbered.group(2)}"
        stripped = stripped.replace("**", "")
        stripped = _LINK.sub(r"\1", stripped)
        stripped = _INLINE_CODE.sub(r"\1", stripped)
        stripped = _MONEY.sub(_speak_money, stripped)
        stripped = _EMAIL.sub(_speak_email, stripped)
        stripped = _URL.sub(_speak_url, stripped)
        # Símbolos que la voz pronuncia mal o que no aportan al escucharlos.
        stripped = re.sub(r"[#>*_`|~^\\]", " ", stripped)
        stripped = stripped.replace("–", ", ").replace("—", ", ")
        stripped = _strip_emoji(stripped)
        stripped = re.sub(r"\s+", " ", stripped).strip(" ,")
        if stripped:
            spoken_lines.append(_close_sentence(stripped))
    return " ".join(spoken_lines).strip()
