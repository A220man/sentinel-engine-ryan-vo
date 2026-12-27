from fastapi import Request, Response, Depends, HTTPException, status
from fastapi.security import OAuth2AuthorizationCodeBearer
from jose import jwt, JWTError
from typing import Optional, Dict, Any
import time
import os
import hashlib
import base64
import secrets

# OIDC configuration - these would typically come from settings
# Keycloak configuration
KEYCLOAK_URL: str = os.environ.get("KEYCLOAK_URL", "http://localhost:8080")
KEYCLOAK_REALM: str = os.environ.get("KEYCLOAK_REALM", "sentinel")
KEYCLOAK_CLIENT_ID: str = os.environ.get("KEYCLOAK_CLIENT_ID", "sentinel-frontend")
KEYCLOAK_CLIENT_SECRET: str = os.environ.get("KEYCLOAK_CLIENT_SECRET", "")
OIDC_ISSUER: str = os.environ.get("OIDC_ISSUER", f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}")
OIDC_AUDIENCE: str = os.environ.get("OIDC_AUDIENCE", "sentinel-api")

# Cookie settings for session
AUTH_COOKIE_NAME: str = "sentinel_session"
AUTH_COOKIE_NAME_STATE: str = "auth_state"
AUTH_COOKIE_MAX_AGE: int = 86400  # 24 hours
AUTH_COOKIE_SAMESITE: str = "lax"
AUTH_COOKIE_SECURE: bool = False  # Set True in production with HTTPS

# In-memory PKCE code verifier store (keyed by state)
# In production, replace with Redis or database with TTL cleanup
_pkce_verifiers: Dict[str, str] = {}


def _b64url_encode(data: bytes) -> str:
    """Base64url encode without padding."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _generate_pkce() -> tuple[str, str]:
    """Generate PKCE code verifier and challenge.
    
    Returns (code_verifier, code_challenge).
    code_verifier: high-entropy random string (43-128 characters)
    code_challenge: S256 hash of verifier, base64url encoded
    """
    import hashlib
    import base64
    
    # code_verifier: 32 bytes random, base64url encoded = 43 chars (without padding)
    code_verifier = _b64url_encode(secrets.token_bytes(32))
    
    # Validate code verifier length per PKCE spec (RFC 7636): 43-128 characters
    # 32 bytes base64url = 43 chars, which is the minimum recommended length
    code_verifier_len = len(code_verifier)
    if code_verifier_len < 43 or code_verifier_len > 128:
        raise ValueError(
            f"PKCE code verifier length ({code_verifier_len}) "
            f"is outside the allowed range [43, 128]"
        )
    
    # code_challenge: S256 = base64url(SHA256(code_verifier))
    code_challenge = _b64url_encode(hashlib.sha256(code_verifier.encode("ascii")).digest())
    
    return code_verifier, code_challenge


def _store_pkce_verifier(state: str, code_verifier: str) -> None:
    """Store the PKCE code verifier keyed by state."""
    _pkce_verifiers[state] = code_verifier


def _retrieve_pkce_verifier(state: str) -> Optional[str]:
    """Retrieve and remove the PKCE code verifier keyed by state."""
    return _pkce_verifiers.pop(state, None)


def _get_keycloak_jwks_url() -> str:
    """Get the JWKS URL from Keycloak."""
    return f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/certificates"


def _verify_oauth2_token(
    token: str,
    expected_audience: str = OIDC_AUDIENCE,
) -> Dict[str, Any]:
    """Verify an OAuth2/JWT token from Keycloak."""
    try:
        # Get the token payload, verify signature using Keycloak's JWKS
        # In production, we'd fetch and cache the JWKS
        payload = jwt.decode(
            token,
            options={"verify_signature": False},  # TODO: enable with JWKS
            audience=expected_audience,
        )
        return payload
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication credentials: {str(e)}",
        )


class UserInfo:
    """Represents authenticated user info from OIDC."""
    def __init__(self, payload: Dict[str, Any]):
        self.sub: str = payload.get("sub", "")  # Keycloak user ID
        self.email: str = payload.get("email", "")
        self.name: str = payload.get("name", "")
        self.role: str = payload.get("role", "viewer")  # Default to viewer
        self.realms: list = payload.get("realm_access", {}).get("roles", [])
        self.resource_access: dict = payload.get("resource_access", {})

    @property
    def is_authenticated(self) -> bool:
        return bool(self.sub)

    @property
    def is_viewer(self) -> bool:
        return self.role == "viewer" or "viewer" in self.realms

    @property
    def is_operator(self) -> bool:
        return self.role == "operator" or "operator" in self.realms

    @property
    def is_admin(self) -> bool:
        return self.role == "admin" or "admin" in self.realms


def get_token_from_cookie(request: Request) -> Optional[str]:
    """Extract the auth token from the HttpOnly cookie."""
    cookie_val = request.cookies.get(AUTH_COOKIE_NAME)
    if not cookie_val:
        return None
    return cookie_val


def get_token_from_header(authorization: str = ...) -> Optional[str]:
    """Extract the auth token from the Authorization header."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    return authorization[7:]


async def get_current_user(
    request: Request,
    token: str = Depends(get_token_from_header),
) -> UserInfo:
    """Dependency that validates the OIDC token and returns user info."""
    # Try cookie first, then header
    if not token:
        token = get_token_from_cookie(request)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    payload = _verify_oauth2_token(token)
    user = UserInfo(payload)

    if not user.is_authenticated:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    return user


async def get_optional_current_user(
    request: Request,
    token: str = Depends(get_token_from_header),
) -> Optional[UserInfo]:
    """Optional auth dependency - returns None if not authenticated."""
    if not token:
        token = get_token_from_cookie(request)

    if not token:
        return None

    try:
        payload = _verify_oauth2_token(token)
        return UserInfo(payload)
    except HTTPException:
        return None


# Role-based dependencies
def require_role(
    allowed_roles: list[str] = ["viewer", "operator", "admin"]
):
    """Create a dependency that requires specific roles."""
    async def dependency(
        current_user: UserInfo = Depends(get_current_user),
    ) -> UserInfo:
        if not any(
            getattr(current_user, f"is_{role}")
            for role in allowed_roles
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {allowed_roles}",
            )
        return current_user
    return dependency


require_viewer = require_role(["viewer", "operator", "admin"])
require_operator = require_role(["operator", "admin"])
require_admin = require_role(["admin"])
