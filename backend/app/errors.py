from fastapi import Request
from fastapi.responses import JSONResponse

MESSAGES = {
    "invalid_input": ("Revisa los datos ingresados.", "Check the information you entered."),
    "future_period": ("Elige meses hasta el mes actual.", "Choose months up to the current month."),
    "not_found": ("No encontramos ese registro.", "We couldn’t find that record."),
    "unauthorized": ("Revisa la clave de acceso.", "Check the access key."),
    "forbidden": ("Esta sesión no tiene acceso.", "This session doesn’t have access."),
    "unavailable": ("El servicio no está disponible. Intenta de nuevo.", "Service unavailable. Try again."),
    "too_large": ("La solicitud es demasiado larga.", "The request is too large."),
    "rate_limited": ("Espera un momento e inténtalo de nuevo.", "Wait a moment and try again."),
    "conflict": (
        "La solicitud cambió. Actualiza e intenta de nuevo.",
        "The request changed. Refresh and try again.",
    ),
    "ai_manual": ("Puedes continuar con el formulario.", "You can continue with the form."),
    "ai_extracted": ("Revisa estos datos antes de usarlos.", "Review these details before using them."),
    "lot_unavailable": (
        "Al menos un lote ya no cumple los requisitos.",
        "At least one lot no longer qualifies.",
    ),
    "opportunity_unavailable": (
        "Ese grupo no está disponible para planificación.",
        "That group is unavailable for planning.",
    ),
}


def language(request: Request) -> str:
    return "en" if request.headers.get("accept-language", "").lower().startswith("en") else "es"


def message(code: str, locale: str) -> str:
    return MESSAGES[code][locale == "en"]


class ApiError(Exception):
    def __init__(self, code: str, status: int):
        self.code = code
        self.status = status


def response(code: str, status: int, locale: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message(code, locale)}}, status)
