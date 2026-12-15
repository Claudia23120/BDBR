from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

_env = Environment(
    loader=FileSystemLoader(Path(__file__).parent / "templates"),
    # Every {{ value }} is HTML-escaped: titles and descriptions come from users.
    autoescape=select_autoescape(["html"]),
)


def render(template: str, **context) -> str:
    return _env.get_template(template).render(**context)


def single_line(text: str) -> str:
    """For subjects: a newline in a header would be an injection vector."""
    return " ".join(text.split())


def agenda_html(agenda: str | None) -> Markup:
    """Meeting agenda (one point per line) as a safe HTML list. Each line is escaped."""
    points = [line.strip() for line in (agenda or "").splitlines() if line.strip()]
    if not points:
        return Markup("")
    items = "".join(f"<li>{escape(point)}</li>" for point in points)
    return Markup(f'<ul style="margin:0;padding-left:20px">{items}</ul>')
