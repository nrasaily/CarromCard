from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from .avatars import CATALOG, matching, choose
class AvatarTests(TestCase):
    def test_catalog(self):
        self.assertEqual(len(CATALOG),48)
        for style in ('male','female'):
            for age in ('young','adult','middle','senior'):
                self.assertEqual(len(matching(style,age)),5)
                self.assertIn(choose(style,age),matching(style,age))
    def test_save(self):
        u=get_user_model().objects.create_user(username='avatar_test',password='Test-avatar-901!')
        c=APIClient(); c.force_authenticate(u)
        self.assertEqual(c.post('/api/avatars/me/',{'avatar_id':'male_senior_2'},format='json').status_code,200)
        self.assertEqual(c.get('/api/me/').data['avatar_id'],'male_senior_2')
        self.assertEqual(c.post('/api/avatars/me/',{'avatar_id':'bad'},format='json').status_code,400)
        self.assertEqual(c.get('/api/me/').data['avatar_id'],'male_senior_2')
    def test_register(self):
        c=APIClient(); r=c.post('/api/auth/register/',{'username':'new_avatar_user','password':'Strong-unique-985!','display_name':'New','avatar_style':'female','avatar_age':'senior'},format='json')
        self.assertEqual(r.status_code,201)
        from .models import Profile
        self.assertIn(Profile.objects.get(user__username='new_avatar_user').avatar_id,matching('female','senior'))
