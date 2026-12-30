from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction, IntegrityError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from .models import Profile, Wallet, CoinTransaction, Friendship, Block, Message, Room, Match, OnlineBoard
from .services import welcome,daily,blocked,friends
User = get_user_model()
from .avatars import choose, CATALOG
class Registration(serializers.Serializer):
    avatar_style = serializers.ChoiceField(choices=["any","male","female","cartoon"],default="any")
    avatar_age = serializers.ChoiceField(choices=["any","young","adult","middle","senior"],default="any")
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True,max_length=128,trim_whitespace=False)
    display_name = serializers.CharField(max_length=40)
    def validate(self,data):
        candidate = User(username=data['username'])
        try:
            candidate.full_clean(exclude=['password'])
            validate_password(data['password'],candidate)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return data
class Target(serializers.Serializer):
    user_id = serializers.IntegerField(min_value=1)
class MessageInput(Target):
    text = serializers.CharField(max_length=500)
class RoomInput(serializers.Serializer):
    name = serializers.CharField(max_length=60)
    capacity = serializers.IntegerField(min_value=2,max_value=8)
def valid(s,data):
    obj=s(data=data); obj.is_valid(raise_exception=True); return obj.validated_data
def target(request):
    return get_object_or_404(User,pk=valid(Target,request.data)['user_id'],is_active=True)
def notify(user_id,payload):
    async_to_sync(get_channel_layer().group_send)(f'player.{user_id}',{'type':'player.event','payload':payload})
@api_view(['GET'])
@permission_classes([AllowAny])
def health(request): return Response({'status':'ok','version':'0.6'})
@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    data=valid(Registration,request.data)
    try:
        with transaction.atomic():
            user=User.objects.create_user(username=data['username'],password=data['password'])
            Profile.objects.create(user=user,display_name=data['display_name'],avatar_id=choose(data['avatar_style'],data['avatar_age']))
            welcome(user)
    except IntegrityError:
        return Response({'detail':'Username unavailable'},status=400)
    return Response({'id':user.pk,'username':user.username,'welcome_coins':5000},status=201)
@api_view(['GET'])
def me(request):
    p,_=Profile.objects.get_or_create(user=request.user,defaults={'display_name':request.user.username[:40]})
    if p.avatar_id not in CATALOG:
        p.avatar_id=choose(); p.save(update_fields=['avatar_id'])
    return Response({'id':request.user.pk,'username':request.user.username,'display_name':p.display_name,'avatar_id':p.avatar_id,'photo_jpeg':p.photo_jpeg})
@api_view(['GET'])
def wallet(request):
    w=welcome(request.user)
    return Response({'balance':w.balance,'free_balance':w.balance-w.demo_purchased_balance-w.purchased_balance,'demo_purchased_balance':w.demo_purchased_balance,'purchased_balance':w.purchased_balance,'currency':'virtual coins','cash_value':False,'history':list(w.entries.order_by('-id').values('amount','kind','reference','created')[:100])})
@api_view(['POST'])
def reward(request):
    welcome(request.user)
    granted=daily(request.user)
    return Response({'granted':granted,'balance':Wallet.objects.get(user=request.user).balance},status=200 if granted else 409)
@api_view(['GET','POST'])
def friend_list(request):
    if request.method=='GET':
        return Response(list(Friendship.objects.filter(Q(sender=request.user)|Q(recipient=request.user)).values('id','sender_id','recipient_id','accepted')[:100]))
    other=target(request)
    if other==request.user or blocked(request.user,other): return Response({'detail':'Request unavailable'},status=400)
    with transaction.atomic():
        list(User.objects.select_for_update().filter(pk__in=[request.user.pk,other.pk]).order_by('pk'))
        existing=Friendship.objects.filter(Q(sender=request.user,recipient=other)|Q(sender=other,recipient=request.user)).first()
        if existing: return Response({'id':existing.pk,'accepted':existing.accepted},status=409)
        item=Friendship.objects.create(sender=request.user,recipient=other)
    notify(other.pk,{'event':'friend_request','id':item.pk,'sender_id':request.user.pk})
    return Response({'id':item.pk,'accepted':False},status=201)
@api_view(['POST'])
def accept(request,pk):
    item=get_object_or_404(Friendship,pk=pk,recipient=request.user)
    if blocked(item.sender,item.recipient): return Response({'detail':'Request unavailable'},status=400)
    item.accepted=True; item.save(update_fields=['accepted'])
    notify(item.sender_id,{'event':'friend_accepted','id':item.pk,'user_id':request.user.pk})
    return Response({'accepted':True})
@api_view(['POST','DELETE'])
def block(request):
    other=target(request)
    if other==request.user: return Response({'detail':'Invalid target'},status=400)
    if request.method=='POST':
        Block.objects.get_or_create(owner=request.user,target=other)
        Friendship.objects.filter(Q(sender=request.user,recipient=other)|Q(sender=other,recipient=request.user)).delete()
    else: Block.objects.filter(owner=request.user,target=other).delete()
    return Response({'blocked':request.method=='POST'})
@api_view(['GET','POST'])
def messages(request):
    if request.method=='GET':
        query=Message.objects.filter(Q(sender=request.user)|Q(recipient=request.user)).order_by('-id')
        return Response(list(query.values('id','sender_id','recipient_id','text','created')[:100]))
    data=valid(MessageInput,request.data)
    other=get_object_or_404(User,pk=data['user_id'],is_active=True)
    if not friends(request.user,other): return Response({'detail':'Accepted friendship required'},status=403)
    item=Message.objects.create(sender=request.user,recipient=other,text=data['text'])
    payload={'id':item.pk,'sender_id':request.user.pk,'recipient_id':other.pk,'text':item.text,'created':item.created.isoformat()}
    notify(other.pk,{'event':'message',**payload})
    return Response(payload,status=201)
@api_view(['GET','POST'])
def rooms(request):
    if request.method=='GET': return Response(list(Room.objects.filter(private_code__isnull=True).order_by('-id').values('id','name','owner_id','capacity')[:100]))
    data=valid(RoomInput,request.data)
    with transaction.atomic():
        room=Room.objects.create(owner=request.user,**data); room.members.add(request.user)
    return Response({'id':room.pk,**data},status=201)
@api_view(['POST'])
def join(request,pk):
    with transaction.atomic():
        room=get_object_or_404(Room.objects.select_for_update(),pk=pk,private_code__isnull=True)
        if room.members.filter(pk=request.user.pk).exists(): return Response({'joined':True})
        members=list(room.members.values_list('pk',flat=True))
        if Block.objects.filter(Q(owner=request.user,target_id__in=members)|Q(target=request.user,owner_id__in=members)).exists():
            return Response({'detail':'Room unavailable'},status=404)
        if len(members)>=room.capacity or OnlineBoard.objects.filter(room=room).exists(): return Response({'detail':'Room full or already started'},status=409)
        room.members.add(request.user)
    return Response({'joined':True})
@api_view(['GET','POST'])
def matches(request,pk):
    room=get_object_or_404(Room,members=request.user,pk=pk)
    if request.method=='GET': return Response(list(Match.objects.filter(room=room).values('id','status','created')[:100]))
    if room.owner_id!=request.user.pk: return Response({'detail':'Owner required'},status=403)
    if room.members.count()<2: return Response({'detail':'At least two players required'},status=409)
    m=Match.objects.create(room=room)
    return Response({'id':m.pk,'status':m.status},status=201)
