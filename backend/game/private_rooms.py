import secrets
from django.core.cache import cache
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Room, OnlineBoard, Friendship, Block
from .player_profiles import identities, blocked_ids

class Create(serializers.Serializer):
    name=serializers.CharField(max_length=60)
    capacity=serializers.IntegerField(min_value=2,max_value=8)
class Code(serializers.Serializer):
    code=serializers.RegexField(r'^[A-Za-z0-9_-]{16}$',trim_whitespace=True)
class Presence(serializers.Serializer):
    status=serializers.ChoiceField(choices=['online','busy','playing'])

def validated(cls,data):
    form=cls(data=data); form.is_valid(raise_exception=True); return form.validated_data

def room_info(room,uid):
    result={'id':room.pk,'name':room.name,'capacity':room.capacity,'owner_id':room.owner_id,'members':room.members.count(),'private':bool(room.private_code),'started':OnlineBoard.objects.filter(room=room).exists()}
    if room.private_code and uid==room.owner_id: result['code']=room.private_code
    return result

@api_view(['POST'])
def create(request):
    data=validated(Create,request.data)
    with transaction.atomic():
        room=Room.objects.create(owner=request.user,private_code=secrets.token_urlsafe(12),**data)
        room.members.add(request.user)
    return Response(room_info(room,request.user.pk),status=201)

@api_view(['POST'])
def join_code(request):
    code=validated(Code,request.data)['code']; uid=request.user.pk
    with transaction.atomic():
        room=get_object_or_404(Room.objects.select_for_update(),private_code=code)
        members=set(room.members.values_list('pk',flat=True))
        if uid not in members:
            if blocked_ids(uid).intersection(members): return Response({'detail':'Room unavailable'},status=404)
            if OnlineBoard.objects.filter(room=room).exists() or len(members)>=room.capacity: return Response({'detail':'Room full or already started'},status=409)
            room.members.add(request.user)
        return Response(room_info(room,uid))

@api_view(['GET'])
def mine(request):
    return Response([room_info(r,request.user.pk) for r in Room.objects.filter(members=request.user).order_by('-pk')[:100]])

@api_view(['POST'])
def leave(request,pk):
    with transaction.atomic():
        room=get_object_or_404(Room.objects.select_for_update(),pk=pk,members=request.user)
        if OnlineBoard.objects.filter(room=room).exists(): return Response({'detail':'Initialized match retained for resume and history'},status=409)
        room.members.remove(request.user)
        next_owner=room.members.order_by('pk').first()
        if next_owner is None: room.delete()
        elif room.owner_id==request.user.pk:
            room.owner=next_owner; room.save(update_fields=['owner'])
    return Response({'left':True})

@api_view(['POST'])
def rotate(request,pk):
    with transaction.atomic():
        room=get_object_or_404(Room.objects.select_for_update(),pk=pk,owner=request.user,private_code__isnull=False)
        room.private_code=secrets.token_urlsafe(12); room.save(update_fields=['private_code'])
        return Response(room_info(room,request.user.pk))

@api_view(['POST'])
def heartbeat(request):
    data=validated(Presence,request.data)
    cache.set(f'carrom:presence:{request.user.pk}',data['status'],timeout=60)
    return Response({'status':data['status'],'expires_in':60})

@api_view(['GET'])
def friends_presence(request):
    uid=request.user.pk
    pairs=Friendship.objects.filter(Q(sender_id=uid)|Q(recipient_id=uid),accepted=True).values_list('sender_id','recipient_id')
    ids={b if a==uid else a for a,b in pairs}-blocked_ids(uid)
    info=identities(sorted(ids)[:100],uid); rows=[]
    for i in sorted(info):
        rows.append(info[i]|{'presence':cache.get(f'carrom:presence:{i}','offline')})
    return Response(rows)
