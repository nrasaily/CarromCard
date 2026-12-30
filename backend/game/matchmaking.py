from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Room, OnlineBoard, Block, QuickMatchGate
from django.db.models import Q
from .db_safety import retry_on_database_unavailable

class QueueInput(serializers.Serializer):
    capacity=serializers.IntegerField(min_value=2,max_value=8)

@api_view(['POST'])
@retry_on_database_unavailable
def quick(request):
    form=QueueInput(data=request.data); form.is_valid(raise_exception=True)
    capacity=form.validated_data['capacity']; uid=request.user.pk
    with transaction.atomic():
        # A per-capacity row prevents simultaneous empty-queue creation.
        QuickMatchGate.objects.select_for_update().get_or_create(capacity=capacity)
        get_user_model().objects.select_for_update().get(pk=uid)
        blocked_ids=set(Block.objects.filter(Q(owner_id=uid)|Q(target_id=uid)).values_list('owner_id','target_id'))
        excluded={b if a==uid else a for a,b in blocked_ids}
        rooms=Room.objects.select_for_update().filter(name='Public quick match',capacity=capacity,private_code__isnull=True).order_by('pk')
        for room in rooms:
            if OnlineBoard.objects.filter(room=room).exists(): continue
            members=set(room.members.values_list('pk',flat=True))
            if excluded.intersection(members): continue
            if uid in members or len(members)<capacity:
                room.members.add(request.user)
                return Response({'id':room.pk,'capacity':capacity,'members':room.members.count(),'owner_id':room.owner_id})
        room=Room.objects.create(name='Public quick match',capacity=capacity,owner=request.user)
        room.members.add(request.user)
        return Response({'id':room.pk,'capacity':capacity,'members':1,'owner_id':uid},status=201)

@api_view(['GET'])
def leaderboard(request):
    # Local beta: derive wins from server-recorded completed games, no client reports.
    totals={}
    for state in OnlineBoard.objects.values_list('state',flat=True).iterator():
        winner=state.get('winner'); ids=state.get('ids',[])
        if winner is None or winner not in ids: continue
        for uid in ids:
            item=totals.setdefault(uid,{'player_id':uid,'played':0,'wins':0})
            item['played']+=1; item['wins']+=int(uid==winner)
    from .player_profiles import blocked_ids
    allowed=set(get_user_model().objects.filter(pk__in=totals,is_active=True).values_list('pk',flat=True))-blocked_ids(request.user.pk)
    rows=sorted((item for uid,item in totals.items() if uid in allowed),key=lambda x:(-x['wins'],x['played'],x['player_id']))[:50]
    return Response(rows)
