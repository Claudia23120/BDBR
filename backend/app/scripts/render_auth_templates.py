"""Prepare the two Supabase Auth emails (invitation, password recovery) for pasting.

Supabase renders these with its own engine and doesn't know our `{{ logo_url }}`, so the
logo has to be a fixed URL. Usage:

    python -m app.scripts.render_auth_templates https://example.org/logo.png

Writes emails/dist/*.html and prints the subject to use for each one.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEMPLATES = {
    "1-invitacio.html": ("Invite user", "Et donem la benvinguda a la colla · Intranet BDBR"),
    "5-recuperar-contrasenya.html": (
        "Reset password",
        "Restableix la teva contrasenya · Intranet BDBR",
    ),
}


def main() -> None:
    if len(sys.argv) != 2 or not sys.argv[1].startswith("https://"):
        sys.exit(__doc__)
    logo_url = sys.argv[1]
    out = ROOT / "emails" / "dist"
    out.mkdir(exist_ok=True)
    for filename, (supabase_name, subject) in TEMPLATES.items():
        html = (ROOT / "emails" / filename).read_text().replace("{{ logo_url }}", logo_url)
        (out / filename).write_text(html)
        print(f"{out / filename}")
        print(f"  Supabase → Authentication → Email Templates → «{supabase_name}»")
        print(f"  Subject: {subject}\n")


if __name__ == "__main__":
    main()
