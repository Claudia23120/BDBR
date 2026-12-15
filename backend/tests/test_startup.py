import subprocess
import sys


def test_the_app_starts_on_a_machine_without_a_system_timezone_database():
    """Vercel's functions have no /usr/share/zoneinfo: importing the app must not need it.

    Runs in a fresh interpreter whose system time zone path is empty, so only the bundled
    `tzdata` package can provide Europe/Madrid.
    """
    code = (
        "import os; os.environ['NUXT_PUBLIC_SUPABASE_URL']='https://x.supabase.co'; "
        "import app.main; from zoneinfo import ZoneInfo; ZoneInfo('Europe/Madrid'); print('ok')"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        env={"PYTHONTZPATH": "/nonexistent", "PATH": "/usr/bin"},
        capture_output=True,
        text=True,
        cwd=".",
    )
    assert result.returncode == 0, result.stderr[-500:]
    assert result.stdout.strip().endswith("ok")
