import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
from django.core.asgi import get_asgi_application
http = get_asgi_application()
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.urls import path
from game.consumers import PlayerSocket
application = ProtocolTypeRouter({'http':http,'websocket':AllowedHostsOriginValidator(URLRouter([path('ws/player/',PlayerSocket.as_asgi())]))})
