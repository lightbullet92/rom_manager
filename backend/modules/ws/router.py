from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.core.ws_manager import ws_manager
from backend.modules.auth.dependencies import SESSION_COOKIE_NAME
from backend.modules.auth.security import decode_session_token

router = APIRouter(tags=["WebSocket"])

@router.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    token = websocket.cookies.get(SESSION_COOKIE_NAME)
    user = decode_session_token(token) if token else None
    if not user:
        await websocket.close(code=4401)
        return

    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
