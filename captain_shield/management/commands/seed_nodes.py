from django.core.management.base import BaseCommand
from captain_shield.models import SystemNode


SAMPLE_NODES = [
    {
        'node_name': 'Main Power',
        'node_type': 'Fusion Power Generator',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': 'Main Computer, Shield Control, Engine',
    },
    {
        'node_name': 'Main Computer',
        'node_type': 'Autonomous Cyber-Tactics',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': 'Radar, Defense Guns, Communication',
    },
    {
        'node_name': 'Shield Control',
        'node_type': 'Energy Shield Matrix',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': 'Front Shield (Offline), Back Shield (Offline)',
    },
    {
        'node_name': 'Radar',
        'node_type': 'Long-Range Sensor Array',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': 'Turret Guns',
    },
    {
        'node_name': 'Defense Guns',
        'node_type': 'Automated Point Defense',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': 'Gun Battery',
    },
    {
        'node_name': 'Communication',
        'node_type': 'Fleet Subspace Comms',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': 'Command Link',
    },
    {
        'node_name': 'Front Shield',
        'node_type': 'Defensive Energy Shield',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': '',
    },
    {
        'node_name': 'Back Shield',
        'node_type': 'Defensive Energy Shield',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': '',
    },
    {
        'node_name': 'Engine',
        'node_type': 'Ion Thruster Array',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': '',
    },
    {
        'node_name': 'Turret Guns',
        'node_type': 'Point-Defense Turrets',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': '',
    },
    {
        'node_name': 'Gun Battery',
        'node_type': 'Capacitor Bank Subsystem',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': '',
    },
    {
        'node_name': 'Command Link',
        'node_type': 'Subspace Telemetry Hub',
        'health_status': SystemNode.HealthStatus.ONLINE,
        'dependent_nodes': '',
    },
]


class Command(BaseCommand):
    help = 'Seeds sample operational infrastructure nodes for Captain Shield Command Center'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing nodes before seeding',
        )

    def handle(self, *args, **options):
        if options['clear']:
            deleted_count, _ = SystemNode.objects.all().delete()
            self.stdout.write(self.style.WARNING(f"Cleared {deleted_count} existing nodes."))

        created_count = 0
        updated_count = 0

        for item in SAMPLE_NODES:
            node, created = SystemNode.objects.update_or_create(
                node_name=item['node_name'],
                defaults={
                    'node_type': item['node_type'],
                    'health_status': item['health_status'],
                    'dependent_nodes': item['dependent_nodes'],
                }
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded Captain Shield nodes: {created_count} created, {updated_count} updated."
            )
        )
