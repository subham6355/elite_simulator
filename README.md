# Elite Simulator (Captain Shield)

I made this project to understand how one failure can spread to other systems that depend on it.

You have 12 systems, like Main Power, Radar and Engine. Each one depends on some others. When you click **Induce Outage** on one system, it goes offline, and the systems connected to it turn yellow (degraded) or red (offline). You can watch it spread on the dashboard.


## What it can do

- Shows all systems as cards with a status: Online, Degraded or Offline
- Induce Outage on any system and see the failure spread
- Restore one system, or restore all of them
- Add a new system with the Deploy Node form
- Search and filter systems by name or status
- Live log of what happened
- Fleet health percentage
- Reset to the original 12 systems
- Admin page to add, edit or delete systems

## Tools used

- Python
- Django
- SQLite
- HTML, CSS and JavaScript (fetch calls to my own API)

## How it works

Every system stores the names of the systems that depend on it. When an outage starts:

1. The clicked system is set to Offline.
2. The code goes through the dependent systems level by level.
3. Each one is set to Degraded or Offline, depending on its type and what is already broken.
4. All changes are saved together, so the data never ends up half-updated.
5. The browser gets the result as JSON and updates the cards without reloading.

The main logic is in `captain_shield/cascade.py`.

## How to run it

1. Download or clone this project.
2. Open the folder in a terminal.
3. Install what it needs:

```
pip install -r requirements.txt
```

4. Create the database and add the 12 systems:

```
python manage.py migrate
python manage.py seed_nodes
```

5. Start the server:

```
python manage.py runserver
```

6. Open http://127.0.0.1:8000/ in your browser.

### Optional: admin page

```
python manage.py createsuperuser
```

Then open http://127.0.0.1:8000/admin/ and log in.

## Try this

Click **Induce Outage** on **Main Power**. Everything depends on it, so the failure should spread to all the systems.

## Project files

| File | What it does |
|---|---|
| `captain_shield/models.py` | The SystemNode table |
| `captain_shield/cascade.py` | The logic that spreads a failure |
| `captain_shield/views.py` | The API endpoints |
| `captain_shield/management/commands/seed_nodes.py` | Adds the 12 starting systems |
| `captain_shield/templates/` | The dashboard page |

## Things I want to improve

- Save the history of outages in the database
- Add a login for the dashboard
- Draw the dependencies as a graph
- Put it online

## Made by

subham6355
