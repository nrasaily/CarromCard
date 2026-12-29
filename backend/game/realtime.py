from django.contrib.auth import get_user_model
from django.core import signing
from django.core.cache import cache
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.throttling import UserRateThrottle
from rest_framework.response import Response
from .models import Block, Room
from .services import friends
from .views import notify, valid
import uuid
User = get_user_model()
class SignalRate(UserRateThrottle):
    scope = 'signals'
    rate = '20/min'
class SignalInput(serializers.Serializer):
    user_id = serializers.IntegerField(min_value=1)
    kind = serializers.ChoiceField(choices=['call','invite'])
    room_id = serializers.IntegerField(min_value=1, required=False)
class AnswerInput(serializers.Serializer):
    token = serializers.CharField(max_length=2000)
    accept = serializers.BooleanField()
@api_view(['GET'])
def search(request):
    term = request.query_params.get('q','').strip()[:80]
    if len(term) < 2:
        return Response({'detail':'Enter at least two characters'},status=400)
    excluded = Block.objects.filter(Q(owner=request.user)|Q(target=request.user))
    ids = set(excluded.values_list('owner_id',flat=True)) | set(excluded.values_list('target_id',flat=True)) | {request.user.pk}
    rows = User.objects.filter(is_active=True,username__icontains=term).exclude(pk__in=ids).order_by('username')[:20]
    return Response([{'id':u.pk,'username':u.username} for u in rows])
@api_view(['POST'])
@throttle_classes([SignalRate])
def send_signal(request):
    data=valid(SignalInput,request.data)
    other=get_object_or_404(User,pk=data['user_id'],is_active=True)
    if other==request.user or not friends(request.user,other):
        return Response({'detail':'Accepted friendship required'},status=403)
    payload={'sender_id':request.user.pk,'recipient_id':other.pk,'kind':data['kind'],'nonce':uuid.uuid4().hex}
    if data['kind']=='invite':
        room=get_object_or_404(Room,pk=data.get('room_id'),members=request.user)
        payload['room_id']=room.pk
    token=signing.dumps(payload,salt='carrom.signal.v08')
    notify(other.pk,{'event':'signal_request',**payload,'token':token})
    return Response({'sent':True,'detail':'Live request emitted; delivery is not guaranteed'},status=202)
@api_view(['POST'])
@throttle_classes([SignalRate])
def respond(request):
    data=valid(AnswerInput,request.data)
    try:
        payload=signing.loads(data['token'],salt='carrom.signal.v08',max_age=120)
    except signing.BadSignature:
        return Response({'detail':'Invalid or expired request'},status=400)
    if payload['recipient_id']!=request.user.pk:
        return Response({'detail':'Recipient required'},status=403)
    sender=get_object_or_404(User,pk=payload['sender_id'],is_active=True)
    if not friends(request.user,sender):
        return Response({'detail':'Request unavailable'},status=403)
    if not cache.add('carrom.signal.'+payload['nonce'],True,timeout=125):
        return Response({'detail':'Already answered'},status=409)
    notify(sender.pk,{'event':'signal_response','kind':payload['kind'],'user_id':request.user.pk,'accepted':data['accept'],'room_id':payload.get('room_id')})
    return Response({'accepted':data['accept'],'room_id':payload.get('room_id'),'detail':'Signaling only; join room separately. No live audio.'})
