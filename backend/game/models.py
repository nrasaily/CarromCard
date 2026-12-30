from django.conf import settings
from django.db import models
from django.db.models import Q, F
U = settings.AUTH_USER_MODEL
class Profile(models.Model):
    user = models.OneToOneField(U,on_delete=models.CASCADE)
    display_name = models.CharField(max_length=40)
    avatar_id = models.CharField(max_length=40,default="",blank=True)
    photo_jpeg = models.TextField(default="",blank=True)
class Wallet(models.Model):
    user = models.OneToOneField(U,on_delete=models.CASCADE)
    balance = models.PositiveBigIntegerField(default=0)
    daily_date = models.DateField(null=True,blank=True)
    demo_purchased_balance = models.PositiveBigIntegerField(default=0)
    purchased_balance = models.PositiveBigIntegerField(default=0)
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(balance__gte=F("demo_purchased_balance")+F("purchased_balance")),name="wallet_buckets_within_total")]
class CoinTransaction(models.Model):
    wallet = models.ForeignKey(Wallet,on_delete=models.CASCADE,related_name='entries')
    amount = models.IntegerField()
    kind = models.CharField(max_length=32)
    reference = models.CharField(max_length=120)
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['wallet','reference'],name='unique_wallet_reference')]
class Friendship(models.Model):
    sender = models.ForeignKey(U,on_delete=models.CASCADE,related_name='sent_friends')
    recipient = models.ForeignKey(U,on_delete=models.CASCADE,related_name='received_friends')
    accepted = models.BooleanField(default=False)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['sender','recipient'],name='unique_friend_request'),models.CheckConstraint(condition=~Q(sender=F('recipient')),name='no_self_friend')]
class Block(models.Model):
    owner = models.ForeignKey(U,on_delete=models.CASCADE,related_name='blocks')
    target = models.ForeignKey(U,on_delete=models.CASCADE)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['owner','target'],name='unique_block')]
class Message(models.Model):
    sender = models.ForeignKey(U,on_delete=models.CASCADE,related_name='sent_messages')
    recipient = models.ForeignKey(U,on_delete=models.CASCADE,related_name='received_messages')
    text = models.CharField(max_length=500)
    created = models.DateTimeField(auto_now_add=True)
class Room(models.Model):
    private_code = models.CharField(max_length=16,unique=True,null=True,blank=True)
    owner = models.ForeignKey(U,on_delete=models.CASCADE)
    name = models.CharField(max_length=60)
    capacity = models.PositiveSmallIntegerField(default=2)
    members = models.ManyToManyField(U,related_name='carrom_rooms')
    created = models.DateTimeField(auto_now_add=True)
class Match(models.Model):
    room = models.ForeignKey(Room,on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=16,default='pending')


class OnlineBoard(models.Model):
    room = models.OneToOneField(Room, on_delete=models.CASCADE)
    state = models.JSONField(default=dict)


class Gift(models.Model):
    sender = models.ForeignKey(U,on_delete=models.CASCADE,related_name='sent_gifts')
    recipient = models.ForeignKey(U,on_delete=models.CASCADE,related_name='received_gifts')
    gift = models.CharField(max_length=24)
    cost = models.PositiveIntegerField()
    mode = models.CharField(max_length=10,choices=[('demo','Demo'),('verified','Verified')])
    request_id = models.UUIDField()
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['sender','request_id'],name='unique_gift_request'),models.CheckConstraint(condition=~Q(sender=F('recipient')),name='gift_no_self'),models.CheckConstraint(condition=Q(cost__gt=0),name='gift_positive_cost')]


class QuickMatchGate(models.Model):
    """Serialize queue selection per player capacity on PostgreSQL."""
    capacity = models.PositiveSmallIntegerField(primary_key=True)


class PlayerReport(models.Model):
    class Reason(models.TextChoices):
        ABUSE = 'abuse', 'Abusive behavior'
        CHEATING = 'cheating', 'Suspected cheating'
        SPAM = 'spam', 'Spam'
        OTHER = 'other', 'Other'
    class State(models.TextChoices):
        OPEN = 'open', 'Open'
        REVIEWED = 'reviewed', 'Reviewed'
        DISMISSED = 'dismissed', 'Dismissed'
    reporter = models.ForeignKey(U,on_delete=models.CASCADE,related_name='filed_carrom_reports')
    subject = models.ForeignKey(U,on_delete=models.CASCADE,related_name='received_carrom_reports')
    reason = models.CharField(max_length=16,choices=Reason.choices)
    detail = models.CharField(max_length=500,blank=True,default='')
    state = models.CharField(max_length=16,choices=State.choices,default=State.OPEN)
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [
            models.CheckConstraint(condition=~Q(reporter=F('subject')),name='report_no_self'),
            models.UniqueConstraint(fields=['reporter','subject','reason'],condition=Q(state='open'),name='unique_open_player_report'),
        ]


class AccountDeletionRequest(models.Model):
    """Request queue, not automated account erasure."""
    class State(models.TextChoices):
        PENDING = 'pending', 'Pending review'
        CANCELLED = 'cancelled', 'Cancelled'
    user = models.OneToOneField(U,on_delete=models.CASCADE,related_name='carrom_deletion_request')
    state = models.CharField(max_length=16,choices=State.choices,default=State.PENDING)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
