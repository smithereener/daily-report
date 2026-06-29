#!/usr/bin/env python3
"""Merge spoken tasks from the latest daily report into tasks.json.
New tasks get auto-generated SPOKEN-NNN IDs.
Existing tasks get their progress/status updated by name match."""
import json, glob, os, sys

def load_json(path):
    with open(path) as f:
        return json.load(f)

def save_json(path, data):
    with open(path, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# Find latest daily
dailies = sorted(glob.glob('data/daily/*.json'))
if not dailies:
    print('No daily reports found')
    sys.exit(0)

latest_daily_path = dailies[-1]
daily = load_json(latest_daily_path)
tasks_from_speech = daily.get('tasks', [])
date = daily.get('date', '')

if not tasks_from_speech:
    print(f'{latest_daily_path}: no tasks found, nothing to merge')
    sys.exit(0)

# Load current tasks.json
tasks_data = load_json('data/tasks/tasks.json')
all_tasks = tasks_data['tasks']

# Find max spoken ID for generating new ones
spoken_ids = [int(t['id'].split('-')[1]) for t in all_tasks if t['id'].startswith('SPOKEN-') and t['id'].split('-')[1].isdigit()]
next_id = max(spoken_ids) + 1 if spoken_ids else 1

# Build name->task lookup from existing tasks
def normalize(name):
    """Normalize task name for fuzzy matching"""
    return name.lower().strip().replace('-', ' ').replace('_', ' ')

existing_by_normalized = {}
for t in all_tasks:
    key = normalize(t['name'])
    existing_by_normalized[key] = t

stats = {'new': 0, 'updated': 0, 'skipped': 0}

for st in tasks_from_speech:
    name = st.get('name', '').strip()
    if not name:
        stats['skipped'] += 1
        continue
    
    name_key = normalize(name)
    
    # Try to find a match in existing tasks
    matched_task = None
    matched_key = None
    
    # Exact normalized match
    if name_key in existing_by_normalized:
        matched_task = existing_by_normalized[name_key]
        matched_key = name_key
    else:
        # Partial match: check if this name contains or is contained by any existing name
        for ek, et in existing_by_normalized.items():
            if name_key in ek or ek in name_key:
                matched_task = et
                matched_key = ek
                break
    
    if matched_task:
        # Update existing task
        changed = False
        if st.get('status') and st['status'] != 'no_update':
            matched_task['status'] = st['status']
            changed = True
        if st.get('progress'):
            matched_task['progress'] = st['progress']
            changed = True
        if st.get('plan'):
            matched_task['plan'] = st['plan']
            changed = True
        if st.get('blocks'):
            matched_task['blocks'] = st['blocks']
            changed = True
        
        stats['updated'] += 1
        if changed:
            print(f'  Updated: {matched_task.get("id", "?")} - {name}')
    else:
        # New task - add it
        new_id = f'SPOKEN-{next_id:03d}'
        next_id += 1
        
        new_task = {
            'id': new_id,
            'name': name,
            'category': st.get('category', 'Other'),
            'status': st.get('status', 'active'),
            'priority': st.get('priority', 'high'),
            'created': date,
            'source': 'spoken',
            'progress': st.get('progress', ''),
        }
        if st.get('blocks'):
            new_task['blocks'] = st['blocks']
        if st.get('plan'):
            new_task['plan'] = st['plan']
        
        all_tasks.append(new_task)
        stats['new'] += 1
        print(f'  Added: {new_id} - {name}')

# Update counts and save
active_count = len([t for t in all_tasks if t.get('status') not in ('done', 'no_update')])
done_count = len([t for t in all_tasks if t.get('status') == 'done'])

tasks_data['task_count'] = {
    'active': active_count,
    'done': done_count,
    'total': len(all_tasks)
}
tasks_data['last_updated'] = date

save_json('data/tasks/tasks.json', tasks_data)

print(f'\nStats: {stats["new"]} new, {stats["updated"]} updated, {stats["skipped"]} skipped')
print(f'tasks.json now has {len(all_tasks)} total tasks ({active_count} active, {done_count} done)')
