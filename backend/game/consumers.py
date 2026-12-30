from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from rest_framework_simplejwt.authentication import JWTAuthentication
import asyncio, time
@database_sync_to_async
def authenticate(token):
    auth=JWTAuthentication()
    validated=auth.get_validated_token(token)
    return auth.get_user(validated).pk,max(0.0,min(60.0,float(validated['exp'])-time.time()))
class PlayerSocket(AsyncJsonWebsocketConsumer):
    user_id=None
    group=None
    async def connect(self):
        await self.accept()
        self.deadline=asyncio.create_task(self.expire(10))
    async def expire(self,seconds):
        await asyncio.sleep(seconds)
        await self.close(code=4401)
    async def receive_json(self,content,**kwargs):
        if self.user_id is not None or not isinstance(content,dict) or content.get('type')!='auth':
            await self.close(code=4400); return
        try:
            self.user_id,remaining=await authenticate(content.get('token',''))
            if remaining<=0:
                self.user_id=None
                await self.close(code=4401); return
        except Exception:
            await self.close(code=4401); return
        self.deadline.cancel()
        self.deadline=asyncio.create_task(self.expire(remaining))
        self.group=f'player.{self.user_id}'
        await self.channel_layer.group_add(self.group,self.channel_name)
        await self.send_json({'event':'authenticated','session_seconds':remaining})
    async def player_event(self,event):
        if self.user_id is not None: await self.send_json(event['payload'])
    async def disconnect(self,code):
        if hasattr(self,'deadline'): self.deadline.cancel()
        if self.group: await self.channel_layer.group_discard(self.group,self.channel_name)
