from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def test_dependencies_are_declared_where_vercel_reads_them():
    """Vercel installs from the manifest it finds in backend/. A pyproject.toml without a
    [project] dependency list (we only used it for tool settings) made it install nothing,
    and the function died with "No module named 'fastapi'".
    """
    requirements = (BACKEND / "requirements.txt").read_text()
    for package in ("fastapi", "sqlalchemy", "psycopg", "pyjwt", "tzdata", "jinja2", "boto3"):
        assert package in requirements.lower(), f"{package} missing from requirements.txt"

    pyproject = BACKEND / "pyproject.toml"
    assert not pyproject.exists(), (
        "Keep tool settings in pytest.ini / ruff.toml: a pyproject.toml without "
        "[project].dependencies hides requirements.txt from Vercel"
    )


def test_the_python_version_is_pinned_for_vercel():
    assert (BACKEND / ".python-version").read_text().strip() == "3.12"
