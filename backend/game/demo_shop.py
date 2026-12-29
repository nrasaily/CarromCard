import os
from pathlib import Path
from django.conf import settings
from django.db import transaction, OperationalError
from django.db.models import F
from django.http import HttpResponse, Http404
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Wallet, CoinTransaction
from .services import welcome

PACKAGES = {f"coins-{n}": n for n in (2000, 6000, 12000, 28000, 65000, 200000)}
def enabled():
    return settings.DEBUG and os.getenv("CARROM_DEMO_PURCHASES") == "1"

class PurchaseInput(serializers.Serializer):
    package = serializers.ChoiceField(choices=list(PACKAGES))
    request_id = serializers.UUIDField()

@api_view(['GET'])
def catalog(request):
    return Response({'enabled': enabled(), 'mode': 'simulation', 'packages': [{'id': k, 'coins': v, 'charge_cents': 0} for k,v in PACKAGES.items()]})

@api_view(['GET','POST'])
def purchases(request):
    if not enabled():
        return Response({'detail':'Demo purchases disabled'}, status=403)
    wallet = welcome(request.user)
    if request.method == 'GET':
        return Response(list(wallet.entries.filter(kind='demo_purchase').order_by('-id').values('amount','reference','created')[:100]))
    data = PurchaseInput(data=request.data)
    data.is_valid(raise_exception=True)
    package = data.validated_data['package']
    amount = PACKAGES[package]
    ref = 'demo:' + str(data.validated_data['request_id'])
    try:
        with transaction.atomic():
            w = Wallet.objects.select_for_update().get(pk=wallet.pk)
            entry, created = CoinTransaction.objects.get_or_create(wallet=w, reference=ref, defaults={'amount':amount,'kind':'demo_purchase'})
            if entry.kind != 'demo_purchase' or entry.amount != amount:
                return Response({'detail':'Request ID already used for a different purchase'}, status=409)
            if created:
                Wallet.objects.filter(pk=w.pk).update(balance=F('balance')+amount, demo_purchased_balance=F('demo_purchased_balance')+amount)
            w.refresh_from_db(fields=['balance','demo_purchased_balance','purchased_balance'])
            return Response({'reference':ref,'coins':amount,'balance':w.balance,'demo_purchased_balance':w.demo_purchased_balance,'purchased_balance':w.purchased_balance,'duplicate':not created,'charge_cents':0,'mode':'simulation'},status=201 if created else 200)
    except OperationalError:
        return Response({'detail':'Database busy. Retry with the same request ID.'},status=503)

def page(request):
    if not enabled():
        raise Http404('Demo shop disabled')
    response = HttpResponse(Path(__file__).with_name('coin_shop.html').read_text(encoding='utf-8'))
    response['Cache-Control'] = 'no-store'
    return response
