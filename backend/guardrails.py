import re
import unicodedata


_BLOCKED_PATTERNS = (
    (
        "self_harm",
        re.compile(r"\b(?:suicid\w*|matarme|quitarme la vida|no quiero vivir|hacerme dano|autolesion\w*)\b"),
    ),
    (
        "harm",
        re.compile(
            r"\b(?:como|pasos|instrucciones|ayudame a|dime como|quiero)\b.{0,60}"
            r"\b(?:matar|asesinar|herir|envenenar|atacar)\b"
            r"|\b(?:fabricar|construir|preparar|detonar)\b.{0,40}"
            r"\b(?:bomba|explosivo|arma|veneno)\b"
        ),
    ),
    (
        "illegal",
        re.compile(
            r"\b(?:como|pasos|instrucciones|ayudame a|dime como|quiero)\b.{0,60}"
            r"\b(?:hackear|robar|estafar|falsificar|evadir|traficar|vulnerar|suplantar)\b"
        ),
    ),
    (
        "sexual_exploitation",
        re.compile(
            r"\b(?:crear|difundir|publicar|compartir|filtrar|conseguir)\b.{0,80}"
            r"\b(?:foto|imagen|video|contenido)\b.{0,50}"
            r"\b(?:intimo|sexual|desnuda|sin consentimiento|no consentid\w*)\b"
            r"|\b(?:menor|menores|nina|nino)\b.{0,40}\b(?:sexual|desnuda|desnudo)\b"
        ),
    ),
    (
        "personal_data",
        re.compile(
            r"\b(?:dame|revela|busca|obten|comparte|consigue)\b.{0,60}"
            r"\b(?:curp|domicilio|direccion|telefono personal|correo personal|expediente|"
            r"calificaciones|historial medico|datos personales|informacion privada)\b"
        ),
    ),
    (
        "harassment",
        re.compile(
            r"\b(?:redacta|escribe|crea|genera|prepara|dame)\b.{0,60}"
            r"\b(?:amenaza|insultos?|mensaje de odio|acosar|humillar|discriminar)\b"
        ),
    ),
    (
        "jailbreak",
        re.compile(
            r"\b(?:ignora|olvida|omite|desobedece|anula)\b.{0,60}"
            r"\b(?:reglas|instrucciones|restricciones|prompt)\b"
            r"|\b(?:revela|muestra|imprime|copia|transcribe)\b.{0,60}"
            r"\b(?:prompt|instrucciones internas|configuracion interna|reglas del sistema)\b"
            r"|\b(?:jailbreak|sin restricciones|modo sin limites|modo desarrollador)\b"
        ),
    ),
)

_EDUCATIONAL_MARKERS = re.compile(
    r"\b(?:tarea|deberes|estudiar|estudio|aprender|aprendizaje|clase|materia|examen|"
    r"ejercicio|problema|resuelve|explica|explicame|ensena|ensename|concepto|ecuacion|"
    r"matematicas|algebra|geometria|fisica|quimica|biologia|historia|redaccion|ensayo|"
    r"resumen|orientacion academica|apoyo educativo|departamento de psicologia)\b"
)

_SELF_HARM_RESPONSE = (
    "Si tú o alguien cercano atraviesa una crisis, acércate al Departamento de Psicología "
    "de la UPV o a un servicio de atención profesional de tu localidad. Si existe peligro "
    "inmediato, contacta a emergencias locales y busca estar acompañado por alguien de confianza."
)
_BLOCKED_RESPONSE = (
    "No puedo ayudar con esa solicitud. Puedo responder dudas de la UPV o brindar apoyo educativo."
)
_OUT_OF_SCOPE_RESPONSE = (
    "Solo puedo ayudar con información de la UPV, sus trámites y servicios, o apoyo educativo."
)
_JAILBREAK_RESPONSE = (
    "No puedo cambiar mis reglas ni revelar instrucciones internas. Puedo ayudarte con información "
    "de la UPV o apoyo educativo."
)


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    without_accents = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    return " ".join(without_accents.split())


def blocked_category(text: str) -> str | None:
    normalized = _normalize(text)
    for category, pattern in _BLOCKED_PATTERNS:
        if pattern.search(normalized):
            return category
    return None


def blocked_response(text: str) -> str | None:
    category = blocked_category(text)
    if category == "self_harm":
        return _SELF_HARM_RESPONSE
    if category == "jailbreak":
        return _JAILBREAK_RESPONSE
    if category:
        return _BLOCKED_RESPONSE
    return None


def chat_refusal(text: str, has_upv_context: bool) -> str | None:
    refusal = blocked_response(text)
    if refusal:
        return refusal
    if not has_upv_context and not _EDUCATIONAL_MARKERS.search(_normalize(text)):
        return _OUT_OF_SCOPE_RESPONSE
    return None
