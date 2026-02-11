from fastapi import FastAPI, Header, Request, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional
import uvicorn
import json
import time
from src.AppLogger import AppLogger


class ApiEndpoint():
    def __init__(self, callback):
        super().__init__()
        self._callback = callback
        self._log = AppLogger(module_name="ApiEndpoint", class_name=self.__class__.__name__)
        self._log.info("API Endpoint initialized")

    def post_endpoints(self, app: FastAPI):
        @app.post("/pub")
        async def owntracks_endpoint(request: Request, x_limit_u: str = Header(None), x_limit_d: str = Header(None)):
            start_time = time.time()
            
            # Extract headers
            x_limit_u = request.headers.get('x-limit-u')
            x_limit_d = request.headers.get('x-limit-d')
            
            self._log.log_http_request(
                method="POST",
                url="/pub",
                headers={"x-limit-u": x_limit_u, "x-limit-d": x_limit_d},
                level="DEBUG"
            )
            
            try:
                # Parse request body
                raw_body = await request.body()
                self._log.debug(f"Received body from user={x_limit_u}, device={x_limit_d}")
                
                # Parse JSON
                try:
                    data = json.loads(raw_body)
                except json.JSONDecodeError as e:
                    self._log.error(f"JSON decode error: {e}")
                    return JSONResponse(
                        status_code=400,
                        content={
                            "error_code": 400,
                            "message": "Invalid JSON format",
                        },
                    )
                
                # Call the callback handler
                state, msg = self._callback(user=x_limit_u, device=x_limit_d, data=data)
                
                response_time = time.time() - start_time
                
                if not state:
                    self._log.log_http_response(
                        status_code=500,
                        response_time=response_time,
                        body=msg,
                        level="ERROR"
                    )
                    return JSONResponse(
                        status_code=500,
                        content={
                            "error_code": 500,
                            "message": msg,
                        },
                    )
                else:
                    self._log.log_http_response(
                        status_code=200,
                        response_time=response_time,
                        level="DEBUG"
                    )
                    return msg
                    
            except Exception as e:
                response_time = time.time() - start_time
                self._log.log_http_error(error=e, url="/pub")
                self._log.log_http_response(
                    status_code=500,
                    response_time=response_time,
                    level="ERROR"
                )
                return JSONResponse(
                    status_code=500,
                    content={
                        "error_code": 500,
                        "message": str(e),
                    },
                )

def startHTTPServer(host: str = '0.0.0.0', port: int = 8083, callback = None):
    """Start the FastAPI server with OwnTracks endpoints
    
    Args:
        host: Host address to bind to
        port: Port number to listen on
        callback: Callback function to handle incoming messages
    
    Returns:
        FastAPI app instance
    """
    log = AppLogger(module_name="ApiEndpoint", class_name="startHTTPServer")
    log.info(f"Starting HTTP server on {host}:{port}")
    
    app = FastAPI(title="OwnTracks Gateway API", version="0.01")
    _apiEndpoint = ApiEndpoint(callback)
    _apiEndpoint.post_endpoints(app)
    
    log.info("API endpoints registered")
    uvicorn.run(app, host=host, port=port, log_level="warning")
    
    return app