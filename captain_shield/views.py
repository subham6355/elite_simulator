import json
import logging
from django.shortcuts import render
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_exempt
from django.views.decorators.http import require_http_methods
from .models import SystemNode
from .cascade import (
    induce_node_outage,
    restore_single_node,
    restore_all_nodes,
    get_system_summary,
)

logger = logging.getLogger(__name__)


@ensure_csrf_cookie
def dashboard_view(request):
    """
    Renders the Captain Shield Operational Command Center single-page dashboard.
    """
    nodes = list(SystemNode.objects.all())
    summary = get_system_summary(nodes)
    context = {
        'nodes': nodes,
        'summary': summary,
        'nodes_json': json.dumps([n.to_dict() for n in nodes]),
    }
    return render(request, 'captain_shield/index.html', context)


@require_http_methods(["GET"])
def api_get_nodes(request):
    """
    Returns current status of all operational nodes and system summary metrics.
    """
    nodes = list(SystemNode.objects.all())
    summary = get_system_summary(nodes)
    return JsonResponse({
        'success': True,
        'nodes': [n.to_dict() for n in nodes],
        'system_summary': summary,
    })


@csrf_exempt
@require_http_methods(["POST"])
def api_induce_outage(request, node_id):
    """
    Induces an outage on the specified node and calculates cascading failures,
    updating affected dependent nodes to Offline or Degraded in the SQLite database.
    """
    try:
        result = induce_node_outage(node_id)
        return JsonResponse(result)
    except SystemNode.DoesNotExist:
        return JsonResponse({'success': False, 'error': f"Node with ID {node_id} not found."}, status=404)
    except Exception as e:
        logger.exception("Error inducing outage for node %s", node_id)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def api_restore_node(request, node_id):
    """
    Restores an individual node back to Online status in the SQLite database.
    """
    try:
        result = restore_single_node(node_id)
        return JsonResponse(result)
    except SystemNode.DoesNotExist:
        return JsonResponse({'success': False, 'error': f"Node with ID {node_id} not found."}, status=404)
    except Exception as e:
        logger.exception("Error restoring node %s", node_id)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def api_restore_all(request):
    """
    Restores all system nodes to Online status in the SQLite database.
    """
    try:
        result = restore_all_nodes()
        return JsonResponse(result)
    except Exception as e:
        logger.exception("Error restoring all nodes")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def api_create_node(request):
    """
    Creates a new operational SystemNode in the SQLite database.
    """
    try:
        data = json.loads(request.body.decode('utf-8'))
        node_name = data.get('node_name', '').strip()
        node_type = data.get('node_type', '').strip()
        health_status = data.get('health_status', SystemNode.HealthStatus.ONLINE)
        dependent_nodes = data.get('dependent_nodes', '').strip()

        if not node_name or not node_type:
            return JsonResponse({'success': False, 'error': 'node_name and node_type are required.'}, status=400)

        if SystemNode.objects.filter(node_name__iexact=node_name).exists():
            return JsonResponse({'success': False, 'error': f"Node with name '{node_name}' already exists."}, status=400)

        node = SystemNode.objects.create(
            node_name=node_name,
            node_type=node_type,
            health_status=health_status,
            dependent_nodes=dependent_nodes,
        )

        all_nodes = list(SystemNode.objects.all())
        summary = get_system_summary(all_nodes)

        return JsonResponse({
            'success': True,
            'node': node.to_dict(),
            'system_summary': summary,
            'all_nodes': [n.to_dict() for n in all_nodes],
        })
    except json.JSONDecodeError:
        return HttpResponseBadRequest("Invalid JSON")
    except Exception as e:
        logger.exception("Error creating node")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def api_reset_fleet(request):
    """
    Resets the database back to standard sample command center nodes.
    """
    try:
        from .management.commands.seed_nodes import Command as SeedCommand
        cmd = SeedCommand()
        cmd.handle(clear=True)

        all_nodes = list(SystemNode.objects.all())
        summary = get_system_summary(all_nodes)

        return JsonResponse({
            'success': True,
            'message': 'Fleet successfully reset to default sample configuration.',
            'system_summary': summary,
            'all_nodes': [n.to_dict() for n in all_nodes],
        })
    except Exception as e:
        logger.exception("Error resetting fleet")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
