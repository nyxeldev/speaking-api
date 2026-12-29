from fastapi import APIRouter, Depends, HTTPException, Request

from app.config import RATE_LIMIT_LOGIN
from app.dependencies.auth import get_current_user, require_role
from app.limiter import limiter
from app.models.schemas import AdminLogin, AdminUpdate
from app.services.auth import authenticate_user, update_admin_credentials

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/admin-login")
@limiter.limit(RATE_LIMIT_LOGIN)
async def admin_login(request: Request, admin: AdminLogin):
    user_data = authenticate_user(admin.username, admin.password)
    if not user_data or user_data["role"] != "admin":
        raise HTTPException(status_code=401, detail="Invalid admin credentials")
    return {"access_token": user_data["token"], "token_type": "bearer"}


@router.put("/admin/update", dependencies=[Depends(require_role("admin"))])
async def update_admin(admin_update: AdminUpdate, current_user: dict = Depends(get_current_user)):
    success = update_admin_credentials(current_user["id"], admin_update.username, admin_update.password)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to update credentials (username may already be taken)")
    return {"message": "Admin credentials updated successfully"}
