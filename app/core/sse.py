import asyncio
import json
import logging
from typing import AsyncGenerator, Dict, Set, Optional, Any
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class SSEEvent(BaseModel):
    event_type: str  # location_match, payment_confirmed, order_delivered, order_accepted
    target_role: str  # user or driver
    target_id: int    # user_id or driver_id
    payload: Dict[str, Any]


class SSEManager:
    """
    Server-Sent Events Broadcast Hub for real-time notification dispatch to users and drivers.
    """

    def __init__(self):
        # Map (role, target_id) -> set of asyncio.Queue
        self._connections: Dict[str, Set[asyncio.Queue]] = {}

    def _get_key(self, role: str, target_id: int) -> str:
        return f"{role}:{target_id}"

    async def subscribe(self, role: str, target_id: int) -> AsyncGenerator[str, None]:
        """Subscribe a user or driver connection to their private SSE stream."""
        key = self._get_key(role, target_id)
        queue: asyncio.Queue = asyncio.Queue()
        
        if key not in self._connections:
            self._connections[key] = set()
        self._connections[key].add(queue)
        
        logger.info(f"SSE client connected: {key}")
        
        try:
            # Send initial ping event
            yield f"event: ping\ndata: {json.dumps({'status': 'connected'})}\n\n"
            
            while True:
                data = await queue.get()
                yield data
        except asyncio.CancelledError:
            logger.info(f"SSE client disconnected: {key}")
        finally:
            if key in self._connections:
                self._connections[key].discard(queue)
                if not self._connections[key]:
                    del self._connections[key]

    async def broadcast_event(self, event: SSEEvent):
        """Broadcast event to target user or driver."""
        key = self._get_key(event.target_role, event.target_id)
        if key in self._connections:
            formatted_msg = (
                f"event: {event.event_type}\n"
                f"data: {json.dumps(event.payload)}\n\n"
            )
            for queue in self._connections[key]:
                await queue.put(formatted_msg)
            logger.info(f"Broadcast SSE event '{event.event_type}' to {key}")


sse_manager = SSEManager()
