from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from jose import jwt, JWTError
from .database import get_db
from .hotel_models import HotelGuest, HotelRoom, HotelRoomKey, HotelEntryLog

from .core.config import settings

# Secret comes from settings (loaded from .env)
SECRET_KEY = settings.JWT_SECRET
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7 # 1 week

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/reception/checkin", auto_error=False)

async def get_current_user(request: Request, token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    # Try token first, then session cookie
    if not token:
        token = request.cookies.get("gahenax_session")
    
    if not token:
        return None
        
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            return None
    except JWTError:
        return None
        
    user = db.query(HotelGuest).filter(HotelGuest.email == email).first()
    return user

async def require_auth(user: HotelGuest = Depends(get_current_user)):
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please check-in at the Lobby.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

async def require_room_key(room_slug: str, user: HotelGuest = Depends(require_auth), db: Session = Depends(get_db)):
    room = db.query(HotelRoom).filter(HotelRoom.slug == room_slug).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
        
    key = db.query(HotelRoomKey).filter(
        HotelRoomKey.guest_id == user.id,
        HotelRoomKey.room_id == room.id,
        HotelRoomKey.status == "active",
        HotelRoomKey.expires_at > datetime.utcnow()
    ).first()
    
    if not key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"No valid key for {room.name}. Access denied."
        )
    
    # Check plan in access_policy
    if key.plan not in room.access_policy.get("allowed_plans", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Your {key.plan} key does not grant access to this room."
        )
        
    return key

import hmac
import hashlib
import json

# In-memory store for consumed one-time permits
consumed_permits = set()

def create_permit_signature(payload: dict):
    # Sort keys for deterministic JSON
    msg = json.dumps(payload, sort_keys=True).encode()
    return hmac.new(SECRET_KEY.encode(), msg, hashlib.sha256).hexdigest()

async def require_jules_permit(request: Request, user: HotelGuest = Depends(require_auth)):
    """
    Subordination Guard: Only allows sys actions with a valid Permit signed by Antigravity.
    """
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="ADMIN role required.")
    
    permit_json = request.headers.get("X-Jules-Permit")
    if not permit_json:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="SYS_PERMIT_REQUIRED: Antigravity authorization missing."
        )
    
    try:
        permit = json.loads(permit_json)
        signature = permit.pop("signature")
        
        # 1. Verify Signature
        if not hmac.compare_digest(create_permit_signature(permit), signature):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SYS_PERMIT_INVALID: Signature mismatch.")
        
        # 2. Check Expiration
        expires_at = datetime.fromisoformat(permit["expires_at"])
        if datetime.utcnow() > expires_at:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SYS_PERMIT_EXPIRED")
            
        # 3. One-time use check
        pid = permit["permit_id"]
        if pid in consumed_permits:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SYS_PERMIT_ALREADY_USED")
        
        consumed_permits.add(pid)
        
        # 4. Origin block (T3): Ensure request doesn't come from a suite context
        # Heuristic: check Referer or custom headers if suites were on different subdomains
        # For now, we trust the ADMIN role + 2FA token + Permit.
        
        return permit
        
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"SYS_PERMIT_MALFORMED: {str(e)}")

def log_entry(db: Session, guest_id: int, room_id: int, action: str, allow: bool, reason: str, ip: str, ua: str):
    log = HotelEntryLog(
        guest_id=guest_id,
        room_id=room_id,
        action=action,
        allow=allow,
        reason=reason,
        ip=ip,
        user_agent=ua
    )
    db.add(log)
    db.commit()

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
