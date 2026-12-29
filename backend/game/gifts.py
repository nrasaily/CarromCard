from pathlib import Path
from django.contrib.auth import get_user_model
from django.db import transaction, OperationalError
from django.db.models import Q,F
from django.http import HttpResponse
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Wallet, CoinTransaction, Gift, Friendship
from .services import welcome, friends
from .demo_shop import enabled

CATALOG = {k:{'id':k,'name':n,'icon':i,'cost':c} for k,n,i,c in [('rose','Rose','🌹',100),('heart','Heart','❤️',250),('bear','Teddy Bear','🧸',500),('cake','Cake','🎂',1000),('diamond','Diamond','💎',2500),('crown','Crown','👑',5000),('trophy','Golden Trophy','🏆',10000),('car','Luxury Car','🚗',25000),('palace','Palace','🏰',50000)]}
class GiftInput(serializers.Serializer):
    recipient_id=serializers.IntegerField(min_value=1)
    gift=serializers.ChoiceField(choices=list(CATALOG))
    request_id=serializers.UUIDField()
    mode=serializers.ChoiceField(choices=['demo','verified'])

def payload(g):
    return {'id':g.pk,'sender_id':g.sender_id,'recipient_id':g.recipient_id,'gift':g.gift,'cost':g.cost,'mode':g.mode,'created':g.created.isoformat()}

@api_view(['GET'])
def catalog(request):
    rows=Friendship.objects.filter(Q(sender=request.user)|Q(recipient=request.user),accepted=True).select_related('sender','recipient')
    people={}
    for row in rows:
        other=row.recipient if row.sender_id==request.user.pk else row.sender
        if other.is_active and friends(request.user,other): people[other.pk]={'id':other.pk,'username':other.username}
    return Response({'gifts':list(CATALOG.values()),'friends':list(people.values()),'demo_enabled':enabled()})

@api_view(['GET','POST'])
def gifts(request):
    if request.method=='GET':
        return Response([payload(g) for g in Gift.objects.filter(Q(sender=request.user)|Q(recipient=request.user)).order_by('-id')[:100]])
    data=GiftInput(data=request.data); data.is_valid(raise_exception=True); d=data.validated_data
    mode=d['mode']; cost=CATALOG[d['gift']]['cost']; ref='gift:'+str(d['request_id'])
    if mode=='demo' and not enabled(): return Response({'detail':'Demo gifting disabled'},status=403)
    other=get_user_model().objects.filter(pk=d['recipient_id'],is_active=True).first()
    if not other or other==request.user: return Response({'detail':'Invalid recipient'},status=400)
    w=welcome(request.user)
    field='demo_purchased_balance' if mode=='demo' else 'purchased_balance'
    try:
        with transaction.atomic():
            w=Wallet.objects.select_for_update().get(pk=w.pk)
            previous=Gift.objects.filter(sender=request.user,request_id=d['request_id']).first()
            if previous:
                if (previous.recipient_id,previous.gift,previous.mode)!=(other.pk,d['gift'],mode): return Response({'detail':'Request ID conflict'},status=409)
                return Response({**payload(previous),'duplicate':True})
            if not friends(request.user,other): return Response({'detail':'Accepted friendship required'},status=403)
            if not Wallet.objects.filter(pk=w.pk,balance__gte=cost,**{field+'__gte':cost}).update(balance=F('balance')-cost,**{field:F(field)-cost}):
                return Response({'detail':'Insufficient eligible purchased coins'},status=409)
            g=Gift.objects.create(sender=request.user,recipient=other,gift=d['gift'],cost=cost,mode=mode,request_id=d['request_id'])
            CoinTransaction.objects.create(wallet=w,amount=-cost,kind='gift_'+mode,reference=ref)
            return Response({**payload(g),'duplicate':False},status=201)
    except OperationalError:
        return Response({'detail':'Database busy; retry same request ID'},status=503)

def page(request):
    r=HttpResponse(Path(__file__).with_name('gift_shop.html').read_text(encoding='utf-8'));r['Cache-Control']='no-store';return r
