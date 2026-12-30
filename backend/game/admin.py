from django.contrib import admin
from .models import PlayerReport, AccountDeletionRequest

@admin.register(PlayerReport)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('id','reporter','subject','reason','state','created')
    list_filter = ('reason','state')
    readonly_fields = ('reporter','subject','reason','detail','created')
    def has_add_permission(self, request):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(AccountDeletionRequest)
class DeletionRequestAdmin(admin.ModelAdmin):
    list_display = ('user','state','created','updated')
    list_filter = ('state',)
    readonly_fields = ('user','state','created','updated')
    # Staff can inspect requests; this feature never claims actual erasure.
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
