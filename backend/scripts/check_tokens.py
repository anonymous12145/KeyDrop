from datetime import datetime, timedelta, timezone

import jwt

from app.config import JWT_SECRET
from app.security import create_access_token, decode_access_token

now = datetime.now(timezone.utc)
future = now + timedelta(minutes=5)
claims = {"sub": "1", "role": "user"}

good = create_access_token(1, "user")
bad_tokens = {
    "expired": jwt.encode({**claims, "exp": now - timedelta(minutes=1)}, JWT_SECRET, algorithm="HS256"),
    "no exp": jwt.encode(claims, JWT_SECRET, algorithm="HS256"),
    "wrong algorithm (HS512)": jwt.encode({**claims, "exp": future}, JWT_SECRET, algorithm="HS512"),
    "wrong secret": jwt.encode({**claims, "exp": future}, "not-the-real-secret-key-0123456789", algorithm="HS256"),
    "tampered payload": good.split(".")[0] + "." + jwt.encode({**claims, "role": "admin", "exp": future}, "x" * 32, algorithm="HS256").split(".")[1] + "." + good.split(".")[2],
}

print("good token accepted:", decode_access_token(good)["sub"] == "1")
for label, token in bad_tokens.items():
    try:
        decode_access_token(token)
        print(f"{label}: ACCEPTED (this is a bug)")
    except jwt.PyJWTError as e:
        print(f"{label}: rejected ({type(e).__name__})")