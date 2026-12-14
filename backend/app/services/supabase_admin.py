import uuid

import httpx

from app.core.settings import get_settings

# Supabase has no "ban forever" flag: a very long ban is the documented way.
_FOREVER = "876000h"


class SupabaseAdminError(Exception):
    pass


class SupabaseAdmin:
    """Thin client for the Supabase Auth admin API (service role key, backend only)."""

    def __init__(self) -> None:
        settings = get_settings()
        self._base = f"{settings.supabase_url.rstrip('/')}/auth/v1"
        self._frontend_url = settings.frontend_url.rstrip("/")
        key = settings.supabase_service_role_key
        self._headers = {"apikey": key, "Authorization": f"Bearer {key}"}

    def _request(self, method: str, path: str, **kwargs) -> dict:
        try:
            response = httpx.request(
                method, f"{self._base}{path}", headers=self._headers, timeout=15, **kwargs
            )
        except httpx.HTTPError as exc:
            raise SupabaseAdminError("Supabase unreachable") from exc
        if response.status_code >= 400:
            raise SupabaseAdminError(f"Supabase error {response.status_code}")
        return response.json() if response.content else {}

    def invite(self, email: str) -> uuid.UUID:
        """Send the invitation email (Supabase 'Invite user' template)."""
        data = self._request(
            "POST",
            "/invite",
            json={"email": email},
            params={"redirect_to": f"{self._frontend_url}/nova-contrasenya"},
        )
        return uuid.UUID(data["id"])

    def set_banned(self, user_id: uuid.UUID, banned: bool) -> None:
        self._request(
            "PUT", f"/admin/users/{user_id}", json={"ban_duration": _FOREVER if banned else "none"}
        )

    def delete_user(self, user_id: uuid.UUID) -> None:
        self._request("DELETE", f"/admin/users/{user_id}")

    def find_user_id(self, email: str) -> uuid.UUID | None:
        data = self._request("GET", "/admin/users", params={"per_page": 1000})
        for user in data.get("users", []):
            if user.get("email", "").lower() == email.lower():
                return uuid.UUID(user["id"])
        return None


def get_supabase_admin() -> SupabaseAdmin:
    return SupabaseAdmin()
