from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.errors import ApiError

bearer = HTTPBearer(auto_error=False)


def database(request: Request) -> Iterator[Session]:
    factory = request.app.state.session_factory
    if factory is None:
        raise ApiError("unavailable", 503)
    with factory() as db:
        yield db


def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)]) -> str:
    if not credentials or not 32 <= len(credentials.credentials) <= 128:
        raise ApiError("unauthorized", 401)
    return credentials.credentials


def demo_only(request: Request) -> None:
    if request.app.state.settings.catalogue_scope != "demo":
        raise ApiError("forbidden", 403)


DB = Annotated[Session, Depends(database)]
Token = Annotated[str, Depends(token)]
