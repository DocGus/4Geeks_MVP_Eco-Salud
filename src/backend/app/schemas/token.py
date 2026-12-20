from pydantic import BaseModel, Field


class LoginEntrada(BaseModel):
    correo_electronico: str
    contrasena: str = Field(min_length=8)


class TokenRespuesta(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expira_en_minutos: int
