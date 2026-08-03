from fastapi import APIRouter, Query, HTTPException, status
from fastapi.responses import StreamingResponse

from app.core.sse import sse_manager

router = APIRouter(prefix="/sse", tags=["Realtime Notifications (SSE)"])


@router.get("/events")
async def sse_event_stream(
    role: str = Query(..., description="Role: 'user' or 'driver'"),
    id: int = Query(..., description="User ID or Driver ID")
):
    """
    Server-Sent Events Endpoint.
    Streams real-time event notifications (location matches, payment confirmation, order delivery).
    """
    if role not in ["user", "driver"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Role must be either 'user' or 'driver'."
        )

    return StreamingResponse(
        sse_manager.subscribe(role=role, target_id=id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
