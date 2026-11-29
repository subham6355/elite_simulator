import json
from django.db import models


class SystemNode(models.Model):
    """
    Model representing an operational infrastructure node in Captain Shield.
    Tracks node type, health status, and downstream dependent nodes that suffer
    cascading failures when this node encounters an outage.
    """
    class HealthStatus(models.TextChoices):
        ONLINE = 'Online', 'Online'
        DEGRADED = 'Degraded', 'Degraded'
        OFFLINE = 'Offline', 'Offline'

    node_name = models.CharField(
        max_length=150,
        unique=True,
        help_text="Unique name/identifier of the operational node."
    )
    node_type = models.CharField(
        max_length=100,
        help_text="Classification of the node (e.g., Core Reactor, Quantum AI, Shield Emitter)."
    )
    health_status = models.CharField(
        max_length=20,
        choices=HealthStatus.choices,
        default=HealthStatus.ONLINE,
        help_text="Operational health status: Online, Degraded, or Offline."
    )
    dependent_nodes = models.TextField(
        blank=True,
        default='',
        help_text="Text field listing dependent nodes affected by this node's outage (comma-separated or JSON list)."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id']
        verbose_name = 'System Node'
        verbose_name_plural = 'System Nodes'

    def __str__(self):
        return f"{self.node_name} [{self.node_type}] - {self.health_status}"

    def get_dependent_node_names(self):
        """
        Parses the dependent_nodes text field into a list of clean node name strings.
        Supports comma-separated strings, newline-separated strings, and JSON arrays.
        """
        raw = (self.dependent_nodes or '').strip()
        if not raw:
            return []

        # Try JSON format first
        if raw.startswith('[') and raw.endswith(']'):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            except json.JSONDecodeError:
                pass

        # Fallback to comma/newline-separated format
        results = []
        normalized = raw.replace('\n', ',').replace(';', ',')
        for item in normalized.split(','):
            clean_item = item.strip()
            if clean_item:
                results.append(clean_item)
        return results

    def to_dict(self):
        """
        Serializes the model into a dictionary suitable for JSON responses.
        """
        return {
            'id': self.id,
            'node_name': self.node_name,
            'node_type': self.node_type,
            'health_status': self.health_status,
            'dependent_nodes': self.dependent_nodes,
            'dependent_node_list': self.get_dependent_node_names(),
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
