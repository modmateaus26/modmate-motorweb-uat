"""Google ID token verification via Google's maintained authentication library.
Call from a CSRF-protected login endpoint; never accept a client-supplied account ID.
"""
import os

def google_account(token, expected_nonce, *, verifier=None):
    client_id=os.getenv("GOOGLE_CLIENT_ID")
    if not client_id or not expected_nonce or not isinstance(token,str) or len(token)>16384:
        raise PermissionError("Login unavailable or invalid")
    if verifier is None:
        from google.oauth2 import id_token
        from google.auth.transport.requests import Request
        verifier=lambda value,audience:id_token.verify_oauth2_token(value,Request(),audience)
    claims=verifier(token,client_id)
    if (claims.get("iss") not in ("accounts.google.com","https://accounts.google.com")
        or claims.get("aud")!=client_id or claims.get("nonce")!=expected_nonce
        or claims.get("email_verified") is not True or not isinstance(claims.get("sub"),str)
        or not claims["sub"]):
        raise PermissionError("Invalid Google identity")
    return "google:"+claims["sub"]
