from __future__ import annotations

import re
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, metadata

_PACKAGE_NAME = "curl-solve"


def _parse_author(raw: str) -> tuple[str, str]:
    """Return (name, email) from 'Name <email>' notation or plain name."""
    raw = (raw or "").strip()
    match = re.compile(r"^(.*?)\s*<([^>]+)>\s*$").match(raw)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return raw, ""


@dataclass(frozen=True)
class PackageMetadata:
    """Immutable snapshot of a package's distribution metadata."""

    name: str
    version: str
    author: str
    email: str
    license: str

    @classmethod
    def load(cls, package: str = _PACKAGE_NAME) -> PackageMetadata:
        """Load metadata from the installed distribution."""
        try:
            meta = metadata(package)
        except PackageNotFoundError:
            return cls(name=package, version="0.1.0", author="", email="", license="")

        raw_author = meta.get("Author-email") or meta.get("Author") or ""
        author, email = _parse_author(raw_author)

        return cls(
            name=meta.get("Name") or package,
            version=meta.get("Version", ""),
            author=author,
            email=email,
            license=meta.get("License", ""),
        )


_pkg_meta: PackageMetadata = PackageMetadata.load()
