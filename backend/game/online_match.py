import math, random
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import serializers
from .models import Room, OnlineBoard
from .player_profiles import identities

# Coordinates normalized to a square 600 x 600 board.
def initial(ids):
    rng=random.SystemRandom()
    deck=[(n,s) for n in range(1,14) for s in 'HDSC']; rng.shuffle(deck)
    coins=[{'n':19,'x':300.,'y':300.}]
    for ring in (1,2):
        for i in range(6*ring):
            a=i*math.tau/(6*ring)
            coins.append({'n':len(coins),'x':300+ring*27*math.cos(a),'y':300+ring*27*math.sin(a)})
    return {'ids':ids,'ready':[],'turn':0,'revision':0,'coins':coins,'hands':{str(p):[deck.pop() for _ in range(7 if len(ids)<=7 else 5)] for p in ids},'deck':deck,'discard':[],'winner':None,'last':[]}

def snapshot(s,uid):
    return {k:s[k] for k in ('ids','ready','turn','revision','coins','winner','last')} | {'hand':s['hands'][str(uid)],'counts':{k:len(v) for k,v in s['hands'].items()},'you':uid,'players':list(identities(s['ids'],uid).values())}

def simulate(coins, x, angle, power, side):
    bodies=[[c['n'],c['x'],c['y'],0.,0.,12.] for c in coins]
    a=math.radians(angle); sign=1 if side==0 else -1
    bodies.append([0,x,540. if side==0 else 60.,math.sin(a)*power*9*sign,-math.cos(a)*power*9*sign,17.])
    if any(math.hypot(b[1]-x,b[2]-bodies[-1][2])<29 for b in bodies[:-1]): raise ValueError('Striker position blocked')
    hits=[]
    for _ in range(1500):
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
        if all(math.hypot(b[3],b[4])<4 for b in bodies): break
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

class Shot(serializers.Serializer):
    revision=serializers.IntegerField(min_value=0)
    x=serializers.FloatField(min_value=90,max_value=510)
    angle=serializers.FloatField(min_value=-85,max_value=85)
    power=serializers.FloatField(min_value=5,max_value=100)

@api_view(['GET','POST'])
def board(request,pk):
    with transaction.atomic():
        room=get_object_or_404(Room.objects.select_for_update(),pk=pk,members=request.user)
        record=OnlineBoard.objects.filter(room=room).first()
        if record is None:
            if request.method!='POST' or request.user.pk!=room.owner_id: return Response({'detail':'Owner must initialize match'},status=409)
            ids=list(room.members.order_by('pk').values_list('pk',flat=True))
            if not 2<=room.capacity<=8 or len(ids)!=room.capacity: return Response({'detail':'Fill the room before starting'},status=409)
            ids=[room.owner_id]+[i for i in ids if i!=room.owner_id]
            record=OnlineBoard.objects.create(room=room,state=initial(ids))
        if request.user.pk not in record.state['ids']: return Response(status=403)
        return Response(snapshot(record.state,request.user.pk))

@api_view(['POST'])
def ready(request,pk):
    with transaction.atomic():
        record=get_object_or_404(OnlineBoard.objects.select_for_update(),room_id=pk,room__members=request.user)
        s=record.state; uid=request.user.pk
        if uid not in s['ids']: return Response(status=403)
        if uid not in s['ready']: s['ready'].append(uid); record.state=s; record.save(update_fields=['state'])
        return Response(snapshot(s,uid))

@api_view(['POST'])
def shoot(request,pk):
    form=Shot(data=request.data); form.is_valid(raise_exception=True); d=form.validated_data
    if not all(math.isfinite(d[k]) for k in ('x','angle','power')): return Response(status=400)
    with transaction.atomic():
        record=get_object_or_404(OnlineBoard.objects.select_for_update(),room_id=pk,room__members=request.user)
        s=record.state; uid=request.user.pk
        if uid not in s['ids']: return Response(status=403)
        if len(s['ready'])!=len(s['ids']) or s['winner'] is not None or s['ids'][s['turn']]!=uid or d['revision']!=s['revision']: return Response({'detail':'Not your current turn'},status=409)
        try: s['coins'],hits=simulate(s['coins'],d['x'],d['angle'],d['power'],s['turn']%2)
        except ValueError as e: return Response({'detail':str(e)},status=400)
        resolve(s,hits); record.state=s; record.save(update_fields=['state'])
        return Response(snapshot(s,uid))
