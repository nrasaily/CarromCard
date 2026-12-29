import base64
import binascii
import io
from PIL import Image, ImageOps, UnidentifiedImageError
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import JSONParser
from rest_framework.response import Response
from .models import Profile
from .avatars import CATALOG

MAX_BYTES = 1024 * 1024
MAX_PIXELS = 16_000_000
MAX_ENCODED = ((MAX_BYTES + 2) // 3) * 4

def normalize_photo(value):
    if not isinstance(value, str) or not value or len(value) > MAX_ENCODED:
        raise ValueError('Choose an image no larger than 1 MB.')
    try:
        raw = base64.b64decode(value, validate=True)
        if not raw or len(raw) > MAX_BYTES:
            raise ValueError('Choose an image no larger than 1 MB.')
        with Image.open(io.BytesIO(raw)) as image:
            if image.format not in ('JPEG', 'PNG', 'WEBP') or getattr(image, 'is_animated', False):
                raise ValueError('Use a still JPEG, PNG or WebP image.')
            if image.width * image.height > MAX_PIXELS or min(image.size) < 16:
                raise ValueError('Image dimensions are not supported.')
            image.load()
            image = ImageOps.exif_transpose(image).convert('RGBA')
            image = ImageOps.fit(image, (256, 256), method=Image.Resampling.LANCZOS)
            background = Image.new('RGB', image.size, '#243b50')
            background.paste(image, mask=image.getchannel('A'))
            out = io.BytesIO()
            background.save(out, format='JPEG', quality=83, optimize=True)
            return base64.b64encode(out.getvalue()).decode('ascii')
    except (binascii.Error, OSError, UnidentifiedImageError, Image.DecompressionBombError, SyntaxError, OverflowError) as exc:
        raise ValueError('Invalid or unsupported image.') from exc

@api_view(['GET', 'POST', 'DELETE'])
@parser_classes([JSONParser])
def my_photo(request):
    if request.method == 'POST':
        try:
            normalized = normalize_photo(request.data.get('photo'))
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
    p, _ = Profile.objects.get_or_create(user=request.user, defaults={'display_name': request.user.username[:40]})
    if request.method == 'POST':
        p.photo_jpeg = normalized
        p.save(update_fields=['photo_jpeg'])
    elif request.method == 'DELETE':
        p.photo_jpeg = ''
        p.save(update_fields=['photo_jpeg'])
    response = Response({'avatar_id': p.avatar_id if p.avatar_id in CATALOG else 'cartoon_1', 'photo_jpeg': p.photo_jpeg})
    response['Cache-Control'] = 'no-store'
    return response
