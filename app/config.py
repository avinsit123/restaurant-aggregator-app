"""Exercise 1: Settings.

A pydantic-settings BaseSettings class, plus a module-level instance
`settings = Settings()`. In local development it also reads a .env file.

Fields (type, default, environment variable):
    openrouter_api_key     SecretStr  required                      OPENROUTER_API_KEY
    google_places_api_key  SecretStr  required                      GOOGLE_PLACES_API_KEY
    database_url           SecretStr  required                      DATABASE_URL
    model                  str        anthropic/claude-haiku-5.5    MODEL
    max_model_calls        int        20                            MAX_MODEL_CALLS
    max_search_calls       int        4                             MAX_SEARCH_CALLS
    max_browse_calls       int        15                            MAX_BROWSE_CALLS
    http_timeout_seconds   float      15                            HTTP_TIMEOUT_SECONDS
    visitor_daily_searches int        10                            VISITOR_DAILY_SEARCHES
    site_daily_searches    int        100                           SITE_DAILY_SEARCHES
    site_monthly_searches  int        1000                          SITE_MONTHLY_SEARCHES
    rate_limit_storage_url str        memory://                     RATE_LIMIT_STORAGE_URL

Rules:
    - Fail fast: `settings = Settings()` runs on first import, so a missing required
      variable stops the app before it serves anything.
    - SecretStr prints as ********** in logs and errors; call .get_secret_value()
      only where a key is actually sent.
    - Code never reads os.environ directly.

Done when: unsetting GOOGLE_PLACES_API_KEY makes the app fail at startup with an
error naming the field.

Env files: Neon wrote DATABASE_URL to .env.local, but the spec reads .env. In
pydantic-settings, env_file can be a tuple, e.g. (".env", ".env.local").

Once you have implemented the class, replace `settings = None` below with
`settings = Settings()`.
"""

# TODO Exercise 1: define Settings(BaseSettings) and replace this with Settings().
# Until then the app fails clearly the first time anything uses a setting.

from pydantic_settings import BaseSettings, SettingsConfigDict 
from pydantic import SecretStr

class Settings(BaseSettings):

  model_config = SettingsConfigDict(env_file=(".env" , ".env.local"), extra="ignore", hide_input_in_errors=True)
  google_places_api_key: SecretStr 
  openrouter_api_key: SecretStr 
  database_url: SecretStr
  model: str = "anthropic/claude-haiku-5.5"
  max_model_calls: int = 20
  max_search_calls: int = 4 
  max_browse_calls: int = 15
  http_timeout_seconds : float = 15
  visitor_daily_searches: int = 10
  site_daily_searches: int = 100
  site_monthly_searches: int = 1000
  rate_limit_storage_url: str = "memory://"
  arize_space_id: str | None = None
  arize_api_key: SecretStr | None = None
  


settings = Settings()

