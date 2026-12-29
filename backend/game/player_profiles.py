from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Profile, OnlineBoard, Block
from .avatars import CATALOG

def blocked_ids(uid):
    pairs=Block.objects.filter(Q(owner_id=uid)|Q(target_id=uid)).values_list('owner_id','target_id')
    return {b if a==uid else a for a,b in pairs}

def identities(ids, viewer=None):
    result={}
    excluded=blocked_ids(viewer) if viewer is not None else set()
    for u in get_user_model().objects.filter(pk__in=ids,is_active=True).select_related('profile'):
        p=getattr(u,'profile',None)
        avatar=p.avatar_id if p and p.avatar_id in CATALOG else 'cartoon_1'
        result[u.pk]={'player_id':u.pk,'display_name':p.display_name if p else u.username,'avatar_id':avatar}
        if viewer is not None and u.pk not in excluded and p and p.photo_jpeg:
            result[u.pk]['photo_jpeg']=p.photo_jpeg
    return result

def totals():
    result={}
    for state in OnlineBoard.objects.values_list('state',flat=True).iterator():
        ids=state.get('ids',[]); winner=state.get('winner')
        if winner is None or winner not in ids: continue
        for uid in set(ids):
            row=result.setdefault(uid,{'played':0,'wins':0})
            row['played']+=1; row['wins']+=int(uid==winner)
    return result

def stats(row):
    p=row.get('played',0); w=row.get('wins',0)
    return {'played':p,'wins':w,'losses':p-w,'win_rate':round(100*w/p,1) if p else 0}

@api_view(['GET'])
def player(request,pk):
    if pk in blocked_ids(request.user.pk): return Response({'detail':'Player unavailable'},status=404)
    identity=identities([pk],request.user.pk).get(pk)
    if identity is None: return Response({'detail':'Player unavailable'},status=404)
    return Response(identity|stats(totals().get(pk,{})))

@api_view(['GET'])
def ranking(request):
    t=totals(); excluded=blocked_ids(request.user.pk)
    ids=sorted((i for i in t if i not in excluded),key=lambda i:(-t[i]['wins'],t[i]['played'],i))
    info=identities(ids[:100],request.user.pk); rows=[]
    for i in ids[:100]:
        if i in info: rows.append(info[i]|stats(t[i])|{'rank':len(rows)+1})
        if len(rows)==50: break
    return Response(rows)


@api_view(['GET'])
def my_match_history(request):
    """Return only the signed-in participant's recent initialized rooms.

    Do not return private room codes, card hands, deck, other identities,
    or raw board state. Room creation is not a match completion timestamp.
    """
    uid = request.user.pk
    records = (OnlineBoard.objects.filter(room__members=request.user)
               .select_related('room').order_by('-room__created', '-room_id')[:25])
    rows = []
    for record in records:
        state = record.state
        if not isinstance(state, dict):
            continue
        ids = state.get('ids', [])
        if not isinstance(ids, list) or uid not in ids:
            continue
        winner = state.get('winner')
        if winner is not None:
            if winner not in ids:
                continue
            outcome = 'won' if winner == uid else 'lost'
        else:
            ready = state.get('ready', [])
            if not isinstance(ready, list):
                ready = []
            outcome = 'in_progress' if all(player in ready for player in ids) else 'waiting'
        rows.append({
            'room_id': record.room_id,
            'room_name': record.room.name,
            'room_created_at': record.room.created.isoformat(),
            'player_count': len(ids),
            'outcome': outcome,
            'can_resume': winner is None,
        })
    return Response(rows)
