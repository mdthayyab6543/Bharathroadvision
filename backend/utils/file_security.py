"""
backend/utils/file_security.py
------------------------------
Secure path containment and traversal prevention utilities.
Ensures file operations remain strictly inside designated root directories
and blocks path traversal, symlink escapes, and absolute path injection.
"""
from __future__ import annotations

import os
from pathlib import Path
from fastapi import HTTPException, status


def secure_path(candidate: str | Path, base_dir: Path) -> Path:
    """
    Resolve *candidate* relative to *base_dir* and ensure it strictly resides within *base_dir*.
    Rejects:
      - Absolute path strings that point outside base_dir
      - Relative paths containing traversal elements (.. / etc.)
      - Symlinks that resolve outside base_dir
    Returns the resolved Path object.
    Raises HTTPException(400) on traversal/invalid path.
    """
    base_resolved = base_dir.resolve()

    if isinstance(candidate, str):
        # Disallow raw absolute paths from client
        if os.path.isabs(candidate):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Absolute file paths are not permitted.",
            )
        target = (base_resolved / candidate).resolve()
    else:
        target = candidate.resolve()

    try:
        # relative_to raises ValueError if target does not start with base_resolved
        target.relative_to(base_resolved)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Path traversal attempt detected or target outside allowed root.",
        )

    return target
