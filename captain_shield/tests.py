import json
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import SystemNode
from .cascade import induce_node_outage, restore_single_node, restore_all_nodes


class SystemNodeModelTests(TestCase):
    def test_create_system_node(self):
        node = SystemNode.objects.create(
            node_name="Shield Generator Alpha",
            node_type="Defense Subsystem",
            health_status=SystemNode.HealthStatus.ONLINE,
            dependent_nodes="Sensor Array, Turret Grid Beta",
        )
        self.assertEqual(node.node_name, "Shield Generator Alpha")
        self.assertEqual(node.node_type, "Defense Subsystem")
        self.assertEqual(node.health_status, "Online")
        self.assertEqual(node.get_dependent_node_names(), ["Sensor Array", "Turret Grid Beta"])

    def test_json_dependent_nodes_parsing(self):
        node = SystemNode.objects.create(
            node_name="Comms Hub",
            node_type="Communication",
            health_status=SystemNode.HealthStatus.ONLINE,
            dependent_nodes='["Relay 1", "Relay 2"]',
        )
        self.assertEqual(node.get_dependent_node_names(), ["Relay 1", "Relay 2"])


class CascadingFailureLogicTests(TestCase):
    def setUp(self):
        # Create a hierarchy of nodes
        # Reactor -> Shield -> Hull Polarizer
        #         -> Comms Relay
        self.reactor = SystemNode.objects.create(
            node_name="Primary Fusion Reactor",
            node_type="Core Energy",
            health_status=SystemNode.HealthStatus.ONLINE,
            dependent_nodes="Shield Matrix, Long Range Comms",
        )
        self.shield = SystemNode.objects.create(
            node_name="Shield Matrix",
            node_type="Energy Shield Grid",
            health_status=SystemNode.HealthStatus.ONLINE,
            dependent_nodes="Hull Polarizer",
        )
        self.comms = SystemNode.objects.create(
            node_name="Long Range Comms",
            node_type="Telemetry",
            health_status=SystemNode.HealthStatus.ONLINE,
            dependent_nodes="",
        )
        self.hull = SystemNode.objects.create(
            node_name="Hull Polarizer",
            node_type="Structural Armor",
            health_status=SystemNode.HealthStatus.ONLINE,
            dependent_nodes="",
        )

    def test_cascading_failure_propagation(self):
        # Induce outage on reactor
        result = induce_node_outage(self.reactor.id)
        self.assertTrue(result['success'])

        # Reactor must be Offline in SQLite database
        self.reactor.refresh_from_db()
        self.assertEqual(self.reactor.health_status, SystemNode.HealthStatus.OFFLINE)

        # Dependent nodes must have updated in SQLite database to Offline or Degraded
        self.shield.refresh_from_db()
        self.comms.refresh_from_db()
        self.hull.refresh_from_db()

        self.assertIn(self.shield.health_status, [SystemNode.HealthStatus.OFFLINE, SystemNode.HealthStatus.DEGRADED])
        self.assertIn(self.comms.health_status, [SystemNode.HealthStatus.OFFLINE, SystemNode.HealthStatus.DEGRADED])
        self.assertIn(self.hull.health_status, [SystemNode.HealthStatus.OFFLINE, SystemNode.HealthStatus.DEGRADED])

        # Colors must be red or yellow
        colors = {node_dict['node_name']: node_dict['color'] for node_dict in result['affected_nodes']}
        self.assertEqual(colors[self.reactor.node_name], 'red')
        for node_dict in result['affected_nodes']:
            self.assertIn(node_dict['color'], ['red', 'yellow'])

    def test_cycle_resilience(self):
        # A depends on B and B depends on A
        node_a = SystemNode.objects.create(
            node_name="Node A",
            node_type="Coupled System",
            health_status=SystemNode.HealthStatus.ONLINE,
            dependent_nodes="Node B",
        )
        node_b = SystemNode.objects.create(
            node_name="Node B",
            node_type="Coupled System",
            health_status=SystemNode.HealthStatus.ONLINE,
            dependent_nodes="Node A",
        )
        # Should not get into infinite loop
        result = induce_node_outage(node_a.id)
        self.assertTrue(result['success'])

    def test_restore_all_nodes(self):
        induce_node_outage(self.reactor.id)
        res = restore_all_nodes()
        self.assertTrue(res['success'])

        for node in SystemNode.objects.all():
            self.assertEqual(node.health_status, SystemNode.HealthStatus.ONLINE)


class DashboardViewAndApiTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.node = SystemNode.objects.create(
            node_name="Laser Array",
            node_type="Offensive Grid",
            health_status=SystemNode.HealthStatus.ONLINE,
            dependent_nodes="",
        )

    def test_dashboard_page_renders_header(self):
        response = self.client.get(reverse('captain_shield:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "CAPTAIN SHIELD: Operational Command Center")
        self.assertContains(response, "Induce Outage")
        self.assertContains(response, "Laser Array")

    def test_api_induce_outage_endpoint(self):
        url = reverse('captain_shield:api_induce_outage', kwargs={'node_id': self.node.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['target_node']['health_status'], 'Offline')
        self.assertEqual(data['target_node']['color'], 'red')

    def test_api_restore_node_endpoint(self):
        self.node.health_status = SystemNode.HealthStatus.OFFLINE
        self.node.save()

        url = reverse('captain_shield:api_restore_node', kwargs={'node_id': self.node.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.node.refresh_from_db()
        self.assertEqual(self.node.health_status, SystemNode.HealthStatus.ONLINE)

    def test_api_restore_all_endpoint(self):
        self.node.health_status = SystemNode.HealthStatus.OFFLINE
        self.node.save()

        url = reverse('captain_shield:api_restore_all')
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.node.refresh_from_db()
        self.assertEqual(self.node.health_status, SystemNode.HealthStatus.ONLINE)

    def test_anonymous_user_cannot_see_admin_buttons(self):
        response = self.client.get(reverse('captain_shield:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'DEPLOY NODE')
        self.assertNotContains(response, 'btn-open-modal')
        self.assertNotContains(response, 'SIMULATE REACTOR BREACH')
        self.assertNotContains(response, 'btn-breach-sim')
        self.assertNotContains(response, 'RESTORE NODE')
        self.assertNotContains(response, 'data-action="restore-node"')

    def test_regular_user_cannot_see_admin_buttons(self):
        regular_user = User.objects.create_user(username='cadet', password='password123')
        self.client.force_login(regular_user)
        response = self.client.get(reverse('captain_shield:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'DEPLOY NODE')
        self.assertNotContains(response, 'btn-open-modal')
        self.assertNotContains(response, 'SIMULATE REACTOR BREACH')
        self.assertNotContains(response, 'btn-breach-sim')
        self.assertNotContains(response, 'RESTORE NODE')
        self.assertNotContains(response, 'data-action="restore-node"')

    def test_superuser_can_see_admin_buttons(self):
        admin_user = User.objects.create_superuser(username='captain', password='password123', email='captain@shield.org')
        self.client.force_login(admin_user)
        response = self.client.get(reverse('captain_shield:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'DEPLOY NODE')
        self.assertContains(response, 'btn-open-modal')
        self.assertContains(response, 'SIMULATE REACTOR BREACH')
        self.assertContains(response, 'btn-breach-sim')
        self.assertContains(response, 'RESTORE NODE')
        self.assertContains(response, 'data-action="restore-node"')
