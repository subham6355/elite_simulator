from django.contrib import admin
from .models import SystemNode


@admin.register(SystemNode)
class SystemNodeAdmin(admin.ModelAdmin):
    list_display = ('node_name', 'node_type', 'health_status', 'updated_at')
    list_filter = ('health_status', 'node_type')
    search_fields = ('node_name', 'node_type', 'dependent_nodes')
