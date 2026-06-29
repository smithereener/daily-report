import json

def load_tasks():
    with open('data/tasks/tasks.json') as f:
        return json.load(f)

def load_eng():
    with open('data/english/english_progress.json') as f:
        return json.load(f)

def load_dailies():
    import glob
    dailies = []
    for f in sorted(glob.glob('data/daily/*.json')):
        with open(f) as fh:
            dailies.append(json.load(fh))
    return dailies

def esc(s):
    return s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;').replace("'",'&#39;')

def status_color(s):
    return {'active':'#22c55e','blocked':'#ef4444','completed':'#3b82f6','done':'#3b82f6','backlog':'#a3a3a3','postponed':'#f59e0b','no_update':'#a3a3a3','pending':'#f59e0b'}.get(s,'#a3a3a3')

def priority_color(p):
    return {'critical':'#ef4444','high':'#f97316','medium':'#eab308','low':'#a3a3a3'}.get(p,'#a3a3a3')

def priority_label(p):
    return {'critical':'Critical','high':'High','medium':'Medium','low':'Backlog'}.get(p,p)

from datetime import date; today = date.today().isoformat()
tasks_data = load_tasks()
eng_data = load_eng()
dailies = load_dailies()

active_tasks = [t for t in tasks_data['tasks'] if t.get('status') in ('active','backlog')]
done_count = len([t for t in tasks_data['tasks'] if t.get('status') == 'done'])
backlog_tasks = [t for t in active_tasks if t.get('status') == 'backlog']
critical = [t for t in active_tasks if t.get('priority') == 'critical' and t.get('status') != 'backlog']
high = [t for t in active_tasks if t.get('priority') == 'high' and t.get('status') != 'backlog']
medium = [t for t in active_tasks if t.get('priority') == 'medium' and t.get('status') != 'backlog']

# Aggregate history by unique date
from collections import OrderedDict
hist_map = OrderedDict()
for h in eng_data['history']:
    d = h['date']
    if d not in hist_map:
        hist_map[d] = []
    hist_map[d].append(h['overall'])
hist_agg = []
for d, vals in hist_map.items():
    avg = round(sum(vals)/len(vals), 1)
    hist_agg.append((d, avg))

# Check-in timeline
checkins = []
for d in dailies:
    date = d['date']
    has_eng = d.get('english_practice', True)
    score = d.get('english_score', {})
    overall = score.get('overall', 'N/A') if has_eng else '—'
    tasks_count = len(d['tasks'])
    note = d.get('note', '')
    checkins.append((date, has_eng, overall, tasks_count, note))

# Error trend data
error_counts = {}
for d in dailies:
    for c in d.get('english_corrections', []):
        t = c.get('type', 'other')
        error_counts[t] = error_counts.get(t, 0) + 1
sorted_errors = sorted(error_counts.items(), key=lambda x: -x[1])[:6]

# Recommendations based on top errors
tips_by_type = {
    'past_tense': '每天说之前想一下动作是否已完成 → 已完成就用过去式。多练习不规则动词表。',
    'word_choice': '技术术语逐个攻克：每天读3个术语发音（SOC, firehose, Ambience）。可以录下来自己听。',
    'missing_verb': '每次说完检查：这句话有动词吗？主语+动词是最基本的句子骨架。',
    'article': 'a/an/the规则：单数可数名词前一定要加冠词，泛指用a/an，特指用the。',
    'preposition': '注意固定搭配：email someone (不加to), contact someone (不加to), focus on, depend on。',
    'plural': '名词复数加s是英文最基础的习惯，说慢一点检查一下。',
    'filler_words': '开口前想0.5秒，减少the the, we we, to to这类重复。',
    'pronunciation_tip': '每个技术术语练5遍，注意重音和元音。'
}

html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Daily Dashboard</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f0f2f5; color: #1a1f36; min-height: 100vh; }}
  
  .app {{ display: flex; min-height: 100vh; }}
  
  /* Sidebar */
  .sidebar {{ width: 240px; background: linear-gradient(180deg, #1a1f36 0%, #252b45 100%); color: #fff; padding: 0; flex-shrink: 0; display: flex; flex-direction: column; }}
  .sidebar-header {{ padding: 28px 24px 20px; border-bottom: 1px solid rgba(255,255,255,0.08); }}
  .sidebar-header h1 {{ font-size: 18px; font-weight: 700; letter-spacing: -0.3px; }}
  .sidebar-header .date {{ font-size: 12px; color: #8b8fa3; margin-top: 4px; }}
  .sidebar-nav {{ padding: 16px 12px; flex: 1; }}
  .nav-item {{ display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 8px; color: #8b8fa3; font-size: 14px; cursor: default; transition: all 0.15s; }}
  .nav-item.active {{ background: rgba(255,255,255,0.1); color: #fff; }}
  .nav-item .dot {{ width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }}
  .nav-item .badge {{ margin-left: auto; background: rgba(255,255,255,0.1); padding: 2px 8px; border-radius: 10px; font-size: 11px; }}
  .sidebar-footer {{ padding: 16px 24px; border-top: 1px solid rgba(255,255,255,0.08); font-size: 11px; color: #5a5f7a; }}
  
  /* Main */
  .main {{ flex: 1; padding: 32px 36px; max-width: 1200px; overflow-y: auto; }}
  
  .section-title {{ font-size: 20px; font-weight: 700; margin-bottom: 20px; display: flex; align-items: center; gap: 8px; }}
  .section-title .icon {{ font-size: 22px; }}
  
  /* Stats row */
  .stats-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 14px; margin-bottom: 28px; }}
  .stat-card {{ background: #fff; border-radius: 12px; padding: 18px 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.06); }}
  .stat-card .num {{ font-size: 28px; font-weight: 700; line-height: 1.2; }}
  .stat-card .label {{ font-size: 12px; color: #6b7280; margin-top: 2px; }}
  .stat-card .num.critical {{ color: #ef4444; }}
  .stat-card .num.high {{ color: #f97316; }}
  .stat-card .num.done {{ color: #3b82f6; }}
  .stat-card .num.backlog {{ color: #a3a3a3; }}
  
  /* Priority group */
  .priority-group {{ margin-bottom: 28px; }}
  .priority-header {{ display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }}
  .priority-bar {{ width: 4px; height: 18px; border-radius: 2px; }}
  .priority-header h3 {{ font-size: 15px; font-weight: 600; }}
  .priority-header .count {{ font-size: 12px; color: #9ca3af; margin-left: auto; }}
  
  /* Task grid */
  .task-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 12px; }}
  .task-card {{ background: #fff; border-radius: 10px; padding: 16px 18px; box-shadow: 0 1px 2px rgba(0,0,0,0.05); border-left: 3px solid #e5e7eb; transition: box-shadow 0.15s; position: relative; }}
  .task-card:hover {{ box-shadow: 0 3px 8px rgba(0,0,0,0.08); }}
  .task-card .top {{ display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }}
  .task-card .id-badge {{ font-size: 11px; font-weight: 600; color: #6b7280; background: #f3f4f6; padding: 2px 8px; border-radius: 4px; }}
  .task-card .name {{ font-size: 14px; font-weight: 600; flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .task-card .status-badge {{ font-size: 11px; font-weight: 500; padding: 2px 8px; border-radius: 10px; color: #fff; flex-shrink: 0; }}
  .task-card .meta {{ display: flex; align-items: center; gap: 8px; margin-bottom: 8px; flex-wrap: wrap; }}
  .task-card .category-tag {{ font-size: 11px; color: #6b7280; background: #f9fafb; border: 1px solid #e5e7eb; padding: 1px 8px; border-radius: 4px; }}
  .task-card .created-tag {{ font-size: 11px; color: #9ca3af; }}
  .task-card .progress {{ font-size: 12px; color: #4b5563; line-height: 1.5; margin-top: 4px; }}
  .task-card .new-badge {{ font-size: 10px; font-weight: 600; color: #0891b2; background: #ecfeff; padding: 1px 6px; border-radius: 4px; margin-left: 4px; }}
  
  /* English section */
  .eng-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  .eng-card {{ background: #fff; border-radius: 12px; padding: 20px; box-shadow: 0 1px 2px rgba(0,0,0,0.05); }}
  .eng-card.full {{ grid-column: 1 / -1; }}
  .eng-card h4 {{ font-size: 14px; font-weight: 600; margin-bottom: 14px; color: #374151; }}
  
  /* Score ring */
  .score-ring {{ display: flex; align-items: center; gap: 20px; }}
  .ring-wrap {{ position: relative; width: 100px; height: 100px; flex-shrink: 0; }}
  .ring-bg {{ fill: none; stroke: #e5e7eb; stroke-width: 8; }}
  .ring-fg {{ fill: none; stroke-width: 8; stroke-linecap: round; transform: rotate(-90deg); transform-origin: center; }}
  .ring-label {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }}
  .ring-label .big {{ font-size: 28px; font-weight: 700; }}
  .ring-label .small {{ font-size: 10px; color: #9ca3af; }}
  .ring-dims {{ display: flex; flex-direction: column; gap: 8px; flex: 1; }}
  .dim-row {{ display: flex; align-items: center; gap: 10px; }}
  .dim-row .dim-label {{ font-size: 12px; color: #6b7280; width: 60px; flex-shrink: 0; }}
  .dim-row .dim-bar-wrap {{ flex: 1; height: 8px; background: #f3f4f6; border-radius: 4px; overflow: hidden; }}
  .dim-row .dim-bar-fill {{ height: 100%; border-radius: 4px; transition: width 0.5s; }}
  .dim-row .dim-val {{ font-size: 12px; font-weight: 600; width: 24px; text-align: right; }}
  
  /* Score history chart */
  .chart-wrap {{ width: 100%; height: 180px; position: relative; }}
  .chart-wrap svg {{ width: 100%; height: 100%; }}
  
  /* Error bars */
  .error-list {{ display: flex; flex-direction: column; gap: 8px; }}
  .error-row {{ display: flex; align-items: center; gap: 10px; }}
  .error-row .e-label {{ font-size: 12px; color: #374151; width: 100px; flex-shrink: 0; }}
  .error-row .e-bar-wrap {{ flex: 1; height: 10px; background: #f3f4f6; border-radius: 5px; overflow: hidden; }}
  .error-row .e-bar-fill {{ height: 100%; border-radius: 5px; }}
  .error-row .e-count {{ font-size: 12px; font-weight: 600; width: 30px; text-align: right; }}
  .error-row .e-trend {{ font-size: 11px; color: #9ca3af; width: 50px; }}
  
  /* Timeline */
  .timeline {{ position: relative; padding-left: 20px; }}
  .timeline::before {{ content: ''; position: absolute; left: 6px; top: 4px; bottom: 4px; width: 2px; background: #e5e7eb; }}
  .tl-item {{ position: relative; padding: 0 0 14px 16px; }}
  .tl-item::before {{ content: ''; position: absolute; left: -14px; top: 6px; width: 10px; height: 10px; border-radius: 50%; }}
  .tl-item.has-eng::before {{ background: #3b82f6; border: 2px solid #dbeafe; }}
  .tl-item.no-eng::before {{ background: #a3a3a3; border: 2px solid #f3f4f6; }}
  .tl-item .tl-date {{ font-size: 11px; font-weight: 600; color: #6b7280; }}
  .tl-item .tl-body {{ font-size: 12px; color: #4b5563; margin-top: 2px; }}
  .tl-item .tl-score {{ font-size: 11px; font-weight: 600; display: inline-block; }}
  
  /* Tips */
  .tips-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 10px; }}
  .tip-card {{ background: #f0f7ff; border: 1px solid #dbeafe; border-radius: 8px; padding: 14px 16px; }}
  .tip-card .tip-title {{ font-size: 12px; font-weight: 600; color: #1e40af; margin-bottom: 4px; }}
  .tip-card .tip-body {{ font-size: 12px; color: #374151; line-height: 1.5; }}
  
  @media (max-width: 768px) {{
    .app {{ flex-direction: column; }}
    .sidebar {{ width: 100%; }}
    .main {{ padding: 20px; }}
    .eng-grid {{ grid-template-columns: 1fr; }}
    .task-grid {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>
<div class="app">

<!-- Sidebar -->
<div class="sidebar">
  <div class="sidebar-header">
    <h1>Daily Dashboard</h1>
    <div class="date">Updated · {today}</div>
  </div>
  <div class="sidebar-nav">
    <div class="nav-item active">
      <span class="dot" style="background:#3b82f6"></span>
      Tasks
      <span class="badge">{len(active_tasks)}</span>
    </div>
    <div class="nav-item">
      <span class="dot" style="background:#10b981"></span>
      English Progress
    </div>
    <div class="nav-item" style="margin-top:12px;opacity:0.6">
      <span class="dot" style="background:#f97316"></span>
      Weekly Reports
    </div>
  </div>
  <div class="sidebar-footer">
    Data sourced from tasks.json &amp; daily reports
  </div>
</div>

<!-- Main Content -->
<div class="main">

<!-- ====== TASKS SECTION ====== -->
<div class="section-title"><span class="icon">📋</span> Tasks Overview</div>

<div class="stats-row">
  <div class="stat-card">
    <div class="num high">{len(critical)+len(high)+len(medium)}</div>
    <div class="label">Active Tasks</div>
  </div>
  <div class="stat-card">
    <div class="num critical">{len(critical)}</div>
    <div class="label">Critical</div>
  </div>
  <div class="stat-card">
    <div class="num high">{len(high)}</div>
    <div class="label">High Priority</div>
  </div>
  <div class="stat-card">
    <div class="num done">{done_count}</div>
    <div class="label">Completed</div>
  </div>
  <div class="stat-card">
    <div class="num backlog">{len(backlog_tasks)}</div>
    <div class="label">Backlog</div>
  </div>
</div>
'''

def render_task_group(tasks, label, color):
    if not tasks:
        return ''
    # Use a mapping dictionary for sorting
    status_order = {'active': 0, 'pending': 1, 'blocked': 2, 'postponed': 3, 'backlog': 4}
    tasks_sorted = sorted(tasks, key=lambda t: status_order.get(t.get('status',''), 99))
    
    cards = ''
    for t in tasks_sorted:
        p = t.get('progress','') or ''
        cat = esc(t.get('category','') or t.get('detail','') or '')
        created = t.get('created','')
        is_new = created.startswith('2026-06')
        st = t.get('status','active')
        st_label = st.replace('_',' ').title()
        st_col = status_color(st)
        p_col = priority_color(t.get('priority',''))
        
        cards += f'''
    <div class="task-card" style="border-left-color: {p_col};">
      <div class="top">
        <span class="id-badge">{esc(t['id'])}</span>
        <span class="name">{esc(t['name'][:55])}</span>
        {"<span class='new-badge'>NEW</span>" if is_new else ""}
        {"<span class='src-badge'>SPOKEN</span>" if t.get('source') == 'spoken' else ""}
      </div>
      <div class="meta">
        <span class="status-badge" style="background:{st_col}">{st_label}</span>
        <span class="category-tag">{esc(cat[:25] if cat else '')}</span>
        <span class="created-tag">{created[:10]}</span>
      </div>
      <div class="progress">{esc(p[:120])}</div>
    </div>'''
    
    return f'''
  <div class="priority-group">
    <div class="priority-header">
      <div class="priority-bar" style="background:{color}"></div>
      <h3>{label}</h3>
      <span class="count">{len(tasks)} tasks</span>
    </div>
    <div class="task-grid">
      {cards}
    </div>
  </div>'''

html += render_task_group(critical, 'Critical', '#ef4444')
html += render_task_group(high, 'High Priority', '#f97316')
html += render_task_group(medium, 'Medium Priority', '#eab308')
html += render_task_group(backlog_tasks, 'Backlog', '#a3a3a3')

# ====== ENGLISH SECTION ======
level_label = eng_data['level_label']
overall = eng_data['current_level']['overall']
fluency = eng_data['current_level']['fluency']
grammar = eng_data['current_level']['grammar']
vocab = eng_data['current_level']['vocabulary']

# SVG score ring
r = 38
circumference = 2 * 3.14159 * r
offset = circumference * (1 - overall / 10)
dash_array = f'{circumference - offset} {offset}'

# Generate score history SVG line chart
score_dates = [h[0][5:] for h in hist_agg]  # MM-DD
score_vals = [h[1] for h in hist_agg]
max_score = 10
chart_w = 400
chart_h = 150
pad_l = 30
pad_r = 10
pad_t = 10
pad_b = 25
plot_w = chart_w - pad_l - pad_r
plot_h = chart_h - pad_t - pad_b

if len(score_vals) > 1:
    def map_x(i):
        return pad_l + (i / (len(score_vals)-1)) * plot_w
    def map_y(v):
        return pad_t + (1 - v/max_score) * plot_h
    
    # Grid lines
    grid = ''
    for v in range(1, 10):
        gy = map_y(v)
        grid += f'<line x1="{pad_l}" y1="{gy}" x2="{chart_w-pad_r}" y2="{gy}" stroke="#f3f4f6" stroke-width="1"/>'
        grid += f'<text x="{pad_l-4}" y="{gy+3}" text-anchor="end" font-size="9" fill="#9ca3af">{v}</text>'
    
    # Line path
    pts = [f'{map_x(i)},{map_y(v)}' for i, v in enumerate(score_vals)]
    line_path = ' '.join(pts)
    
    # Dots
    dots = ''
    labels = ''
    for i, (d, v) in enumerate(zip(score_dates, score_vals)):
        x = map_x(i)
        y = map_y(v)
        dots += f'<circle cx="{x}" cy="{y}" r="5" fill="#3b82f6" stroke="#fff" stroke-width="2"/>'
        labels += f'<text x="{x}" y="{chart_h-2}" text-anchor="middle" font-size="9" fill="#6b7280">{d}</text>'
    
    # Last value label
    last_x = map_x(len(score_vals)-1)
    last_y = map_y(score_vals[-1])
    last_label = f'<text x="{last_x+8}" y="{last_y+3}" font-size="11" font-weight="600" fill="#3b82f6">{score_vals[-1]}</text>'
    
    score_chart = f'''
    <div class="chart-wrap">
      <svg viewBox="0 0 {chart_w} {chart_h}" style="max-width:{chart_w}px">
        {grid}
        <polyline points="{line_path}" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linejoin="round"/>
        <polyline points="{line_path}" fill="none" stroke="#93c5fd" stroke-width="5" stroke-linejoin="round" opacity="0.2"/>
        {dots}
        {labels}
        {last_label}
      </svg>
    </div>'''
else:
    score_chart = '<div style="text-align:center;color:#9ca3af;padding:40px;font-size:13px">Need more practice data for chart</div>'

# Error bars
max_err_count = max([c for _,c in sorted_errors]) if sorted_errors else 1

error_bars = ''
for e_type, e_count in sorted_errors:
    pct = e_count / max_err_count * 100
    # Color
    bar_col = '#f97316' if e_type in ('word_choice', 'past_tense') else '#3b82f6'
    if e_type in ('missing_verb',): bar_col = '#10b981'
    trend = ''
    for te in eng_data['top_errors']:
        if te['type'] == e_type:
            trend = {'improving': '📈 improving', 'ongoing': '🔄 ongoing', 'stable': '→ stable'}.get(te.get('trend',''), '')
    label_map = {'past_tense': 'Past Tense', 'word_choice': 'Word Choice', 'missing_verb': 'Missing Verb',
                 'article': 'Article', 'preposition': 'Preposition', 'plural': 'Plural',
                 'filler_words': 'Fillers', 'pronunciation_tip': 'Pronunciation', 'connector': 'Connectors',
                 'present_tense': 'Present Tense', 'subject_verb_agreement': 'S-V Agreement',
                 'word_order': 'Word Order', 'other': 'Other'}
    label = label_map.get(e_type, e_type)
    error_bars += f'''
    <div class="error-row">
      <span class="e-label">{label}</span>
      <div class="e-bar-wrap"><div class="e-bar-fill" style="width:{pct}%;background:{bar_col}"></div></div>
      <span class="e-count">{e_count}</span>
      <span class="e-trend">{trend}</span>
    </div>'''

# Timeline
tl = ''
for date, has_eng, score, tcount, note in checkins:
    cls = 'has-eng' if has_eng else 'no-eng'
    body = f'{tcount} task{"s" if tcount>1 else ""} tracked'
    sc = f'<span class="tl-score" style="color:{"#3b82f6" if isinstance(score, (int,float)) else "#9ca3af"}">Score: {score}</span>' if score != 'N/A' else ''
    tl += f'''
    <div class="tl-item {cls}">
      <div class="tl-date">{date}</div>
      <div class="tl-body">{body}</div>
      <div class="tl-body">{sc}</div>
    </div>'''

# Tips
tips_html = ''
learn_tips = []
# Get from latest with English practice
for d in reversed(dailies):
    if d.get('english_practice', True) and d.get('improvement_tips'):
        learn_tips = d['improvement_tips']
        break
# Also add auto-generated tips from top errors
for te in eng_data['top_errors'][:3]:
    tip_text = tips_by_type.get(te['type'], '')
    if tip_text:
        learn_tips.append(tip_text)

seen = set()
for tip in learn_tips:
    short = tip[:50]
    if short not in seen:
        seen.add(short)
        tips_html += f'<div class="tip-card"><div class="tip-title">💡 Tip</div><div class="tip-body">{esc(tip)}</div></div>'

html += f'''
<!-- ====== ENGLISH SECTION ====== -->
<div class="section-title" style="margin-top:40px"><span class="icon">📈</span> English Progress</div>

<div class="eng-grid">

  <!-- Overall Score -->
  <div class="eng-card">
    <h4>Overall Score · {level_label}</h4>
    <div class="score-ring">
      <div class="ring-wrap">
        <svg width="100" height="100" viewBox="0 0 100 100">
          <circle class="ring-bg" cx="50" cy="50" r="{r}"/>
          <circle class="ring-fg" cx="50" cy="50" r="{r}" stroke-dasharray="{dash_array}" stroke="#3b82f6"/>
        </svg>
        <div class="ring-label">
          <span class="big">{overall}</span>
          <span class="small">/10</span>
        </div>
      </div>
      <div class="ring-dims">
        <div class="dim-row">
          <span class="dim-label">Fluency</span>
          <div class="dim-bar-wrap"><div class="dim-bar-fill" style="width:{fluency*10}%;background:#8b5cf6"></div></div>
          <span class="dim-val">{fluency}</span>
        </div>
        <div class="dim-row">
          <span class="dim-label">Grammar</span>
          <div class="dim-bar-wrap"><div class="dim-bar-fill" style="width:{grammar*10}%;background:#f97316"></div></div>
          <span class="dim-val">{grammar}</span>
        </div>
        <div class="dim-row">
          <span class="dim-label">Vocabulary</span>
          <div class="dim-bar-wrap"><div class="dim-bar-fill" style="width:{vocab*10}%;background:#10b981"></div></div>
          <span class="dim-val">{vocab}</span>
        </div>
        <div style="font-size:11px;color:#9ca3af;margin-top:4px">
          Practice days: {eng_data['total_practice_days']}
        </div>
      </div>
    </div>
  </div>

  <!-- Score History -->
  <div class="eng-card">
    <h4>Score Trend</h4>
    {score_chart}
  </div>

  <!-- Error Distribution -->
  <div class="eng-card full" style="margin-top:0">
    <h4>Error Distribution</h4>
    <div class="error-list">
      {error_bars}
    </div>
  </div>

  <!-- Daily Check-in Timeline -->
  <div class="eng-card">
    <h4>Daily Check-in Timeline</h4>
    <div class="timeline">
      {tl}
    </div>
  </div>

  <!-- Learning Tips -->
  <div class="eng-card">
    <h4>Learning Tips</h4>
    <div class="tips-grid">
      {tips_html}
    </div>
  </div>

</div>

</div><!-- /main -->
</div><!-- /app -->
</body>
</html>'''

with open('dashboard.html', 'w') as f:
    f.write(html)
print(f'✅ Dashboard generated: dashboard.html ({len(html)} bytes)')
