import os
import secrets

from fastapi import Header, HTTPException


def require_api_key(x_api_key: str | None = Header(None)) -> None:
    pass
