# src/routers/auth.py

import os
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Response, Request, status, Form

from fastapi.security import OAuth2PasswordRequestForm

from starlette.concurrency import run_in_threadpool



from auth.auth import auth_handler, JWT_EXP_HOURS, REFRESH_TOKEN_EXP_DAYS

from resources.database import get_app_db_session

from sqlalchemy.ext.asyncio import AsyncSession



router = APIRouter(prefix="/api", tags=["Authentication"])



from models.usuario_perfil import UsuarioPerfil
from sqlalchemy import select

@router.post("/login")
async def login(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    remember_me: bool = Form(False),
    db: AsyncSession = Depends(get_app_db_session)
):
    """
    Logs in a user, returns a JWT access token, and optionally sets an HttpOnly refresh token cookie.
    """
    try:
        user = await run_in_threadpool(auth_handler.authenticate_user, form_data.username, form_data.password)
        user["username"] = user["username"].strip().lower()
        
        # Consultar o perfil do usuário no banco de dados local
        stmt = select(UsuarioPerfil).where(UsuarioPerfil.username == user["username"])
        result = await db.execute(stmt)
        perfil_obj = result.scalar_one_or_none()
        # 2. Super Administradores liberados por padrão (para nunca travar o sistema)
        SUPER_ADMINS = ["admin", "daniel.turmina"]
        if user["username"] in SUPER_ADMINS:
            user["perfil"] = "Administrador"
        elif perfil_obj is not None:
            user["perfil"] = perfil_obj.perfil
        else:
            # ⛔ BLOQUEIO: Se não estiver cadastrado no banco local, NÃO ENTRA!
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"O usuário '{user['username']}' é válido, mas não possui autorização de acesso neste sistema. Solicite o cadastro ao Administrador do Reserva UTI."
            )

        # Sincronizar dados do AD para a tabela local se o perfil existir
        if perfil_obj:
            display_name = user.get("displayName", [""])
            if isinstance(display_name, list) and display_name:
                display_name = display_name[0]
            elif not display_name:
                display_name = user.get("cn", [""])[0] if user.get("cn") else user["username"]
                
            department = user.get("department", [""])
            if isinstance(department, list) and department:
                department = department[0]
            elif not department:
                mock_departments = {
                    "admin": "USID / Tecnologia",
                    "uti": "Unidade de Terapia Intensiva",
                    "nir": "Núcleo Interno de Regulação",
                    "cob": "Centro Obstétrico",
                    "bloco": "Bloco Cirúrgico",
                    "comum": "Enfermarias"
                }
                department = mock_departments.get(user["username"].strip().lower(), "Não Informado")

            mail = user.get("mail", [""])
            if isinstance(mail, list) and mail:
                mail = mail[0]
            elif not mail:
                upn = user.get("userPrincipalName", [""])
                if isinstance(upn, list) and upn:
                    mail = upn[0]
                else:
                    mail = f"{user['username']}@mock.com"

            updated = False
            if display_name and perfil_obj.nome_completo != display_name:
                perfil_obj.nome_completo = display_name
                updated = True
            if department and perfil_obj.lotacao != department:
                perfil_obj.lotacao = department
                updated = True
            if mail and perfil_obj.email != mail:
                perfil_obj.email = mail
                updated = True
            if updated:
                await db.commit()

    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"An unexpected error occurred: {e}")

    access_token_expires = timedelta(days=7) if remember_me else timedelta(hours=JWT_EXP_HOURS)
    access_token = auth_handler.create_access_token(
        data=user,
        expires_delta=access_token_expires
    )



    if remember_me:

        refresh_token = await auth_handler.create_refresh_token(user_id=user["username"], groups=user["groups"], db=db)

        response.set_cookie(

            key="refresh_token",

            value=refresh_token,

            httponly=True,

            samesite="lax",

            secure=os.getenv("ENV", "production").lower() == "production",

            max_age=REFRESH_TOKEN_EXP_DAYS * 24 * 60 * 60 # Convert days to seconds

        )

    client_ip = request.headers.get("x-forwarded-for") or (request.client.host if request.client else "desconhecido")
    if client_ip and "," in client_ip:
        client_ip = client_ip.split(",")[0].strip()

    from utils.audit_helper import registrar_auditoria
    from models.audit_log import CategoriaAuditoria
    await registrar_auditoria(
        session=db,
        categoria=CategoriaAuditoria.SEGURANCA,
        acao="LOGIN_SUCESSO",
        usuario_id=user["username"],
        ip_origem=client_ip,
        detalhes=f"Usuário {user['username']} efetuou login com perfil {user.get('perfil')}"
    )

    auth_handler.register_user_activity(user["username"])

    return {"access_token": access_token, "token_type": "bearer"}



@router.post("/token/refresh")

async def refresh_token(request: Request, response: Response, db: AsyncSession = Depends(get_app_db_session)):

    """

    Refreshes the access token using a valid refresh token from an HttpOnly cookie.

    """

    refresh_token = request.cookies.get("refresh_token")

    if not refresh_token:

        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token not found")



    token_obj = await auth_handler.verify_refresh_token(refresh_token, db)

    # Re-fetch full user data to ensure the new token has all AD attributes
    try:
        user_full_info = await run_in_threadpool(auth_handler.authenticate_user, token_obj.user_id, None)
        
        # Garantir que o perfil seja atualizado no refresh também
        stmt = select(UsuarioPerfil).where(UsuarioPerfil.username == user_full_info["username"])
        result = await db.execute(stmt)
        perfil_obj = result.scalar_one_or_none()
        if user_full_info["username"] in ["admin", "daniel.turmina"]:
            user_full_info["perfil"] = "Administrador"
        else:
            user_full_info["perfil"] = perfil_obj.perfil if perfil_obj else "Comum"

        # Sincronizar dados do AD para a tabela local se o perfil existir no refresh também
        if perfil_obj:
            display_name = user_full_info.get("displayName", [""])
            if isinstance(display_name, list) and display_name:
                display_name = display_name[0]
            elif not display_name:
                display_name = user_full_info.get("cn", [""])[0] if user_full_info.get("cn") else user_full_info["username"]
                
            department = user_full_info.get("department", [""])
            if isinstance(department, list) and department:
                department = department[0]
            elif not department:
                mock_departments = {
                    "admin": "USID / Tecnologia",
                    "uti": "Unidade de Terapia Intensiva",
                    "nir": "Núcleo Interno de Regulação",
                    "cob": "Centro Obstétrico",
                    "bloco": "Bloco Cirúrgico",
                    "comum": "Enfermarias"
                }
                department = mock_departments.get(user_full_info["username"].strip().lower(), "Não Informado")

            mail = user_full_info.get("mail", [""])
            if isinstance(mail, list) and mail:
                mail = mail[0]
            elif not mail:
                upn = user_full_info.get("userPrincipalName", [""])
                if isinstance(upn, list) and upn:
                    mail = upn[0]
                else:
                    mail = f"{user_full_info['username']}@mock.com"

            updated = False
            if display_name and perfil_obj.nome_completo != display_name:
                perfil_obj.nome_completo = display_name
                updated = True
            if department and perfil_obj.lotacao != department:
                perfil_obj.lotacao = department
                updated = True
            if mail and perfil_obj.email != mail:
                perfil_obj.email = mail
                updated = True
            if updated:
                await db.commit()

    except HTTPException as e:
        # Handle cases where the user might not exist in AD anymore
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Failed to re-authenticate user: {e.detail}")

    # Invalidate the old refresh token (optional: implement rotation for better security)
    await auth_handler.invalidate_refresh_token(refresh_token, db)

    # Create a new access token (short-lived)
    new_access_token = auth_handler.create_access_token(
        data=user_full_info,
        expires_delta=timedelta(minutes=15)
    )



    # Create a new refresh token and set it as a new HttpOnly cookie

    new_refresh_token = await auth_handler.create_refresh_token(
        user_id=user_full_info["username"], 
        groups=user_full_info.get("groups", []), 
        db=db
    )

    response.set_cookie(

        key="refresh_token",

        value=new_refresh_token,

        httponly=True,

        samesite="lax",

        secure=os.getenv("ENV", "production").lower() == "production",

        max_age=REFRESH_TOKEN_EXP_DAYS * 24 * 60 * 60

    )



    return {"access_token": new_access_token, "token_type": "bearer"}



@router.post("/logout")

async def logout(response: Response, request: Request, db: AsyncSession = Depends(get_app_db_session)):

    """

    Logs out the user by invalidating the refresh token and clearing the HttpOnly cookie.

    """

    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        bearer_token = auth_header[7:].strip()
        username_from_jwt = auth_handler.extract_username_from_token(bearer_token)
        if username_from_jwt:
            auth_handler.remove_user_activity(username_from_jwt)

    refresh_token = request.cookies.get("refresh_token")

    if refresh_token:
        from models.refresh_token import RefreshToken
        stmt = select(RefreshToken.user_id).where(RefreshToken.token == refresh_token)
        res = await db.execute(stmt)
        user_id_from_cookie = res.scalar_one_or_none()
        if user_id_from_cookie:
            auth_handler.remove_user_activity(user_id_from_cookie)

        await auth_handler.invalidate_refresh_token(refresh_token, db)

    

    response.delete_cookie(key="refresh_token", httponly=True, samesite="lax", secure=True)

    return {"message": "Logged out successfully"}



@router.get("/users/me")

async def read_users_me(current_user: dict = Depends(auth_handler.decode_token)):

    """

    Returns the current user's information.

    """

    return current_user


