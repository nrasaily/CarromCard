import secrets
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Profile
AGES = ('young','adult','middle','senior')
CATALOG = tuple(f'{s}_{a}_{i}' for s in ('male','female') for a in AGES for i in range(1,6)) + tuple(f'cartoon_{i}' for i in range(1,9))
def matching(style='any', age='any'):
    if style not in ('any','male','female','cartoon') or age not in ('any',*AGES):
        raise ValueError('Invalid avatar preferences')
    return [k for k in CATALOG if (style=='any' or k.startswith(style+'_')) and (age=='any' or k.startswith('cartoon_') or ('_'+age+'_') in k)]
def choose(style='any', age='any'):
    return secrets.choice(matching(style,age))
@api_view(['GET'])
def catalog(request):
    try: return Response({'avatars':matching(request.query_params.get('style','any'),request.query_params.get('age','any'))})
    except ValueError: return Response({'detail':'Invalid preferences'},status=400)
@api_view(['POST'])
def select_avatar(request):
    key=request.data.get('avatar_id')
    if key is None:
        try: key=choose(request.data.get('style','any'),request.data.get('age','any'))
        except ValueError: return Response({'detail':'Invalid preferences'},status=400)
    if key not in CATALOG: return Response({'detail':'Invalid avatar'},status=400)
    p,_=Profile.objects.get_or_create(user=request.user,defaults={'display_name':request.user.username[:40]})
    p.avatar_id=key; p.photo_jpeg=''; p.save(update_fields=['avatar_id','photo_jpeg'])
    return Response({'avatar_id':key})
