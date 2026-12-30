import math, random, secrets, time
from django.contrib.auth import get_user_model
from django.http import Http404
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import serializers
from .models import Room, OnlineBoard, Block
from .player_profiles import identities
from .db_safety import retry_on_database_unavailable

TURN_SECONDS = 90
REPLAY_FRAME_LIMIT = 36

# Coordinates normalized to a square 600 x 600 board.
def initial(ids):
    rng=random.SystemRandom()
    deck=[(n,s) for n in range(1,14) for s in 'HDSC']; rng.shuffle(deck)
    coins=[{'n':19,'x':300.,'y':300.}]
    for ring in (1,2):
        for i in range(6*ring):
            a=i*math.tau/(6*ring)
            coins.append({'n':len(coins),'x':300+ring*27*math.cos(a),'y':300+ring*27*math.sin(a)})
    return {'ids':ids,'ready':[],'turn':0,'revision':0,'coins':coins,'hands':{str(p):[deck.pop() for _ in range(7 if len(ids)<=7 else 5)] for p in ids},'deck':deck,'discard':[],'winner':None,'last':[], 'turn_deadline':None, 'last_event':None, 'rematch_votes':[]}

def snapshot(s,uid,after_revision=None):
    data = {k:s[k] for k in ('ids','ready','turn','revision','coins','winner','last')}
    data.update(hand=s['hands'][str(uid)], counts={k:len(v) for k,v in s['hands'].items()},
                you=uid, players=list(identities(s['ids'],uid).values()),
                turn_deadline=s.get('turn_deadline'), server_time=time.time(),
                last_event=s.get('last_event'), rematch_votes=s.get('rematch_votes',[]),
                rematch_room_id=s.get('rematch_room_id'))
    # Only the next revision may include the most recent replay. Rejoining or
    # missing several revisions always starts from the canonical settled state.
    replay=s.get('last_replay')
    if replay and after_revision == s['revision']-1 and replay['revision']==s['revision']:
        data['replay']=replay
    return data

def begin_clock(s):
    # Recovered in-progress boards without a clock keep their original rules.
    if 'turn_deadline' in s:
        s['turn_deadline'] = time.time()+TURN_SECONDS if s['winner'] is None and set(s['ready'])==set(s['ids']) else None

def expired(s):
    return s.get('turn_deadline') is not None and time.time() >= s['turn_deadline']

def broadcast(s,room_id):
    # WebSocket is a hint only; all actual state is fetched via the authorized API.
    from .views import notify
    revision=s['revision']
    for uid in s['ids']:
        transaction.on_commit(lambda uid=uid: notify(uid, {'event':'board_changed','room_id':room_id,'revision':revision}), robust=True)

def locked_room(pk,uid):
    room=get_object_or_404(Room.objects.select_for_update(),pk=pk)
    if not room.members.filter(pk=uid).exists():
        raise Http404
    return room

def locked_record(pk,uid):
    room=locked_room(pk,uid)
    record=get_object_or_404(OnlineBoard.objects.select_for_update(),room=room)
    if uid not in record.state['ids']:
        raise Http404
    return room,record

def simulate(coins, x, angle, power, side, trace=None):
    bodies=[[c['n'],c['x'],c['y'],0.,0.,12.] for c in coins]
    a=math.radians(angle); sign=1 if side==0 else -1
    bodies.append([0,x,540. if side==0 else 60.,math.sin(a)*power*9*sign,-math.cos(a)*power*9*sign,17.])
    if any(math.hypot(b[1]-x,b[2]-bodies[-1][2])<29 for b in bodies[:-1]): raise ValueError('Striker position blocked')
    def frame():
        if trace is not None:
            trace.append([{'n':b[0],'x':round(b[1],2),'y':round(b[2],2)} for b in bodies])
    hits=[]
    frame()
    for step in range(1500):
        for b in bodies:
            b[1]+=b[3]/120; b[2]+=b[4]/120; b[3]*=.987; b[4]*=.987
        for b in bodies[:]:
            if any(math.hypot(b[1]-px,b[2]-py)<25 for px in (18,582) for py in (18,582)):
                hits.append(b[0]); bodies.remove(b); continue
            for axis in (1,2):
                lo=b[5]; hi=600-lo
                if b[axis]<lo or b[axis]>hi:
                    b[axis]=max(lo,min(hi,b[axis])); b[axis+2]*=-.8
        for i,b in enumerate(bodies):
            for c in bodies[i+1:]:
                dx=c[1]-b[1]; dy=c[2]-b[2]; d=math.hypot(dx,dy); minimum=b[5]+c[5]
                if .0001<d<minimum:
                    nx=dx/d; ny=dy/d; overlap=(minimum-d)/2
                    b[1]-=nx*overlap; b[2]-=ny*overlap; c[1]+=nx*overlap; c[2]+=ny*overlap
                    impact=(b[3]-c[3])*nx+(b[4]-c[4])*ny
                    if impact>0:
                        impulse=impact*.9
                        b[3]-=impulse*nx; b[4]-=impulse*ny; c[3]+=impulse*nx; c[4]+=impulse*ny
        if (step+1)%12 == 0:
            frame()
        if all(math.hypot(b[3],b[4])<4 for b in bodies): break
    frame()
    if trace is not None and len(trace)>REPLAY_FRAME_LIMIT:
        trace[:]=[trace[round(i*(len(trace)-1)/(REPLAY_FRAME_LIMIT-1))] for i in range(REPLAY_FRAME_LIMIT)]
    result=[{'n':b[0],'x':round(b[1],3),'y':round(b[2],3)} for b in bodies if b[0]]
    for n in hits:
        if n==0: continue
        for yy in range(180,421,27):
            candidates=[(xx,yy) for xx in range(180,421,27) if all(math.hypot(c['x']-xx,c['y']-yy)>=25 for c in result)]
            if candidates:
                xx,yy=candidates[0]; result.append({'n':n,'x':xx,'y':yy}); break
    return result,hits

def resolve(s,hits):
    if s['winner'] is not None:
        return
    shooter=str(s['ids'][s['turn']]); hands=s['hands']
    def penalty():
        if not s['deck'] and s['discard']:
            s['deck']=s['discard']; s['discard']=[]; random.SystemRandom().shuffle(s['deck'])
        if s['deck']: hands[shooter].append(s['deck'].pop())
    for n in hits:
        if n==0: continue  # Apply striker foul after numbered events, as offline does.
        if 14<=n<=18:
            penalty(); continue
        rank=12 if n==19 else n
        if not 1<=rank<=13: continue
        for uid in hands:
            removed=[c for c in hands[uid] if c[0]==rank]
            hands[uid]=[c for c in hands[uid] if c[0]!=rank]
            s['discard'].extend(removed)
        finished=[uid for uid in hands if not hands[uid]]
        if finished:
            s['winner']=int(shooter if len(finished)>1 else finished[0])
            break
    if s['winner'] is None:
        if 0 in hits: penalty()
        s['turn']=(s['turn']+1)%len(s['ids'])
    s['last']=hits; s['revision']+=1

class Revision(serializers.Serializer):
    revision=serializers.IntegerField(min_value=0)

class Shot(Revision):
    x=serializers.FloatField(min_value=90,max_value=510)
    angle=serializers.FloatField(min_value=-85,max_value=85)
    power=serializers.FloatField(min_value=5,max_value=100)
    request_id=serializers.UUIDField(required=False)

class RematchVote(serializers.Serializer):
    accept=serializers.BooleanField()

@api_view(['GET','POST'])
@retry_on_database_unavailable
def board(request,pk):
    uid=request.user.pk
    after=request.query_params.get('after_revision')
    try:
        after=int(after) if after is not None else None
    except (ValueError,TypeError):
        return Response({'detail':'Invalid revision'},status=400)
    # Read snapshots without acquiring a write lock; initialization is serialized.
    if request.method=='GET':
        record=OnlineBoard.objects.filter(room_id=pk,room__members=request.user).first()
        if record is None:
            get_object_or_404(Room,pk=pk,members=request.user)
            return Response({'detail':'Owner must initialize match'},status=409)
        if uid not in record.state['ids']: return Response(status=403)
        return Response(snapshot(record.state,uid,after))
    with transaction.atomic():
        room=locked_room(pk,uid)
        record=OnlineBoard.objects.filter(room=room).first()
        if record is None:
            if uid!=room.owner_id: return Response({'detail':'Owner must initialize match'},status=409)
            ids=list(room.members.order_by('pk').values_list('pk',flat=True))
            if not 2<=room.capacity<=8 or len(ids)!=room.capacity: return Response({'detail':'Fill the room before starting'},status=409)
            ids=[room.owner_id]+[i for i in ids if i!=room.owner_id]
            record=OnlineBoard.objects.create(room=room,state=initial(ids))
            broadcast(record.state,room.pk)
        if uid not in record.state['ids']: return Response(status=403)
        return Response(snapshot(record.state,uid,after))

@api_view(['POST'])
@retry_on_database_unavailable
def ready(request,pk):
    with transaction.atomic():
        room,record=locked_record(pk,request.user.pk)
        s=record.state; uid=request.user.pk
        if s['winner'] is not None:
            return Response({'detail':'Match ended'},status=409)
        if uid not in s['ready']:
            s['ready'].append(uid)
            if set(s['ready'])==set(s['ids']):
                begin_clock(s)
            record.state=s; record.save(update_fields=['state'])
            broadcast(s,room.pk)
        return Response(snapshot(s,uid))

@api_view(['POST'])
@retry_on_database_unavailable
def shoot(request,pk):
    form=Shot(data=request.data); form.is_valid(raise_exception=True); d=form.validated_data
    if not all(math.isfinite(d[k]) for k in ('x','angle','power')): return Response(status=400)
    uid=request.user.pk
    request_id=str(d['request_id']) if 'request_id' in d else None
    fingerprint=[uid,d['revision'],d['x'],d['angle'],d['power']]
    with transaction.atomic():
        room,record=locked_record(pk,uid)
        s=record.state
        last=s.get('last_request')
        if request_id and last and last['id']==request_id:
            if last['fingerprint']!=fingerprint:
                return Response({'detail':'Request ID already used with different parameters'},status=409)
            return Response(snapshot(s,uid,d['revision']))
        if len(s['ready'])!=len(s['ids']) or s['winner'] is not None or s['ids'][s['turn']]!=uid or d['revision']!=s['revision']:
            return Response({'detail':'Not your current turn'},status=409)
        if expired(s):
            return Response({'detail':'Turn expired. Refresh the board to continue.'},status=409)
        trace=[]
        try: s['coins'],hits=simulate(s['coins'],d['x'],d['angle'],d['power'],s['turn']%2,trace)
        except ValueError as e: return Response({'detail':str(e)},status=400)
        resolve(s,hits)
        s['last_event']={'kind':'shot','player_id':uid}
        s['last_replay']={'revision':s['revision'],'frames':trace}
        s['last_request']={'id':request_id,'fingerprint':fingerprint} if request_id else None
        begin_clock(s)
        record.state=s; record.save(update_fields=['state'])
        broadcast(s,room.pk)
        return Response(snapshot(s,uid,d['revision']))

@api_view(['POST'])
@retry_on_database_unavailable
def advance_timeout(request,pk):
    form=Revision(data=request.data); form.is_valid(raise_exception=True)
    with transaction.atomic():
        room,record=locked_record(pk,request.user.pk)
        s=record.state
        if (s['winner'] is not None or set(s['ready'])!=set(s['ids']) or
            s['revision']!=form.validated_data['revision'] or not expired(s)):
            return Response({'detail':'No expired turn at this revision'},status=409)
        player=s['ids'][s['turn']]
        s['turn']=(s['turn']+1)%len(s['ids'])
        s['revision']+=1
        s['last']=[]
        s['last_event']={'kind':'timeout','player_id':player}
        s.pop('last_replay',None)
        begin_clock(s)
        record.state=s; record.save(update_fields=['state'])
        broadcast(s,room.pk)
        return Response(snapshot(s,request.user.pk))

@api_view(['POST'])
@retry_on_database_unavailable
def rematch(request,pk):
    form=RematchVote(data=request.data); form.is_valid(raise_exception=True)
    uid=request.user.pk
    with transaction.atomic():
        room,record=locked_record(pk,uid)
        s=record.state
        if s['winner'] is None: return Response({'detail':'Finish the match before voting'},status=409)
        if s.get('rematch_room_id'):
            return Response(snapshot(s,uid))
        ids=s['ids']
        votes=set(s.get('rematch_votes',[])).intersection(ids)
        if form.validated_data['accept']:
            votes.add(uid)
        else:
            votes.discard(uid)
        s['rematch_votes']=sorted(votes)
        if votes==set(ids):
            active=set(get_user_model().objects.filter(pk__in=ids,is_active=True).values_list('pk',flat=True))
            members=set(room.members.values_list('pk',flat=True))
            if active!=set(ids) or members!=set(ids) or Block.objects.filter(owner_id__in=ids,target_id__in=ids).exists():
                return Response({'detail':'Same roster is no longer available'},status=409)
            # A separate private room retains the completed board and rankings.
            # No wallet access fees or purchases; new hands and ready state.
            new_room=Room.objects.create(owner_id=room.owner_id,name=('Rematch: '+room.name)[:60],
                                         capacity=len(ids),private_code=secrets.token_urlsafe(12))
            new_room.members.add(*ids)
            order=ids[1:]+ids[:1]
            OnlineBoard.objects.create(room=new_room,state=initial(order))
            s['rematch_room_id']=new_room.pk
        record.state=s; record.save(update_fields=['state'])
        broadcast(s,room.pk)
        return Response(snapshot(s,uid))
