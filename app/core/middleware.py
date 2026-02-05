import time
import logging
import uuid
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from .context import set_current_user
from .metrics import metrics

logger = logging.getLogger("gahenax.audit")

# SEC-05: In-memory Rate Limiting (Simplificado para Piloto)
rate_limit_store = {} # {ip: {timestamp: count}}
RATE_LIMIT_MAX = 100 # peticiones
RATE_LIMIT_WINDOW = 60 # segundos

class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host
        now = time.time()
        
        # Limpiar registros antiguos (heurístico simple)
        if client_ip not in rate_limit_store:
            rate_limit_store[client_ip] = {"start": now, "count": 0}
        
        record = rate_limit_store[client_ip]
        if now - record["start"] > RATE_LIMIT_WINDOW:
            record["start"] = now
            record["count"] = 0
            
        record["count"] += 1
        
        if record["count"] > RATE_LIMIT_MAX:
             return Response(content="Rate limit exceeded", status_code=429)
             
        return await call_next(request)

class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        user_name = request.headers.get("X-User-Name", "Sistema")
        set_current_user(user_name)
        
        request_id = getattr(request.state, "request_id", "unknown")
        start_time = time.time()
        
        response = await call_next(request)
        
        process_time = time.time() - start_time
        metrics.log_request(response.status_code, process_time)
        
        if request.url.path.startswith("/api"):
            logger.info(f"AUDIT: {user_name} | {request.method} {request.url.path} | ID: {request_id} | Status: {response.status_code} | Time: {process_time:.4f}s")
        
        return response
