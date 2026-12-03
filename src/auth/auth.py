import os
import jwt
import re
import secrets
import sys
import time
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from dotenv import load_dotenv

# Garantir que as variáveis de ambiente sejam carregadas ANTES de qualquer outra coisa
load_dotenv()

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from ldap3 import Server, Connection, ALL, SUBTREE, ALL_ATTRIBUTES
from ldap3.core.exceptions import LDAPBindError, LDAPSocketOpenError, LDAPException

from resources.database import get_app_db_session
from models.refresh_token import RefreshToken

# --- Configurações --- 
JWT_SECRET = os.getenv("JWT_SECRET")
JWT_EXP_HOURS = int(os.getenv("JWT_EXP_HOURS", 24))
REFRESH_TOKEN_EXP_DAYS = int(os.getenv("REFRESH_TOKEN_EXP_DAYS", 30))
AUTH_ENABLED = os.getenv("AUTH_ENABLED", "true").lower() == "true"

# Torna o scheme opcional se AUTH_ENABLED=false
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login", auto_error=AUTH_ENABLED)

import logging

logger = logging.getLogger(__name__)

# --- Interface e Implementações de Provedor de Autenticação ---

class AuthProviderInterface(ABC):
    """Interface para provedores de autenticação."""
    @abstractmethod
    def authenticate_user(self, username, password) -> dict:
        pass

class MockAuthProvider(AuthProviderInterface):
    """Provedor de autenticação mock para desenvolvimento offline."""
    def authenticate_user(self, username, password) -> dict:
        logger.warning(f"SECURITY ALERT: Attempting MOCK authentication for user: {username}")
        
        # Credenciais de teste
        mock_users = {
            "admin": "admin_hc_uti_2024",
            "uti": "uti1",
            "nir": "nir1",
            "cob": "cob1",
            "bloco": "bloco",
            "comum": "comum"
        }

        # Se password for None, estamos apenas buscando info (ex: refresh token ou pesquisa do AD)
        if password is None:
            # Transforma "daniel.turmina" em "Mock DANIEL TURMINA"
            parts = username.split(".")
            display_name_formatted = " ".join([p.capitalize() for p in parts])
            return {
                "username": username,
                "displayName": [f"Mock {display_name_formatted}"],
                "groups": ["Users"],
                "email": f"{username}@mock.com"
            }

        if username in mock_users and password == mock_users[username]:
            logger.info(f"SECURITY: Mock Authentication SUCCESSFUL for user: {username}")
            return {
                "username": username,
                "displayName": [f"Mock {username.upper()}"],
                "groups": ["Users"],
                "email": f"{username}@mock.com"
            }
        else:
            logger.warning(f"SECURITY: Mock Authentication FAILED for user: {username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, 
                detail="Usuário ou senha incorretos"
            )

class ActiveDirectoryAuthProvider(AuthProviderInterface):
    """Provedor de autenticação real usando LDAP/Active Directory."""
    def __init__(self):
        self.ad_url = os.getenv("AD_URL")
        self.ad_basedn = os.getenv("AD_BASEDN")
        self.ad_bind_user = os.getenv("AD_BIND_USER")
        if self.ad_bind_user:
            # Substitui eventuais duplas contrabarras do .env (ex: EBSERHNET\\user -> EBSERHNET\user)
            self.ad_bind_user = self.ad_bind_user.replace("\\\\", "\\")
        self.ad_bind_password = os.getenv("AD_BIND_PASSWORD")
        if not self.ad_url or not self.ad_basedn:
            logger.critical("AD_URL or AD_BASEDN not found in environment!")
            raise RuntimeError("Active Directory is not configured.")

    def _bind(self, user, password) -> Connection:
        logger.debug(f"LDAP Bind attempt: {user}")
        if not password:
            logger.debug(f"LDAP Bind FAILED: Empty password for {user}")
            raise LDAPBindError("Empty password not allowed")
            
        urls = [url.strip() for url in self.ad_url.split(",")]
        last_exception = None
        
        for url in urls:
            logger.debug(f"Attempting LDAP Bind on server: {url}")
            try:
                server = Server(url, get_info=ALL)
                conn = Connection(
                    server,
                    user=user,
                    password=password,
                    receive_timeout=10,
                )
                if conn.bind():
                    logger.debug(f"LDAP Bind SUCCESS for {user} on server {url}")
                    return conn
                else:
                    logger.debug(f"LDAP Bind FAILED for {user} on server {url}. Result: {conn.result}")
                    # Se as credenciais forem inválidas, falha imediatamente (evita requisições extras demoradas)
                    raise LDAPBindError("Invalid credentials")
            except LDAPBindError as e:
                # Repassa o erro de credenciais inválidas diretamente para cima
                raise e
            except (LDAPException, Exception) as e:
                logger.warning(f"LDAP connection failed on server {url}: {e}")
                last_exception = e
                continue
                
        # Se todos falharem por problemas de rede ou conexão
        raise LDAPBindError(f"All LDAP servers failed. Last error: {last_exception}")

    def authenticate_user(self, username, password) -> dict:
        logger.info(f"--- Starting AD Authentication Process for: {username} ---")
        user_conn = None
        search_conn = None
        try:
            # Se tivermos senha, validamos o usuário primeiro
            if password:
                user_bind_dn = f"EBSERHNET\\{username}"
                user_conn = self._bind(user_bind_dn, password)
                search_conn = user_conn

            # Se não tivermos senha (refresh), precisamos da conta de serviço
            if not search_conn:
                if self.ad_bind_user and self.ad_bind_password:
                    search_conn = self._bind(self.ad_bind_user, self.ad_bind_password)
                else:
                    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Password required for initial auth")

            search_filter = f"(&(objectClass=user)(sAMAccountName={username}))"
            search_conn.search(
                search_base=self.ad_basedn,
                search_filter=search_filter,
                search_scope=SUBTREE,
                attributes=ALL_ATTRIBUTES,
                size_limit=1,
            )

            if not search_conn.entries:
                logger.warning(f"SECURITY: User {username} not found in AD search after successful bind.")
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found in directory")

            entry = search_conn.entries[0]
            attrs = entry.entry_attributes_as_dict
            user_info = {"username": username}

            groups_attr = attrs.get("memberOf") or []
            user_info["groups"] = [
                re.match(r"CN=([^,]+)", group).group(1)
                for group in groups_attr
                if re.match(r"CN=([^,]+)", group)
            ]

            # Filtrar e manter apenas os atributos estritamente necessários no token para evitar cabeçalhos HTTP gigantes (Erro 400)
            atributos_permitidos = {
                "displayName", "cn", "mail", "userPrincipalName", 
                "department", "title", "employeeNumber"
            }

            for key, value in attrs.items():
                if key not in atributos_permitidos:
                    continue
                
                # STRICT TYPE CHECKING: Only allow JSON-serializable primitives
                if isinstance(value, list):
                    # Only keep strings from lists, and ignore binary elements
                    clean_list = [str(v) for v in value if isinstance(v, (str, int, float, bool))]
                    if clean_list:
                        user_info[key] = clean_list
                elif isinstance(value, (str, int, float, bool)):
                    user_info[key] = value

            logger.info(f"SECURITY: AD Authentication SUCCESSFUL for user: {username}")
            return user_info

        except LDAPBindError as e:
            logger.warning(f"SECURITY: AD Authentication FAILED (Invalid Credentials or Bind Error) for: {username} - Details: {e}")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Erro de autenticação/bind no AD: {str(e)}")
        except (LDAPSocketOpenError, LDAPException) as e:
            logger.error(f"AD System/Network Error for user {username}: {type(e).__name__} - {e}")
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f"Erro de conexão com servidor LDAP ({type(e).__name__}): {str(e)}")
        except Exception as e:
            logger.exception(f"Unexpected error in authentication flow for user {username}: {e}")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Erro interno no AD: {str(e)}")
        finally:
            if search_conn and search_conn is not user_conn:
                search_conn.unbind()
            if user_conn:
                user_conn.unbind()

# --- AuthHandler Principal ---

ACTIVE_USER_WINDOW_SECONDS = 15 * 60


class AuthHandler:
    def __init__(self):
        self._provider = None
        self._active_users: dict[str, float] = {}

    def register_user_activity(self, username: str | None) -> None:
        """Registra ou atualiza o timestamp da última atividade do usuário em memória."""
        if not username:
            return
        key = str(username).strip().lower()
        if key:
            self._active_users[key] = time.monotonic()

    def remove_user_activity(self, username: str | None) -> None:
        """Remove imediatamente o usuário do rastreador de atividade (ex.: logout)."""
        if not username:
            return
        key = str(username).strip().lower()
        if key:
            self._active_users.pop(key, None)

    def get_active_users_count(self, window_seconds: int = ACTIVE_USER_WINDOW_SECONDS) -> int:
        """Expurga registros inativos além da janela deslizante e retorna o total de usuários ativos."""
        now = time.monotonic()
        cutoff = now - window_seconds
        expired_users = [user for user, ts in self._active_users.items() if ts < cutoff]
        for user in expired_users:
            self._active_users.pop(user, None)
        return len(self._active_users)

    def extract_username_from_token(self, token: str | None) -> str | None:
        """Extrai o username de um JWT sem registrar nova atividade (útil no logout)."""
        if not token or not JWT_SECRET:
            return None
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"], options={"verify_exp": False})
            return payload.get("username") or payload.get("sub")
        except jwt.InvalidTokenError:
            return None

    @property
    def provider(self) -> AuthProviderInterface:
        if self._provider is None:
            # Re-load env just in case something changed (e.g., in development)
            load_dotenv()
            ad_url = os.getenv("AD_URL")
            # Usa mock se MOCK_AUTH for true, ou se MOCK_BEDS for true e MOCK_AUTH não estiver definido como false
            usar_mock = os.getenv("MOCK_AUTH", "true" if os.getenv("MOCK_BEDS") == "true" else "false").lower() == "true"
            
            if usar_mock:
                logger.warning("Initializing Mock Auth Provider.")
                self._provider = MockAuthProvider()
            elif ad_url and ad_url.strip():
                logger.info(f"Initializing Active Directory Auth Provider (URL: {ad_url}).")
                self._provider = ActiveDirectoryAuthProvider()
            else:
                logger.warning("AD_URL not found or empty. Initializing Mock Auth Provider.")
                self._provider = MockAuthProvider()
        return self._provider

    def authenticate_user(self, username, password):
        return self.provider.authenticate_user(username, password)

    def create_access_token(self, data: dict, expires_delta: timedelta | None = None):
        to_encode = data.copy()
        if 'username' in to_encode:
            to_encode['sub'] = to_encode['username']
        expire = datetime.utcnow() + (expires_delta or timedelta(hours=JWT_EXP_HOURS))
        to_encode.update({"exp": expire})
        if not JWT_SECRET:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="JWT_SECRET not configured")
        return jwt.encode(to_encode, JWT_SECRET, algorithm="HS256")

    async def create_refresh_token(self, user_id: str, groups: list, db: AsyncSession) -> str:
        refresh_token_string = secrets.token_urlsafe(64)
        expires_at = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXP_DAYS)
        new_refresh_token = RefreshToken(user_id=user_id, token=refresh_token_string, groups=groups, expires_at=expires_at)
        db.add(new_refresh_token)
        await db.commit()
        return refresh_token_string

    async def verify_refresh_token(self, refresh_token: str, db: AsyncSession):
        stmt = select(RefreshToken).where(RefreshToken.token == refresh_token)
        result = await db.execute(stmt)
        token_obj = result.scalar_one_or_none()
        if not token_obj or token_obj.expires_at < datetime.utcnow():
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")
        return token_obj

    async def invalidate_refresh_token(self, refresh_token: str, db: AsyncSession):
        stmt = delete(RefreshToken).where(RefreshToken.token == refresh_token)
        await db.execute(stmt)
        await db.commit()

    def decode_token(self, token: str = Depends(oauth2_scheme)):
        if not AUTH_ENABLED:
            self.register_user_activity("dev_user")
            return {
                "username": "dev_user",
                "groups": ["GLO-SEC-HCPE-SETISD", "Users"],
                "email": "dev@localhost"
            }
        
        if not token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
            
        try:
            if not JWT_SECRET:
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="JWT_SECRET not configured")
            payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            self.register_user_activity(payload.get("username") or payload.get("sub"))
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

# Instância única
auth_handler = AuthHandler()
