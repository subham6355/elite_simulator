# CAPTAIN SHIELD: Operational Command Center

A high-performance full-stack Django application engineered to simulate, monitor, and visualize cascading infrastructure failures across interconnected defense systems in real time.

---

## Key Features

1. **SystemNode Architecture (SQLite Database)**:
   - Tracks operational infrastructure with `node_name`, `node_type`, `health_status` (`Online`, `Degraded`, `Offline`), and `dependent_nodes`.
   - Handles both comma-separated and JSON formats for downstream dependency declaration.

2. **Recursive Python Cascading Failure Engine**:
   - When an outage is induced on any node, it immediately transitions to `Offline`.
   - Traverses downstream dependency chains via breadth-first search with loop/cycle prevention.
   - Calculates cascading impacts:
     - Nodes explicitly marked with severe coupling or critical subsystem types transition to `Offline` (Red).
     - Nodes dependent on failed systems or running on emergency reserves degrade to `Degraded` (Yellow).
     - Compounding failures (e.g., node was already `Degraded` when another upstream parent fails) escalate to `Offline` (Red).
   - Atomically updates and persists all changes directly to the SQLite database.

3. **Stunning Single-Page Command Dashboard**:
   - Massive professional header reading: **"CAPTAIN SHIELD: Operational Command Center"**.
   - Built with Tailwind CSS via CDN and custom tactical cyber-grid aesthetics.
   - Live telemetry counters: Total Nodes, Online Nodes (Green), Degraded Nodes (Yellow), Offline Nodes (Red), and Fleet Health Percentage.
   - Live UTC & local mission clock.
   - Interactive system cards with real-time status pills, pulsing radar pings, and cascading dependency previews.

4. **Pure Vanilla JavaScript (Zero Page Refresh)**:
   - When **"Induce Outage"** is clicked, an asynchronous `fetch` request is dispatched to `/api/nodes/<id>/induce-outage/`.
   - Receives the affected nodes payload and dynamically transforms card borders, glows, status badges, and dots to **Red** (`Offline`) or **Yellow** (`Degraded`) instantly.
   - Synthesizes tactical audio alerts using the Web Audio API.
   - Real-time audit log stream documenting ground zero and multi-hop cascading failures.
   - Global **"Restore All Systems"** and **"Simulate Reactor Breach"** command buttons.

---

## Quick Start

### 1. Requirements
Ensure Python 3.10+ and Django are available:
```bash
pip install -r requirements.txt
```

### 2. Apply Migrations & Seed Fleet
```bash
python manage.py migrate
python manage.py seed_nodes
```

### 3. Run Development Server
```bash
python manage.py runserver
```
Open your browser and navigate to:
```
http://127.0.0.1:8000/
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Single-page command center dashboard |
| `GET` | `/api/nodes/` | Fetch current status of all nodes & fleet metrics |
| `POST` | `/api/nodes/<id>/induce-outage/` | Induce outage & calculate cascading failure |
| `POST` | `/api/nodes/<id>/restore/` | Restore an individual node to Online |
| `POST` | `/api/nodes/restore-all/` | Restore all nodes to Online |
| `POST` | `/api/nodes/create/` | Dynamically register a new node |
| `POST` | `/api/nodes/reset-sample/` | Reset nodes to default sample fleet |

---

## Running Automated Tests
```bash
python manage.py test
```
All unit and integration tests verify model constraints, cascading failure calculations, cycle safety, and HTTP API endpoints.
