from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
  # Cors
  FRONTEND_URL: str
  FRONTEND_IP_URL: str

  # Authentication
  SECRET_KEY: str
  ALGORITHM: str
  ACCESS_TOKEN_EXPIRE_MINUTES: int
  
  # Base de datos
  DATABASE_URL: str = "sqlite:///database.db"
  DATABASE_ECHO : bool = False 

  model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()   # pyright: ignore[reportCallIssue]