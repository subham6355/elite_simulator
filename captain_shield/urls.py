from django.urls import path
from . import views

app_name = 'captain_shield'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('dashboard/', views.dashboard_view, name='dashboard_alias'),
    path('api/nodes/', views.api_get_nodes, name='api_get_nodes'),
    path('api/nodes/<int:node_id>/induce-outage/', views.api_induce_outage, name='api_induce_outage'),
    path('api/nodes/<int:node_id>/restore/', views.api_restore_node, name='api_restore_node'),
    path('api/nodes/restore-all/', views.api_restore_all, name='api_restore_all'),
    path('api/nodes/create/', views.api_create_node, name='api_create_node'),
    path('api/nodes/reset-sample/', views.api_reset_fleet, name='api_reset_fleet'),
]
