import time
import asyncio
from typing import Optional, List
from datetime import datetime, timedelta
from pydantic import BaseModel, Field
from fastapi import FastAPI, status, HTTPException, Depends, Security, Request, Query
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm, SecurityScopes, APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from jose import JWTError, jwt

# Configuración principal y clave secreta para firmar los tokens
SECRET_KEY = "Alexis_Hernandez_Gutierrez_UPQ" 
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

app = FastAPI(
    title="Mi API con JWT y Seguridad Avanzada",
    description="Alexis Hernandez - Práctica Completa de Seguridad en APIs",
    version="2.0.0"
)

# ==========================================
# MECANISMO DE SEGURIDAD 1: CORS
# ¿Qué hace?: Permite o bloquea el acceso a la API desde páginas web externas o dominios distintos.
# ==========================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permite peticiones desde cualquier origen
    allow_credentials=True,
    allow_methods=["*"],  # Permite todos los métodos HTTP (GET, POST, PUT, DELETE)
    allow_headers=["*"],  # Permite cualquier tipo de cabecera en las peticiones
)


# ==========================================
# MECANISMO DE SEGURIDAD 2: API KEY (Contraseña de aplicación)
# ¿Qué hace?: Pide una clave secreta en la cabecera (X-API-Key) para validar que la app que consume la API sea confiable.
# ==========================================
API_KEY_NAME = "X-API-Key"
VALID_API_KEY = "mi_clave_api_secreta_123"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

def verificar_api_key(api_key: str = Security(api_key_header)):
    # Si la clave que envía el usuario no coincide con la guardada, se le niega el paso
    if api_key != VALID_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado: API Key inválida o no proporcionada."
        )
    return api_key


# ==========================================
# MECANISMO DE SEGURIDAD 3: OAUTH2 Y SCOPES (Permisos por roles)
# ¿Qué hace?: Define los niveles de acceso (permisos) que se le pueden asignar a un usuario.
# ==========================================
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="token",
    scopes={
        "read": "Permiso para consultar usuarios",
        "write": "Permiso para modificar usuarios",
        "admin": "Permiso total de administrador para eliminar"
    }
)

# Base de datos simulada con los dos perfiles requeridos
usuarios_db = {
    "AlexisHG": {
        "username": "AlexisHG",
        "password": "123456",
        "role": "admin",
        "scopes": ["read", "write", "admin"] # Perfil 1: Administrador con todos los permisos
    },
    "JuanP": {
        "username": "JuanP",
        "password": "123456",
        "role": "user",
        "scopes": ["read", "write"] # Perfil 2: Usuario estándar (no tiene permiso 'admin')
    }
}


# ==========================================
# MECANISMO DE SEGURIDAD 4: BOLA / IDOR (Protección de recursos por dueño)
# ¿Qué hace?: Evita que un usuario modifique o vea la información de otro usuario. Cada dato tiene un 'owner' (dueño).
# ==========================================
usuarios = [
    {"id": 1, "nombre": "Juan", "edad": 23, "owner": "JuanP"},
    {"id": 2, "nombre": "Diego", "edad": 23, "owner": "AlexisHG"},
    {"id": 3, "nombre": "Jose", "edad": 19, "owner": "AlexisHG"},
    {"id": 4, "nombre": "Jafet", "edad": 14, "owner": "AlexisHG"},
    {"id": 5, "nombre": "Alexis", "edad": 39, "owner": "AlexisHG"},
    {"id": 6, "nombre": "Juan p", "edad": 23, "owner": "JuanP"},
]


# ==========================================
# MECANISMO DE SEGURIDAD 5: RATE LIMITING Y CUOTAS (Límite de peticiones)
# ¿Qué hace?: Controla la cantidad de peticiones que una misma IP puede hacer en un tiempo determinado para evitar ataques.
# ==========================================
historial_peticiones = {}

def rate_limiter(request: Request, max_peticiones: int = 3, ventana_segundos: int = 60):
    ip_cliente = request.client.host if request.client else "127.0.0.1"
    ahora = time.time()
    
    # Limpiar peticiones antiguas fuera de la ventana de tiempo
    peticiones = historial_peticiones.get(ip_cliente, [])
    peticiones = [t for t in peticiones if ahora - t < ventana_segundos]
    
    # Si sobrepasa el límite, bloquea la petición con error 429
    if len(peticiones) >= max_peticiones:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Límite/Cuota de peticiones excedida. Intente de nuevo en un minuto."
        )
    
    peticiones.append(ahora)
    historial_peticiones[ip_cliente] = peticiones


# ==========================================
# MECANISMO DE SEGURIDAD 6: VALIDACIÓN DE DATOS CON PYDANTIC
# ¿Qué hace?: Valida que el formato, tipo y límites de los datos de entrada sean correctos antes de procesarlos.
# ==========================================
class UsuarioCreate(BaseModel):
    id: int = Field(..., gt=0, description="Identificador de usuario")
    nombre: str = Field(..., min_length=3, max_length=50, json_schema_extra={"example": "Alexis"})
    edad: int = Field(..., ge=1, le=123, description="Edad válida entre 1 y 123")


# ==========================================
# MECANISMO DE SEGURIDAD 7: AUTENTICACIÓN JWT (JSON Web Tokens)
# ¿Qué hace?: Genera tokens temporales e inalterables para verificar la identidad del usuario en cada petición.
# ==========================================
def crear_token_acceso(data: dict):
    datos_a_cifrar = data.copy()
    expiracion = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    datos_a_cifrar.update({"exp": expiracion})
    return jwt.encode(datos_a_cifrar, SECRET_KEY, algorithm=ALGORITHM)

async def obtener_usuario_actual(
    security_scopes: SecurityScopes, 
    token: str = Depends(oauth2_scheme)
):
    if security_scopes.scopes:
        authenticate_value = f'Bearer scope="{security_scopes.scope_str}"'
    else:
        authenticate_value = "Bearer"

    credenciales_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar el token o ha expirado",
        headers={"WWW-Authenticate": authenticate_value},
    )
    
    try:
        # Decodificar el token para extraer el usuario y sus permisos
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        token_scopes: List[str] = payload.get("scopes", [])
        if username is None or username not in usuarios_db:
            raise credenciales_exception
    except JWTError:
        raise credenciales_exception

    # Verificar que el token tenga el scope (permiso) necesario para ejecutar el endpoint
    for scope in security_scopes.scopes:
        if scope not in token_scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permiso insuficiente: Se requiere el scope '{scope}'"
            )

    return usuarios_db[username]


# ------------------------------------------
# ENDPOINT PARA OBTENER TOKEN (LOGIN)
# ------------------------------------------
@app.post("/token", tags=["Autenticación"])
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = usuarios_db.get(form_data.username)
    if not user or user["password"] != form_data.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos"
        )
    
    # Genera el token con el rol y permisos (scopes) del usuario
    token = crear_token_acceso(data={
        "sub": user["username"], 
        "role": user["role"],
        "scopes": user["scopes"]
    })
    return {"access_token": token, "token_type": "bearer"}


# ------------------------------------------
# ENDPOINTS PÚBLICOS Y PRUEBAS INDIVIDUALES
# ------------------------------------------
@app.get("/", tags=["Inicio"])
async def bienvenida():
    return {"mensaje": "¡Bienvenido a mi API con JWT y Seguridad Avanzada!"}

# Prueba directa de la API Key únicamente
@app.get("/public/data", tags=["API Key"])
async def datos_protegidos_api_key(api_key: str = Depends(verificar_api_key)):
    return {"mensaje": "Acceso concedido exitosamente mediante API Key válida."}

# Prueba directa del Rate Limiter (Cuotas)
@app.get("/limited-endpoint", tags=["Rate Limiter / Cuotas"])
async def endpoint_limitado(request: Request):
    rate_limiter(request, max_peticiones=3, ventana_segundos=60)
    return {"mensaje": "Petición procesada correctamente dentro de la cuota permitida."}

@app.get("/HolaMundo", tags=["Bienvenida Asíncrona"])
async def hola():
    await asyncio.sleep(4)
    return {"mensaje": "¡Hola mundo FastAPI!", "estatus": "200"}


# ------------------------------------------
# ENDPOINTS PRINCIPALES (CRUD PROTEGIDOS POR API KEY Y TOKEN JWT)
# ------------------------------------------

# 1. Leer Usuarios: Requiere API Key + Token con scope 'read' (Soportado por ambos perfiles)
@app.get("/v1/usuarios/", tags=["CRUD HTTP"])
async def leer_usuarios(
    _api_key: str = Depends(verificar_api_key),
    user_auth: dict = Security(obtener_usuario_actual, scopes=["read"])
):
    return {
        "status": "200",
        "total": len(usuarios),
        "usuarios": usuarios
    }

# 2. Actualizar Usuario: Requiere API Key + Token con scope 'write' + Validación BOLA/IDOR
@app.put("/v1/usuarios/{id_buscado}", tags=["CRUD HTTP"])
async def actualizar_usuario(
    id_buscado: int, 
    datos_nuevos: dict, 
    _api_key: str = Depends(verificar_api_key),
    user_auth: dict = Security(obtener_usuario_actual, scopes=["write"])
):
    for usr in usuarios:
        if usr["id"] == id_buscado:
            # Validación BOLA/IDOR: Si no es el dueño ni un 'admin', se deniega la modificación
            if usr["owner"] != user_auth["username"] and user_auth["role"] != "admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Acceso denegado: No tienes permiso sobre el recurso de otro usuario."
                )
            
            usr.update(datos_nuevos)
            return {
                "mensaje": f"Usuario actualizado por {user_auth['username']}",
                "usuario": usr
            }
        
    raise HTTPException(status_code=404, detail="Usuario no encontrado")  

# 3. Eliminar Usuario: Requiere API Key + Token con scope 'admin' (Solo AlexisHG puede por su rol)
@app.delete("/v1/usuarios/{id}", tags=["CRUD HTTP"], status_code=status.HTTP_200_OK)
async def eliminar_usuario(
    id: int, 
    _api_key: str = Depends(verificar_api_key),
    user_auth: dict = Security(obtener_usuario_actual, scopes=["admin"])
):
    for usuario in usuarios:
        if usuario["id"] == id:
            usuarios.remove(usuario)
            return {
                "mensaje": f"Usuario eliminado por: {user_auth['username']}" 
            }
    raise HTTPException(status_code=400, detail="Usuario no encontrado")