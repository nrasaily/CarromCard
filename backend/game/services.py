from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from .models import Wallet,CoinTransaction,Block,Friendship
@transaction.atomic
def welcome(user):
    wallet, created = Wallet.objects.get_or_create(user=user,defaults={'balance':5000})
    if created:
        CoinTransaction.objects.create(wallet=wallet,amount=5000,kind='welcome',reference='welcome')
    return wallet
@transaction.atomic
def daily(user):
    wallet = Wallet.objects.select_for_update().get(user=user)
    today = timezone.localdate()
    if wallet.daily_date and wallet.daily_date >= today:
        return False
    CoinTransaction.objects.create(wallet=wallet,amount=500,kind='daily',reference='daily:'+str(today))
    wallet.balance += 500
    wallet.daily_date = today
    wallet.save(update_fields=['balance','daily_date'])
    return True
def blocked(a,b):
    return Block.objects.filter(Q(owner=a,target=b)|Q(owner=b,target=a)).exists()
def friends(a,b):
    return Friendship.objects.filter(Q(sender=a,recipient=b)|Q(sender=b,recipient=a),accepted=True).exists() and not blocked(a,b)
