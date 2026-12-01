


from pydantic import field_validator

from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings (BaseSettings):
    DATABASE_URL : str = "sqlite:///database.db"
    DATABASE_ECHO : bool = False 
    
    model_config = SettingsConfigDict(env_file=".env", extra= "ignore")
    
    @field_validator("DATABASE_URL")
    @classmethod
    def  dependencia(cls, url: str)->str: 
        if url.startswith(("postgres://", "postgresql://")):
            raise ValueError("usa postgres+psycopg://.  (el poryecto necesita 3)")
        return url 
    
db_settings = DatabaseSettings()