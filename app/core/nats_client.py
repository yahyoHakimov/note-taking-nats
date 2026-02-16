import nats
from nats.aio.client import Client
import asyncio
import json
from typing import Callable, Dict, Any
import logging

logger = logging.getLogger(__name__)

class NATSClient:
    """
    Centralized NATS client for pub/sub messaging
    Singleton pattern - one connection for entire app
    """
    
    def __init__(self):
        self.nc: Client = None
        self.handlers: Dict[str, Callable] = {}
    
    async def connect(self, servers: list = ["nats://localhost:4222"]):
        """Connect to NATS server"""
        try:
            self.nc = await nats.connect(servers=servers)
            logger.info(f"Connected to NATS: {servers}")
        except Exception as e:
            logger.error(f"Failed to connect to NATS: {e}")
            raise
    
    async def disconnect(self):
        """Disconnect from NATS"""
        if self.nc:
            await self.nc.close()
            logger.info("Disconnected from NATS")
    
    async def publish(self, subject: str, data: dict):
        """
        Publish message to subject
        
        Args:
            subject: NATS subject (e.g., "events.note.created")
            data: Dictionary to send as JSON
        """
        try:
            message = json.dumps(data).encode()
            await self.nc.publish(subject, message)
            logger.debug(f"Published to {subject}: {data}")
        except Exception as e:
            logger.error(f"Failed to publish to {subject}: {e}")
    
    async def request(self, subject: str, data: dict, timeout: float = 2.0) -> dict:
        """
        Request-reply pattern (synchronous communication)
        
        Args:
            subject: NATS subject
            data: Request data
            timeout: Timeout in seconds
            
        Returns:
            Response data as dict
        """
        try:
            message = json.dumps(data).encode()
            response = await self.nc.request(subject, message, timeout=timeout)
            return json.loads(response.data.decode())
        except asyncio.TimeoutError:
            logger.error(f"Request to {subject} timed out")
            raise
        except Exception as e:
            logger.error(f"Request to {subject} failed: {e}")
            raise
    
    async def subscribe(self, subject: str, handler: Callable):
        """
        Subscribe to subject with handler function
        
        Args:
            subject: NATS subject to listen to
            handler: Async function to handle messages
        """
        async def message_handler(msg):
            try:
                data = json.loads(msg.data.decode())
                logger.debug(f"Received on {subject}: {data}")
                
                # Call handler
                result = await handler(data)
                
                # If request-reply, send response
                if msg.reply:
                    response = json.dumps(result).encode()
                    await self.nc.publish(msg.reply, response)
                    
            except Exception as e:
                logger.error(f"Error handling message on {subject}: {e}")
                
                # Send error response if request-reply
                if msg.reply:
                    error = {"error": str(e)}
                    await self.nc.publish(msg.reply, json.dumps(error).encode())
        
        await self.nc.subscribe(subject, cb=message_handler)
        self.handlers[subject] = handler
        logger.info(f"Subscribed to {subject}")

# Global instance
nats_client = NATSClient()