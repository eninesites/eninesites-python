"""``--dry-run``: a write checked by the server and saved nowhere, returned as the result.

A write verb acts by default. Under ``--dry-run`` its api function runs as usual, GETs
included, because a write often resolves something first, and the client stops at the first
request that is not a GET: it raises ``Planned`` carrying that request, and ``writes``
returns it as a ``PlannedRequest``. Every write verb sends at most one such request (a test
holds that), so the one recorded is the whole of what the verb would change.

The server runs a write sent with ``?dry_run=true`` in full and rolls it back (server #232),
so it can answer as the real write would, refusals included. The client sends the write that
way only when the server's own OpenAPI spec (``SPEC_PATH``) lists ``dry_run`` for that
operation (``offered``), and never an upload, whose file the server cannot take back; the
record then says ``checked`` and carries the server's ``answer``. Otherwise nothing is sent,
and the record says why (``reason``). A server that cannot show its spec gets nothing sent.

``writes`` is also the one place that says a verb writes: it marks the api function, and
each noun's parser gives ``--dry-run`` to exactly the verbs whose function is marked. The
``dry_run`` parameter itself is written into each function's own signature, because the
surface checks read the signature (``inspect.signature`` and the AST), and a parameter a
decorator added would be invisible to both.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Callable
from typing import Any, Literal, ParamSpec, Protocol, TypedDict, TypeVar, cast

from eninesites.lib.jsonvalue import Json, JsonObject

P = ParamSpec("P")
R = TypeVar("R")

FLAG_HELP = (
    "Have the server check the change, and save nothing (uploads are only shown)"
)

#: Where the server publishes its OpenAPI spec; no login is needed to read it.
SPEC_PATH = "/api/v1/openapi.json"
#: The spec's own name for the query parameter that makes a write a dry run.
SPEC_PARAMETER = "#/components/parameters/dry_run"
UPLOAD = (
    "an upload is not sent in a dry run, because the server cannot undo a file it saved"
)
NOT_OFFERED = "this server's API spec does not offer a dry run for this request"
UNSUPPORTED = "the server cannot dry-run this write, because it changes files on disk"


class PlannedRequest(TypedDict):
    """What a write verb would have done under ``--dry-run``.

    ``method`` and ``path`` are the HTTP request (``path`` under the base URL), or, for a
    verb that writes the local config file, ``WRITE`` or ``REMOVE`` and the file's path.
    ``body`` is the JSON body, ``files`` the files a multipart upload would carry, ``form``
    its other fields. ``checked`` is true when the server ran the write and rolled it back,
    and ``answer`` is then what it answered (null for an empty reply); ``reason`` says why a
    request was not checked, and is null when it was or when no server is involved.
    """

    dry_run: Literal[True]
    method: str
    path: str
    query: JsonObject | None
    body: Json
    files: list[str] | None
    form: dict[str, str] | None
    checked: bool
    answer: Json
    reason: str | None


class Planned(Exception):
    """The request a dry run stopped at, before it was sent."""

    def __init__(  # pylint: disable=too-many-arguments
        self,
        method: str,
        path: str,
        *,
        query: dict[str, Any] | None = None,
        body: Any = None,
        files: list[str] | None = None,
        form: dict[str, str] | None = None,
        checked: bool = False,
        answer: Any = None,
        reason: str | None = None,
    ) -> None:
        super().__init__(f"would send {method} {path}")
        self.method = method
        self.path = path
        self.query = query
        self.body = body
        self.files = files
        self.form = form
        self.checked = checked
        self.answer = answer
        self.reason = reason

    def record(self) -> PlannedRequest:
        """The planned request as a verb's result."""
        return {
            "dry_run": True,
            "method": self.method,
            "path": self.path,
            "query": self.query,
            "body": self.body,
            "files": self.files,
            "form": self.form,
            "checked": self.checked,
            "answer": self.answer,
            "reason": self.reason,
        }


def offered(spec: object, method: str, path: str) -> bool:
    """Whether the server's OpenAPI ``spec`` lists ``dry_run`` for ``method path``.

    ``path`` is the request's path; the most specific template it matches is the operation.
    """
    paths = spec.get("paths") if isinstance(spec, dict) else None
    if not isinstance(paths, dict):
        return False
    found = [
        (template, item)
        for template, item in paths.items()
        if isinstance(item, dict) and _matches(str(template), path)
    ]
    if not found:
        return False
    _, item = max(found, key=lambda pair: len(re.sub(r"\{[^}]+\}", "", pair[0])))
    operation = item.get(method.lower())
    if not isinstance(operation, dict):
        return False
    params = [*_listed(item.get("parameters")), *_listed(operation.get("parameters"))]
    return any(_is_dry_run(p) for p in params)


def _matches(template: str, path: str) -> bool:
    pattern = "/".join(
        "[^/]+" if re.fullmatch(r"\{[^}]+\}", part) else re.escape(part)
        for part in template.split("/")
    )
    return re.fullmatch(pattern, path) is not None


def _listed(value: object) -> list[dict[str, Any]]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def _is_dry_run(param: dict[str, Any]) -> bool:
    by_name = param.get("name") == "dry_run" and param.get("in") == "query"
    return param.get("$ref") == SPEC_PARAMETER or by_name


def writes(fn: Callable[P, R]) -> Callable[P, R]:
    """Mark ``fn`` as a write verb, and return its planned request under ``dry_run``."""

    @functools.wraps(fn)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return fn(*args, **kwargs)
        except Planned as planned:
            return cast(R, planned.record())

    setattr(wrapper, "writes", True)
    return wrapper


def is_write(fn: object) -> bool:
    """Whether ``fn`` is a write verb's api function."""
    return bool(getattr(fn, "writes", False))


def is_planned(result: object) -> bool:
    """Whether a verb's result is a planned request rather than what it did."""
    return isinstance(result, dict) and result.get("dry_run") is True


def done(result: R | PlannedRequest) -> R:
    """A write verb's own result, typed as such; ``TypeError`` if it is a planned request.

    A write verb returns ``<Result> | PlannedRequest``. A Python caller that did not ask for a
    dry run passes the result through this to index it as ``<Result>``.
    """
    if is_planned(result):
        raise TypeError(
            "this result is a dry run's planned request, not what the verb did"
        )
    return cast(R, result)


class ArgumentHolder(Protocol):  # pylint: disable=too-few-public-methods
    """A parser: whatever takes an argument."""

    def add_argument(self, *names: str, **options: Any) -> Any:
        """Declare one argument."""


def add_flag(holder: ArgumentHolder) -> None:
    """Give a write verb's parser the ``--dry-run`` switch."""
    holder.add_argument("--dry-run", action="store_true", help=FLAG_HELP)
