import json
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer
from .engine import IverilogDriver


class SimConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.driver = None
        await self.accept()
        await self.send(text_data=json.dumps({'type': 'status', 'payload': 'connected'}))

    async def disconnect(self, code):
        if self.driver:
            await self.driver.stop()

    async def send_sample(self, data):
        """Helper to send sample data asynchronously"""
        await self.send(text_data=json.dumps({'type': 'sample', 'payload': data}))

    async def receive(self, text_data):
        try:
            msg = json.loads(text_data)
            action = msg.get('action')
            
            if action == 'start':
                # Create driver with async-safe callback
                loop = asyncio.get_event_loop()
                self.driver = IverilogDriver(
                    lambda d: asyncio.run_coroutine_threadsafe(self.send_sample(d), loop)
                )
                asyncio.create_task(self.driver.start())
                await self.send(text_data=json.dumps({'type': 'status', 'payload': 'running'}))
            elif action == 'inject':
                if self.driver:
                    await self.driver.icap_write(
                        int(msg.get('frame', 123)), 
                        int(msg.get('value', 'deadbeef'), 16)
                    )
            elif action == 'heal':
                if self.driver:
                    await self.driver.heal()
            elif action == 'stop':
                if self.driver:
                    await self.driver.stop()
                await self.send(text_data=json.dumps({'type': 'status', 'payload': 'stopped'}))
        except Exception as e:
            await self.send(text_data=json.dumps({'type': 'error', 'payload': str(e)}))