from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView,TokenRefreshView
from . import views as v
urlpatterns=[path('health/',v.health),path('auth/register/',v.register),path('auth/login/',TokenObtainPairView.as_view()),path('auth/refresh/',TokenRefreshView.as_view()),path('me/',v.me),path('wallet/',v.wallet),path('wallet/daily/',v.reward),path('friends/',v.friend_list),path('friends/<int:pk>/accept/',v.accept),path('block/',v.block),path('messages/',v.messages),path('rooms/',v.rooms),path('rooms/<int:pk>/join/',v.join),path('rooms/<int:pk>/matches/',v.matches)]

from . import realtime as r
urlpatterns += [path("players/search/",r.search),path("signals/",r.send_signal),path("signals/respond/",r.respond)]

from . import online_match as om
urlpatterns += [path('rooms/<int:pk>/board/',om.board),path('rooms/<int:pk>/board/ready/',om.ready),path('rooms/<int:pk>/board/shoot/',om.shoot)]

# V0.10 voice pilot
from . import voice as voice_pilot
urlpatterns += [path("voice/",voice_pilot.voice),path("voice/demo/",voice_pilot.page)]

# V0.11 demo shop
from . import demo_shop
urlpatterns += [path('shop/catalog/', demo_shop.catalog), path('shop/purchases/', demo_shop.purchases), path('shop/demo/', demo_shop.page)]

# V0.13 advanced multiplayer
from . import matchmaking
urlpatterns += [path('matchmaking/', matchmaking.quick), path('matchmaking/leaderboard/', matchmaking.leaderboard)]

from . import avatars as avatar_views
urlpatterns += [path("avatars/",avatar_views.catalog),path("avatars/me/",avatar_views.select_avatar)]

from . import player_profiles as profile_views
urlpatterns += [path("profiles/leaderboard/",profile_views.ranking),path("profiles/<int:pk>/",profile_views.player)]

from . import private_rooms as private_room_views
urlpatterns += [path('rooms/private/',private_room_views.create),path('rooms/join-code/',private_room_views.join_code),path('rooms/mine/',private_room_views.mine),path('rooms/<int:pk>/leave/',private_room_views.leave),path('rooms/<int:pk>/rotate-code/',private_room_views.rotate),path('presence/',private_room_views.heartbeat),path('presence/friends/',private_room_views.friends_presence)]

from . import profile_photos
urlpatterns += [path('profiles/me/photo/',profile_photos.my_photo)]

# V0.13.6 gifts
from . import gifts as gift_views
urlpatterns += [path('gifts/',gift_views.gifts),path('gifts/catalog/',gift_views.catalog),path('gifts/demo/',gift_views.page)]

# Personal match history (read-only; no public spectator access).
urlpatterns += [path('profiles/me/match-history/',profile_views.my_match_history)]

urlpatterns += [path("rooms/<int:pk>/board/timeout/",om.advance_timeout),path("rooms/<int:pk>/board/rematch/",om.rematch)]

from . import account_safety
urlpatterns += [path('account/reports/',account_safety.reports),
                path('account/deletion-request/',account_safety.deletion_request)]
