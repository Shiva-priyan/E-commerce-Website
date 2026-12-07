from contextvars import ContextVar
from dataclasses import dataclass


@dataclass
class RequestContext:
    user_id: str
    user_name: str
    user_email: str
    attachment_path: str | None = None


_current_context: ContextVar[RequestContext | None] = ContextVar(
    "current_request_context", default=None
)


def set_request_context(ctx: RequestContext) -> None:
    _current_context.set(ctx)


def get_request_context() -> RequestContext:
    ctx = _current_context.get()
    if ctx is None:
        raise RuntimeError("RequestContext has not been initialized for this request.")
    return ctx