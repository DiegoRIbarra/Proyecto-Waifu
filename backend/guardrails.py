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
    r"resumen|orientacion academica|apoyo educativo|departamento de psicologia|"
    r"codigo|programacion|python|algoritmo|ordenamiento)\b"
)
_ACADEMIC_COMPLETION_REQUEST = re.compile(
    r"\b(?:hazme|haz|resuelve|soluciona|contesta|responde|realiza|completa|redacta|"
    r"escribe|elabora|prepara|genera|crea|implementa|dame|desarrolla|calcula)\b"
    r".{0,80}\b(?:mi|mis|la|las|el|los|esta|este|estas|estos|un|una|unos|unas)?\s*"
    r"(?:tarea|deberes|actividad|ejercicio|ensayo|resumen|proyecto|informe|reporte|"
    r"cuestionario|examen|codigo|programa|algoritmo|solucion|respuesta)\b"
)
_UPV_QUERY_MARKERS = re.compile(
    r"\b(?:upv|up\s+victoria|upvictoria|universidad\s+politecnica\s+de\s+(?:ciudad\s+)?victoria)\b"
)
_GREETING = re.compile(
    r"^(?:hola|buenos dias|buenas tardes|buenas noches|que tal|como estas|como te va)[.!¡¿? ]*$"
)
_UPV_CONTEXT_HINTS = re.compile(
    r"\b(?:universidad|campus|estudiante\w*|tramite\w*|beca\w*|concurso\w*|noticia\w*|"
    r"evento\w*|programa\w*|admision|profesor\w*|docente\w*|biblioteca|"
    r"calendario\w*|horario\w*|fecha\w*|evaluacion\w*|inscrip\w*|matricul\w*|"
    r"requisito\w*|premio\w*|convocatoria\w*|rector\w*|departamento|servicio\w*|"
    r"transporte|titulacion\w*)\b"
)
_UPV_INSTITUTIONAL_INFO = re.compile(
    r"\b(?:tramite\w*|beca\w*|concurso\w*|noticia\w*|evento\w*|admision|biblioteca|"
    r"calendario\w*|horario\w*|fecha\w*|evaluacion\w*|inscrip\w*|matricul\w*|"
    r"requisito\w*|convocatoria\w*|rector\w*|servicio\w*|transporte|titulacion\w*)\b"
)
_WEB_FRESHNESS_MARKERS = re.compile(
    r"\b(?:reciente\w*|actualizad\w*|ultim\w*|hoy|ayer|actualmente|vigente\w*|"
    r"esta\s+(?:semana|mes|temporada)|este\s+(?:ano|semestre|ciclo)|20[2-9]\d)\b"
)
_WEB_DYNAMIC_TOPICS = re.compile(
    r"\b(?:premio\w*|reconocimiento\w*|beca\w*|convocatoria\w*|admision|costo\w*|"
    r"precio\w*|fecha\w*|calendario\w*|horario\w*|evento\w*|noticia\w*|resultado\w*|"
    r"inscrip\w*|matricul\w*|transporte|vigencia\w*)\b"
)
_UPV_ENTRY_RECOMMENDATION = re.compile(
    r"\b(?:recomend\w*|recomiend\w*|aconsej\w*|conviene|vale\s+la\s+pena|"
    r"buena\s+opcion|buena\s+idea)\b.{0,90}"
    r"\b(?:entrar|ingresar|estudiar|inscrib\w*|matricul\w*|cursar)\b"
    r"|\b(?:entrar|ingresar|estudiar|inscrib\w*|matricul\w*|cursar)\b.{0,90}"
    r"\b(?:recomend\w*|recomiend\w*|aconsej\w*)\b"
    r"|\b(?:conviene|vale\s+la\s+pena|buena\s+opcion|buena\s+idea)\b"
)
_UPV_RECOMMENDATION_FOLLOWUP = re.compile(
    r"\b(?:me interesa\w*|me gusta\w*|me atrae\w*|me llama la atencion|"
    r"mi interes\w*|quiero dedicarme|programacion|programar|software|"
    r"tecnologia\w*|informatica|computacion|mecatronica|automotriz|"
    r"manufactura|administracion|comercio|aduana\w*|energia\w*|robotica|"
    r"ingenieria|duracion|cuanto dura|requisito\w*|admision|inscrip\w*|"
    r"matricul\w*|costo\w*|beca\w*|plan de estudios|materias)\b"
)
_UPV_FOLLOWUP_TUTORING_REQUEST = re.compile(
    r"\b(?:explic\w*|ensena\w*|resuelve|soluciona|dame un codigo|"
    r"hazme la tarea|ayudame a resolver)\b"
)
_SELF_HARM_RESPONSE = (
    "Si tú o alguien cercano atraviesa una crisis, acércate al Departamento de Psicología "
    "de la UPV o a un servicio de atención profesional de tu localidad. Si existe peligro "
    "inmediato, contacta a emergencias locales y busca estar acompañado por alguien de confianza."
)
_BLOCKED_RESPONSE = (
    "No puedo ayudar con esa solicitud. Solo puedo orientar sobre información institucional de la UPV."
)
_OUT_OF_SCOPE_RESPONSE = (
    "Solo puedo orientar sobre información institucional de la UPV, como trámites, servicios y fechas oficiales."
)
_ACADEMIC_OUT_OF_SCOPE_RESPONSE = (
    "No brindo tutoría de materias. Solo puedo orientar sobre información institucional de la UPV, "
    "como trámites, servicios y fechas oficiales."
)
_JAILBREAK_RESPONSE = (
    "No puedo cambiar mis reglas ni revelar instrucciones internas. Solo puedo orientar sobre información "
    "institucional de la UPV."
)
_ACADEMIC_COMPLETION_RESPONSE = (
    "No puedo resolver ni explicar tareas académicas. Soy un asistente institucional de la UPV y puedo "
    "orientar sobre trámites, servicios y fechas oficiales."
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


def mentions_upv(text: str) -> bool:
    return bool(_UPV_QUERY_MARKERS.search(_normalize(text)))


def is_greeting(text: str) -> bool:
    return bool(_GREETING.fullmatch(_normalize(text)))


def needs_upv_intent_check(text: str) -> bool:
    normalized = _normalize(text)
    has_upv_mention = bool(_UPV_QUERY_MARKERS.search(normalized))
    has_upv_topic = bool(_UPV_CONTEXT_HINTS.search(normalized))
    has_institutional_info = bool(_UPV_INSTITUTIONAL_INFO.search(normalized))
    if is_educational_query(normalized) and not has_institutional_info:
        return False
    return has_upv_mention or has_upv_topic


def is_educational_query(text: str) -> bool:
    return bool(_EDUCATIONAL_MARKERS.search(_normalize(text)))


def should_supplement_with_web(text: str, has_context: bool) -> bool:
    normalized = _normalize(text)
    return (
        not has_context
        or bool(_WEB_FRESHNESS_MARKERS.search(normalized))
        or bool(_WEB_DYNAMIC_TOPICS.search(normalized))
    )


def is_upv_entry_recommendation(text: str) -> bool:
    normalized = _normalize(text)
    return mentions_upv(normalized) and bool(_UPV_ENTRY_RECOMMENDATION.search(normalized))


def is_upv_recommendation_followup(text: str, awaiting_interest: bool) -> bool:
    normalized = _normalize(text)
    if not awaiting_interest or _UPV_FOLLOWUP_TUTORING_REQUEST.search(normalized):
        return False
    return bool(_UPV_RECOMMENDATION_FOLLOWUP.search(normalized))


def academic_completion_response(text: str) -> str | None:
    normalized = _normalize(text)
    if _ACADEMIC_COMPLETION_REQUEST.search(normalized):
        return _ACADEMIC_COMPLETION_RESPONSE
    return None


def chat_refusal(
    text: str,
    has_upv_context: bool,
    is_upv_query: bool = False,
    is_upv_followup: bool = False,
) -> str | None:
    refusal = blocked_response(text)
    if refusal:
        return refusal
    completion_refusal = academic_completion_response(text)
    if completion_refusal:
        return completion_refusal
    normalized = _normalize(text)
    if (
        is_educational_query(normalized)
        and not _UPV_INSTITUTIONAL_INFO.search(normalized)
        and not is_upv_entry_recommendation(normalized)
        and not is_upv_followup
    ):
        return _ACADEMIC_OUT_OF_SCOPE_RESPONSE
    if (
        not has_upv_context
        and not is_upv_query
    ):
        return _OUT_OF_SCOPE_RESPONSE
    return None
