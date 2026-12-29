import base64, io
from PIL import Image
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from .models import Profile, Block
from .player_profiles import identities
from .profile_photos import normalize_photo

class ProfilePhotoTests(TestCase):
    def setUp(self):
        U=get_user_model()
        self.a=U.objects.create_user(username='photo_a')
        self.b=U.objects.create_user(username='photo_b')
        Profile.objects.create(user=self.a,display_name='Alpha',avatar_id='cartoon_2')
        self.c=APIClient(); self.c.force_authenticate(self.a)
        out=io.BytesIO(); Image.new('RGB',(320,180),'red').save(out,format='PNG')
        self.data=base64.b64encode(out.getvalue()).decode()
    def upload(self):
        return self.c.post('/api/profiles/me/photo/',{'photo':self.data},format='json')
    def test_resize_and_persist(self):
        r=self.upload(); self.assertEqual(r.status_code,200)
        raw=base64.b64decode(r.data['photo_jpeg'])
        with Image.open(io.BytesIO(raw)) as im:
            self.assertEqual(im.size,(256,256)); self.assertEqual(im.format,'JPEG'); self.assertFalse(im.getexif())
        self.assertEqual(self.c.get('/api/me/').data['photo_jpeg'],r.data['photo_jpeg'])
    def test_invalid(self):
        self.upload(); old=Profile.objects.get(user=self.a).photo_jpeg
        for value in ('not base64!',base64.b64encode(b'not image').decode(),'A'*1400000):
            self.assertEqual(self.c.post('/api/profiles/me/photo/',{'photo':value},format='json').status_code,400)
        self.assertEqual(Profile.objects.get(user=self.a).photo_jpeg,old)
    def test_delete_and_avatar(self):
        self.upload(); self.assertEqual(self.c.delete('/api/profiles/me/photo/').status_code,200)
        self.assertEqual(Profile.objects.get(user=self.a).photo_jpeg,'')
        self.upload(); self.assertEqual(self.c.post('/api/avatars/me/',{'avatar_id':'cartoon_3'},format='json').status_code,200)
        self.assertEqual(Profile.objects.get(user=self.a).photo_jpeg,'')
    def test_visibility_and_block(self):
        self.upload(); self.c.force_authenticate(self.b)
        self.assertIn('photo_jpeg',self.c.get(f'/api/profiles/{self.a.pk}/').data)
        Block.objects.create(owner=self.a,target=self.b)
        self.assertEqual(self.c.get(f'/api/profiles/{self.a.pk}/').status_code,404)
        self.assertNotIn('photo_jpeg',identities([self.a.pk],self.b.pk)[self.a.pk])
    def test_auth(self):
        self.c.force_authenticate(None)
        self.assertIn(self.upload().status_code,(401,403))
