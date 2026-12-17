"""Validasi kebijakan password sesuai PRD."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PasswordValidation:
    valid: bool
    errors: tuple[str, ...]


def validate_password(password: str, confirmation: str | None = None) -> PasswordValidation:
    errors: list[str] = []
    if len(password) < 10:
        errors.append("Password minimal 10 karakter.")
    if not any(character.isupper() for character in password):
        errors.append("Password wajib memiliki minimal 1 huruf besar.")
    if not any(character.isdigit() for character in password):
        errors.append("Password wajib memiliki minimal 1 angka.")
    if confirmation is not None and password != confirmation:
        errors.append("Konfirmasi password tidak sama.")
    return PasswordValidation(valid=not errors, errors=tuple(errors))
