from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from .models import AccountDeletionRequest, PlayerReport
from .db_safety import retry_on_database_unavailable

class ReportThrottle(UserRateThrottle):
    scope = 'player_reports'
    rate = '10/day'
    def allow_request(self, request, view):
        return request.method=='GET' or super().allow_request(request,view)

class DeletionThrottle(UserRateThrottle):
    scope = 'account_deletion'
    rate = '5/hour'
    def allow_request(self, request, view):
        return request.method=='GET' or super().allow_request(request,view)

class ReportInput(serializers.Serializer):
    user_id = serializers.IntegerField(min_value=1)
    reason = serializers.ChoiceField(choices=PlayerReport.Reason.values)
    detail = serializers.CharField(max_length=500,allow_blank=True,required=False,default='')

class DeletionInput(serializers.Serializer):
    action = serializers.ChoiceField(choices=['request','cancel'])
    password = serializers.CharField(max_length=128,write_only=True,trim_whitespace=False)
    confirmation = serializers.ChoiceField(choices=['DELETE','CANCEL'])
    def validate(self,data):
        expected='DELETE' if data['action']=='request' else 'CANCEL'
        if data['confirmation']!=expected:
            raise serializers.ValidationError({'confirmation':'Confirmation must match the requested action.'})
        return data

def validated(cls,data):
    form=cls(data=data);form.is_valid(raise_exception=True)
    return form.validated_data

def report_info(report):
    return {'id':report.pk,'user_id':report.subject_id,'reason':report.reason,
            'state':report.state,'created':report.created.isoformat()}

@api_view(['GET','POST'])
@throttle_classes([ReportThrottle])
@retry_on_database_unavailable
def reports(request):
    if request.method=='GET':
        return Response([report_info(r) for r in PlayerReport.objects.filter(reporter=request.user).order_by('-pk')[:50]])
    data=validated(ReportInput,request.data)
    if request.user.pk==data['user_id']:
        return Response({'detail':'Cannot report your own account'},status=400)
    subject=get_object_or_404(get_user_model(),pk=data['user_id'],is_active=True)
    report,created=PlayerReport.objects.get_or_create(reporter=request.user,subject=subject,
        reason=data['reason'],state=PlayerReport.State.OPEN,defaults={'detail':data['detail']})
    return Response(report_info(report),status=201 if created else 200)

def deletion_info(item):
    return {'state':item.state if item else 'none',
            'updated':item.updated.isoformat() if item else None,
            'automatic_erasure':False,
            'detail':'A pending request requires authorized review. No account or game data has been erased.'}

@api_view(['GET','POST'])
@throttle_classes([DeletionThrottle])
@retry_on_database_unavailable
def deletion_request(request):
    if request.method=='GET':
        return Response(deletion_info(AccountDeletionRequest.objects.filter(user=request.user).first()))
    data=validated(DeletionInput,request.data)
    with transaction.atomic():
        user=get_user_model().objects.select_for_update().get(pk=request.user.pk)
        if not user.check_password(data['password']):
            return Response({'detail':'Current password required'},status=403)
        item=AccountDeletionRequest.objects.filter(user=user).first()
        if data['action']=='request':
            if item is None:
                item=AccountDeletionRequest.objects.create(user=user)
            elif item.state!=AccountDeletionRequest.State.PENDING:
                item.state=AccountDeletionRequest.State.PENDING
                item.save(update_fields=['state','updated'])
        elif item and item.state==AccountDeletionRequest.State.PENDING:
            item.state=AccountDeletionRequest.State.CANCELLED
            item.save(update_fields=['state','updated'])
        return Response(deletion_info(item))
