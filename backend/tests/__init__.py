import os

# Must run before the app (and its cached settings) is imported.
os.environ["NUXT_PUBLIC_SUPABASE_URL"] = "https://test.supabase.co"
os.environ["APP_ENV"] = "dev"
os.environ.pop("DATABASE_URL", None)
