import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import models

_PREFIX = "fernet:"


def _fernet() -> Fernet:
    configured_key = getattr(
        settings,
        "SPOTIFY_TOKEN_ENCRYPTION_KEY",
        "",
    )
    key_material = configured_key or settings.SECRET_KEY
    derived_key = hashlib.sha256(key_material.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(derived_key))


class EncryptedTextField(models.TextField):
    description = "Encrypted text"

    def get_prep_value(self, value):
        if value is None:
            return value

        if isinstance(value, str) and value.startswith(_PREFIX):
            return value

        token = _fernet().encrypt(str(value).encode("utf-8"))
        return _PREFIX + token.decode("ascii")

    def from_db_value(self, value, expression, connection):
        if value is None:
            return value
        if not value.startswith(_PREFIX):
            return value

        try:
            decrypted = _fernet().decrypt(
                value[len(_PREFIX):].encode("ascii")
            )
        except InvalidToken:
            return ""
        return decrypted.decode("utf-8")
