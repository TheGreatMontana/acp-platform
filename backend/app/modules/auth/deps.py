"""Server-side authentication, MFA check, deny-by-default RBAC, and in-memory rate limiter."""
import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import timezone

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.security import hash_session_token, utc_now
from app.db.models import Permission, Role, RolePermission, User, UserRole, UserSession
from app.db.session import get_db
from app.modules.audit.service import record_audit, record_security_event


@dataclass
class AuthContext:
    user: User
    organization_id: str
    roles: set[str]
    permissions: set[str]
    mfa_verified: bool
    session_id: str


class RateLimiter:
    def __init__(self):
        self._buckets: dict[str, list[float]] = defaultdict(list)

    def check(self, key: str, limit: int, window_seconds: int) -> bool:
        now = time.monotonic()
        cutoff = now - window_seconds
        entries = [t for t in self._buckets[key] if t > cutoff]
        if len(entries) >= limit:
            self._buckets[key] = entries
            return False
        entries.append(now)
        self._buckets[key] = entries
        return True

    def reset(self):
        self._buckets.clear()


rate_limiter = RateLimiter()


def _extract_token(
    uacp_session: str | None = Cookie(default=None),
    authorization: str | None = Header(default=None),
) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    if uacp_session:
        return uacp_session
    return None


def get_current_auth(
    request: Request,
    db: Session = Depends(get_db),
    uacp_session: str | None = Cookie(default=None),
    authorization: str | None = Header(default=None),
) -> AuthContext:
    raw_token = _extract_token(uacp_session, authorization)
    if not raw_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")

    token_h = hash_session_token(raw_token)
    sess = (
        db.query(UserSession)
        .filter(UserSession.token_hash == token_h, UserSession.revoked_at.is_(None))
        .first()
    )
    now = utc_now()
    if not sess:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or revoked session.")

    exp = sess.expires_at if sess.expires_at.tzinfo else sess.expires_at.replace(tzinfo=timezone.utc)
    if exp <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired.")

    user = db.query(User).filter(User.id == sess.user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive or not found.")

    role_rows = (
        db.query(Role)
        .join(UserRole, UserRole.role_id == Role.id)
        .filter(UserRole.user_id == user.id)
        .all()
    )
    role_codes = {r.code for r in role_rows}
    needs_mfa = any(r.requires_mfa for r in role_rows) or user.mfa_enabled
    if needs_mfa and not sess.mfa_verified:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="MFA verification required.")

    perm_rows = (
        db.query(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(Role, Role.id == RolePermission.role_id)
        .join(UserRole, UserRole.role_id == Role.id)
        .filter(UserRole.user_id == user.id)
        .all()
    )
    perms = {p[0] for p in perm_rows}

    return AuthContext(
        user=user,
        organization_id=user.organization_id,
        roles=role_codes,
        permissions=perms,
        mfa_verified=sess.mfa_verified,
        session_id=sess.id,
    )


def require_permission(permission_code: str):
    def _guard(
        request: Request,
        auth: AuthContext = Depends(get_current_auth),
        db: Session = Depends(get_db),
    ) -> AuthContext:
        if permission_code not in auth.permissions:
            record_audit(
                db,
                organization_id=auth.organization_id,
                actor_user_id=auth.user.id,
                actor_role=",".join(sorted(auth.roles)) or "none",
                action=f"denied:{permission_code}",
                object_type="endpoint",
                object_id=request.url.path,
                outcome="deny",
                client_ip=request.client.host if request.client else None,
            )
            record_security_event(
                db,
                organization_id=auth.organization_id,
                severity="warning",
                event_type="rbac_denied",
                actor_user_id=auth.user.id,
                summary=f"Denied {permission_code} on {request.url.path}",
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this action.",
            )
        return auth

    return _guard
