import uuid
import threading
from django.conf import settings
from django.core.cache import cache
from django.http import FileResponse, Http404
from django.contrib.auth import get_user_model
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .services import friends
from pathlib import Path

# Local, single-process pilot only. Shared transactional storage is needed in production.
LOCK=threading.RLock()
TTL=180

def page(request):
    if not settings.DEBUG:
        raise Http404()
    return FileResponse((Path(__file__).parent/'voice.html').open('rb'),content_type='text/html')

def key(uid): return 'voice-user-'+str(uid)
def callkey(cid): return 'voice-call-'+cid

def store(c):
    cache.set(callkey(c['id']),c,TTL)
    for uid in (c['caller'],c['callee']): cache.set(key(uid),c['id'],TTL)

def current(uid):
    cid=cache.get(key(uid))
    return cache.get(callkey(cid)) if cid else None

def close(c):
    for uid in (c['caller'],c['callee']):
        if cache.get(key(uid))==c['id']: cache.delete(key(uid))
    cache.delete(callkey(c['id']))

@api_view(['GET','POST'])
def voice(request):
    if not settings.DEBUG: return Response(status=404)
    uid=request.user.pk
    with LOCK:
        c=current(uid)
        if c:
            other=c['callee'] if uid==c['caller'] else c['caller']
            peer=get_user_model().objects.filter(pk=other,is_active=True).first()
            if not peer or not friends(request.user,peer): close(c); c=None
        if request.method=='GET': return Response({'call':c})
        action=request.data.get('action')
        if action=='request':
            try: target=int(request.data.get('target'))
            except (TypeError,ValueError): return Response({'detail':'Invalid player ID'},status=400)
            peer=get_user_model().objects.filter(pk=target,is_active=True).first()
            if not peer or target==uid or not friends(request.user,peer): return Response({'detail':'Accepted friendship required'},status=403)
            if c or current(target): return Response({'detail':'Player busy'},status=409)
            c={'id':uuid.uuid4().hex,'caller':uid,'callee':target,'state':'ringing','offer':None,'answer':None}
            store(c); return Response({'call':c},status=201)
        if not c or request.data.get('id')!=c['id']: return Response({'detail':'Call no longer available'},status=404)
        if action=='end': close(c); return Response({'call':None})
        if action=='accept' and uid==c['callee'] and c['state']=='ringing': c['state']='accepted'
        elif action in ('offer','answer'):
            expected=c['caller'] if action=='offer' else c['callee']
            sdp=request.data.get('sdp')
            if uid!=expected or c['state']!='accepted' or not isinstance(sdp,str) or not 0<len(sdp)<=65536 or c[action] is not None or (action=='answer' and not c['offer']): return Response({'detail':'Invalid signaling action'},status=400)
            c[action]=sdp
        else: return Response({'detail':'Invalid action'},status=400)
        store(c); return Response({'call':c})
