import logging
import re
from typing import Dict, List, Optional, Set, Tuple
from django.db import transaction
from .models import SystemNode

logger = logging.getLogger(__name__)


def parse_dependency_entry(entry: str) -> Tuple[str, Optional[str]]:
    """
    Parses a single dependency entry, extracting the node name and any optional
    explicit status override like 'Node Name (Offline)' or 'Node Name:Degraded'.
    Returns (cleaned_node_name, explicit_status_or_None).
    """
    entry = entry.strip()
    if not entry:
        return '', None

    # Check for format "Node Name (Offline)" or "Node Name (Degraded)"
    parenthesis_match = re.match(r'^(.*?)\s*\((Online|Degraded|Offline)\)$', entry, re.IGNORECASE)
    if parenthesis_match:
        name = parenthesis_match.group(1).strip()
        status_raw = parenthesis_match.group(2).capitalize()
        return name, status_raw

    # Check for format "Node Name:Offline" or "Node Name:Degraded"
    colon_match = re.match(r'^(.*?)\s*:\s*(Online|Degraded|Offline)$', entry, re.IGNORECASE)
    if colon_match:
        name = colon_match.group(1).strip()
        status_raw = colon_match.group(2).capitalize()
        return name, status_raw

    return entry, None


def get_system_summary(all_nodes: List[SystemNode] = None) -> Dict:
    """
    Calculates summary metrics for all nodes in the system.
    """
    if all_nodes is None:
        all_nodes = list(SystemNode.objects.all())

    total = len(all_nodes)
    online_count = sum(1 for n in all_nodes if n.health_status == SystemNode.HealthStatus.ONLINE)
    degraded_count = sum(1 for n in all_nodes if n.health_status == SystemNode.HealthStatus.DEGRADED)
    offline_count = sum(1 for n in all_nodes if n.health_status == SystemNode.HealthStatus.OFFLINE)

    health_percentage = 0
    if total > 0:
        # Online counts as 100%, Degraded as 50%, Offline as 0%
        score = (online_count * 100) + (degraded_count * 50)
        health_percentage = round(score / total)

    return {
        'total': total,
        'online': online_count,
        'degraded': degraded_count,
        'offline': offline_count,
        'health_percentage': health_percentage,
    }


def induce_node_outage(target_node_id: int) -> Dict:
    """
    Induces an outage on the target node and calculates cascading failures
    for any nodes listed in its dependent_nodes recursively.
    
    Persists all status changes to the SQLite database.
    
    Cascading Rules:
    1. The target node transitions immediately to 'Offline'.
    2. Any node listed in its dependent_nodes is evaluated:
       - If explicitly formatted with status (e.g. 'Node (Offline)' or 'Node (Degraded)'),
         that target status is honored.
       - If the dependent was already 'Degraded', another upstream loss knocks it to 'Offline'.
       - If the dependent node is a tightly coupled or critical node type (e.g., Shields,
         Weapons Grid, Primary Relays) or has all known upstream dependencies Offline,
         it updates to 'Offline'.
       - Otherwise, it updates to 'Degraded'.
    3. If any dependent node updates to 'Offline' or 'Degraded', the cascade propagates
       further down to its own dependent_nodes using a queue with cycle prevention.
    4. All changes are saved to the SQLite database inside an atomic transaction.
    """
    with transaction.atomic():
        # Load all nodes from SQLite database for fast graph lookup and consistency
        nodes_qs = SystemNode.objects.select_for_update().all()
        all_nodes = list(nodes_qs)
        
        # Build lookup tables
        by_id: Dict[int, SystemNode] = {n.id: n for n in all_nodes}
        by_name: Dict[str, SystemNode] = {n.node_name.strip().lower(): n for n in all_nodes}

        target_node = by_id.get(target_node_id)
        if not target_node:
            raise ValueError(f"SystemNode with id {target_node_id} does not exist.")

        # Build reverse dependency graph (parent -> children) and (child -> parents)
        downstream_map: Dict[int, List[Tuple[SystemNode, Optional[str]]]] = {n.id: [] for n in all_nodes}
        upstream_map: Dict[int, List[int]] = {n.id: [] for n in all_nodes}

        for n in all_nodes:
            raw_entries = n.get_dependent_node_names()
            for entry in raw_entries:
                dep_name, explicit_status = parse_dependency_entry(entry)
                # Find matching dependent node
                dep_obj = by_name.get(dep_name.lower())
                if not dep_obj:
                    # Try finding by numeric id if dep_name is digits
                    if dep_name.isdigit():
                        dep_obj = by_id.get(int(dep_name))
                if dep_obj and dep_obj.id != n.id:
                    downstream_map[n.id].append((dep_obj, explicit_status))
                    upstream_map[dep_obj.id].append(n.id)

        # Track status changes during cascade: node_id -> {node, prev_status, new_status, reason, depth}
        affected: Dict[int, Dict] = {}

        # 1. Update the target node itself to Offline
        prev_target_status = target_node.health_status
        target_node.health_status = SystemNode.HealthStatus.OFFLINE
        target_node.save(update_fields=['health_status', 'updated_at'])

        affected[target_node.id] = {
            'id': target_node.id,
            'node_name': target_node.node_name,
            'node_type': target_node.node_type,
            'previous_status': prev_target_status,
            'health_status': SystemNode.HealthStatus.OFFLINE,
            'color': 'red',
            'reason': 'Manual Outage Induced (Ground Zero)',
            'cascade_depth': 0,
        }

        # 2. Breadth-First Cascade Propagation Queue
        # Queue item: (node_id, depth, trigger_node_name, trigger_status)
        queue: List[Tuple[int, int, str, str]] = [(target_node.id, 0, target_node.node_name, SystemNode.HealthStatus.OFFLINE)]
        visited_transitions: Set[Tuple[int, str]] = set()

        while queue:
            current_id, depth, parent_name, parent_status = queue.pop(0)

            for dep_node, explicit_status in downstream_map.get(current_id, []):
                old_status = dep_node.health_status
                
                # Determine new status for dependent node
                new_status = None
                reason = ""

                if explicit_status in [SystemNode.HealthStatus.OFFLINE, SystemNode.HealthStatus.DEGRADED]:
                    new_status = explicit_status
                    reason = f"Cascading Failure: Explicitly designated as {new_status} via {parent_name}"
                else:
                    # Dynamic cascade calculation
                    if old_status == SystemNode.HealthStatus.DEGRADED:
                        # Already degraded, worsening cascade knocks it offline
                        new_status = SystemNode.HealthStatus.OFFLINE
                        reason = f"Compounding Failure: System was Degraded; loss of upstream '{parent_name}' forced complete shutdown"
                    elif old_status == SystemNode.HealthStatus.ONLINE:
                        # Check critical node types or parent outage ratio
                        critical_keywords = ['shield', 'defense', 'emitter', 'relay', 'power', 'matrix', 'cannon', 'propulsion']
                        is_critical_type = any(kw in dep_node.node_type.lower() for kw in critical_keywords)

                        # Check how many known parents are offline
                        parents = upstream_map.get(dep_node.id, [])
                        offline_parents = [p for p in parents if by_id[p].health_status == SystemNode.HealthStatus.OFFLINE]
                        
                        if is_critical_type and len(offline_parents) >= 1 and depth == 0:
                            # Direct high-impact dependent fails completely
                            new_status = SystemNode.HealthStatus.OFFLINE
                            reason = f"Direct Cascading Failure: Critical subsystem knocked Offline by failure of '{parent_name}'"
                        elif len(parents) > 1 and len(offline_parents) == len(parents):
                            # All parents are dead
                            new_status = SystemNode.HealthStatus.OFFLINE
                            reason = f"Total Dependency Collapse: All upstream provider nodes are Offline"
                        else:
                            # Standard degradation
                            new_status = SystemNode.HealthStatus.DEGRADED
                            reason = f"Cascading Degradation: Performance degraded due to outage in upstream '{parent_name}'"
                    elif old_status == SystemNode.HealthStatus.OFFLINE:
                        # Already offline, cannot degrade further
                        new_status = None

                # Apply transition if state worsened
                if new_status and new_status != old_status:
                    transition_key = (dep_node.id, new_status)
                    if transition_key not in visited_transitions:
                        visited_transitions.add(transition_key)

                        dep_node.health_status = new_status
                        dep_node.save(update_fields=['health_status', 'updated_at'])

                        color = 'red' if new_status == SystemNode.HealthStatus.OFFLINE else 'yellow'

                        affected[dep_node.id] = {
                            'id': dep_node.id,
                            'node_name': dep_node.node_name,
                            'node_type': dep_node.node_type,
                            'previous_status': old_status,
                            'health_status': new_status,
                            'color': color,
                            'reason': reason,
                            'cascade_depth': depth + 1,
                        }

                        # Enqueue further propagation if this node is now offline or degraded
                        queue.append((dep_node.id, depth + 1, dep_node.node_name, new_status))

        # Re-fetch or refresh nodes list for complete response
        refreshed_nodes = list(SystemNode.objects.all())
        summary = get_system_summary(refreshed_nodes)

        return {
            'success': True,
            'target_node': affected[target_node.id],
            'affected_nodes': list(affected.values()),
            'affected_count': len(affected),
            'system_summary': summary,
            'all_nodes': [n.to_dict() for n in refreshed_nodes],
        }


def restore_single_node(node_id: int) -> Dict:
    """
    Restores an individual node to Online status.
    """
    with transaction.atomic():
        node = SystemNode.objects.select_for_update().get(id=node_id)
        prev = node.health_status
        node.health_status = SystemNode.HealthStatus.ONLINE
        node.save(update_fields=['health_status', 'updated_at'])

        all_nodes = list(SystemNode.objects.all())
        summary = get_system_summary(all_nodes)

        return {
            'success': True,
            'restored_node': {
                'id': node.id,
                'node_name': node.node_name,
                'node_type': node.node_type,
                'previous_status': prev,
                'health_status': SystemNode.HealthStatus.ONLINE,
                'color': 'green',
                'reason': 'Node manually restored to Online',
            },
            'system_summary': summary,
            'all_nodes': [n.to_dict() for n in all_nodes],
        }


def restore_all_nodes() -> Dict:
    """
    Restores all system nodes in the SQLite database to Online status.
    """
    with transaction.atomic():
        SystemNode.objects.all().update(health_status=SystemNode.HealthStatus.ONLINE)
        all_nodes = list(SystemNode.objects.all())
        summary = get_system_summary(all_nodes)

        return {
            'success': True,
            'message': 'All operational nodes have been restored to Online status.',
            'system_summary': summary,
            'all_nodes': [n.to_dict() for n in all_nodes],
        }
