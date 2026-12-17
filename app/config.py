"""Konfigurasi runtime aplikasi BUMDes.

Konfigurasi hanya membaca environment/berkas .env.local. Kredensial rahasia
perangkat tidak pernah disimpan di modul ini.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv


class ConfigurationError(ValueError):
    """Konfigurasi aplikasi tidak valid."""


@dataclass(frozen=True, slots=True)
class Settings:
    environment: str
    supabase_url: str
    supabase_anon_key: str
    log_level: str = "INFO"
    google_client_id: str = ""
    request_timeout_seconds: float = 10.0

    @property
    def is_configured(self) -> bool:
        return bool(
            self.supabase_url
            and self.supabase_anon_key
            and "ganti-dengan" not in self.supabase_anon_key
        )

    @property
    def rest_url(self) -> str:
        return f"{self.supabase_url.rstrip('/')}/rest/v1"

    @property
    def auth_url(self) -> str:
        return f"{self.supabase_url.rstrip('/')}/auth/v1"

    @classmethod
    def from_env(cls, env_file: str | Path | None = ".env.local") -> "Settings":
        if env_file is not None:
            load_dotenv(env_file, override=False)

        environment = os.getenv("BUMDES_ENV", "development").strip().lower()
        supabase_url = os.getenv("BUMDES_SUPABASE_URL", "").strip()
        anon_key = os.getenv("BUMDES_SUPABASE_ANON_KEY", "").strip()
        log_level = os.getenv("BUMDES_LOG_LEVEL", "INFO").strip().upper()
        google_client_id = os.getenv("BUMDES_GOOGLE_CLIENT_ID", "").strip()

        if supabase_url:
            parsed = urlparse(supabase_url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ConfigurationError("BUMDES_SUPABASE_URL harus berupa URL HTTP/HTTPS valid.")
            if environment == "production" and parsed.scheme != "https":
                raise ConfigurationError("Produksi wajib menggunakan Supabase HTTPS.")

        if log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ConfigurationError(f"BUMDES_LOG_LEVEL tidak dikenal: {log_level}")

        return cls(
            environment=environment,
            supabase_url=supabase_url.rstrip("/"),
            supabase_anon_key=anon_key,
            log_level=log_level,
            google_client_id=google_client_id,
        )

    def public_status(self) -> dict[str, str | bool]:
        """Status aman untuk UI; tidak pernah membocorkan anon key."""

        return {
            "environment": self.environment,
            "supabase_url": self.supabase_url,
            "configured": self.is_configured,
            "online_required": True,
        }
