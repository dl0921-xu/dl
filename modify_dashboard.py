#!/usr/bin/env python3
"""
Modify dashboard to show only latest update by default,
with toggle to view all accumulated entries.
"""
import re
import os

os.chdir('/home/node/.openclaw/workspace-corporate-governance/dashboard')

with open('global-emerging-markets-dashboard.html', 'r') as f:
    content = f.read()

# === Step 1: Extract LATEST_DATA ===
def extract_data_items(text):
    """Extract individual data items from DATA array."""
    m = re.search(r'const DATA = \[(.*)', text, re.DOTALL)
    if not m:
        return []
    raw = m.group(1)
    items = []
    depth = 0
    current = ''
    for ch in raw:
        if ch == '{':
            depth += 1
            current += ch
        elif ch == '}':
            depth -= 1
            current += ch
            if depth == 0:
                items.append(current.strip())
                current = ''
        elif depth > 0:
            current += ch
    return items

# Read previous archive to find new items
with open('archive-2026-12-17.html', 'r') as f:
    prev_content = f.read()

prev_items = extract_data_items(prev_content)
all_items = extract_data_items(content)
prev_set = set(prev_items)
latest_items = [i for i in all_items if i not in prev_set]

print(f"Total items in ALL_DATA: {len(all_items)}")
print(f"New items in LATEST_DATA: {len(latest_items)}")

if len(latest_items) == 0:
    print("ERROR: No latest items found!")
    exit(1)

# Format LATEST_DATA JS
latest_data_js = 'const LATEST_DATA = [\n' + ',\n'.join(latest_items) + '\n];'

# === Step 2: Add view toggle buttons in HTML ===
old_html = '<div class="controls">\n <div class="row" id="regionRow">'
new_html = '''<div class="controls">
 <div class="row" style="gap:8px;">
  <label class="lbl">视图</label>
  <span class="chip active" id="viewLatest" onclick="switchView('latest')">本期更新</span>
  <span class="chip" id="viewAll" onclick="switchView('all')">全部条目</span>
  <span id="viewCount" style="font-size:12px;color:var(--ink-soft);margin-left:4px;"></span>
 </div>
 <div class="row" id="regionRow">'''

if old_html in content:
    content = content.replace(old_html, new_html)
    print("OK Added view toggle buttons")
else:
    print("ERROR: Could not find controls HTML pattern")
    exit(1)

# === Step 3: Add LATEST_DATA before DATA, rename DATA to ALL_DATA ===
old_data_decl = 'const DATA = ['
if old_data_decl in content:
    content = content.replace(old_data_decl, latest_data_js + '\nconst ALL_DATA = [')
    print("OK Added LATEST_DATA and renamed DATA to ALL_DATA")
else:
    print("ERROR: Could not find DATA declaration")
    exit(1)

# === Step 4: Add viewMode to state ===
old_state = 'let state = { region:"全部", cat:"全部", status:"全部", q:"", sort:"dateDesc" };'
new_state = 'let state = { region:"全部", cat:"全部", status:"全部", q:"", sort:"dateDesc", viewMode:"latest" };'
content = content.replace(old_state, new_state)
print("OK Added viewMode to state")

# === Step 5: Add currentData() and switchView() functions ===
new_functions = '''function currentData(){ return state.viewMode === "latest" ? LATEST_DATA : ALL_DATA; }
function switchView(mode){
 state.viewMode = mode;
 document.getElementById("viewLatest").classList.toggle("active", mode==="latest");
 document.getElementById("viewAll").classList.toggle("active", mode==="all");
 state.region="全部"; state.cat="全部"; state.status="全部"; state.q="";
 document.querySelectorAll("#regionRow .chip").forEach(function(c){c.classList.remove("active");});
 document.querySelector('#regionRow .chip[data-region="全部"]').classList.add("active");
 document.getElementById("catSel").value="全部";
 document.getElementById("statusSel").value="全部";
 document.getElementById("searchBox").value="";
 var sel=document.getElementById("catSel");
 sel.innerHTML='<option value="全部">全部类别</option>';
 buildCats();
 renderStats(); render();
}
'''

content = content.replace('function buildCats(){', new_functions + 'function buildCats(){')
print("OK Added currentData() and switchView()")

# === Step 6: Update buildCats to use currentData() ===
content = content.replace(
    'function buildCats(){ const cats = Array.from(new Set(DATA.map(d=>d.category)));',
    'function buildCats(){ const cats = Array.from(new Set(currentData().map(d=>d.category)));'
)
print("OK Updated buildCats")

# === Step 7: Update renderStats to use currentData() ===
content = content.replace(
    'function renderStats(){ const total = DATA.length; const active = DATA.filter(d=>d.status==="已生效").length; const soon = DATA.filter(d=>d.status==="已发布待实施").length; const draft = DATA.filter(d=>d.status==="草案征求意见"||d.status==="立法/审议中").length;',
    'function renderStats(){ const _d=currentData(); const total = _d.length; const active = _d.filter(d=>d.status==="已生效").length; const soon = _d.filter(d=>d.status==="已发布待实施").length; const draft = _d.filter(d=>d.status==="草案征求意见"||d.status==="立法/审议中").length;'
)
print("OK Updated renderStats (data source)")

# Add viewCount update
content = content.replace(
    'document.getElementById("m-total").textContent = total; document.getElementById("m-date").textContent = LAST_UPDATE; }',
    'document.getElementById("m-total").textContent = total; document.getElementById("m-date").textContent = LAST_UPDATE; document.getElementById("viewCount").textContent = state.viewMode==="latest" ? "(本期新增 "+total+" 条)" : "(累计 "+total+" 条)"; }'
)
print("OK Added viewCount update")

# === Step 8: Update filtered() to use currentData() ===
content = content.replace(
    'function filtered(){ let arr = DATA.filter(d=>{',
    'function filtered(){ let arr = currentData().filter(d=>{'
)
print("OK Updated filtered()")

# === Write output ===
with open('global-emerging-markets-dashboard.html', 'w') as f:
    f.write(content)

print("\nAll modifications applied successfully!")
print(f"   LATEST_DATA: {len(latest_items)} items")
print(f"   ALL_DATA: {len(all_items)} items")
