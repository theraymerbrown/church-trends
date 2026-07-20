"""
Builds a single self-contained HTML dashboard (dashboard/index.html) from
data/processed/topics.json. No server, no login, no external dependencies --
opens directly in any browser. Data is embedded inline as JSON so the file
works fully offline once generated.

Re-run any time topics.json changes; this file is meant to be regenerated,
not hand-edited.
"""
import json
import os

BASE_DIR = os.path.dirname(__file__)
DATA_PATH = os.path.join(BASE_DIR, "..", "data", "processed", "topics.json")
OUT_PATH = os.path.join(BASE_DIR, "..", "dashboard", "index.html")

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Church Trends -- Emerging Themes Across Congregations</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  :root {
    --ink: #1b1b1f;
    --paper: #faf7f2;
    --accent: #8c1c13;
    --accent-soft: #c9a35c;
    --muted: #6b6b6b;
    --line: #ddd6c9;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: Georgia, 'Times New Roman', serif;
    background: var(--paper);
    color: var(--ink);
  }
  header {
    padding: 48px 24px 24px;
    text-align: center;
    border-bottom: 4px double var(--ink);
    margin-bottom: 32px;
  }
  header .kicker {
    font-family: 'Helvetica Neue', Arial, sans-serif;
    letter-spacing: 3px;
    text-transform: uppercase;
    font-size: 12px;
    color: var(--accent);
    margin-bottom: 8px;
  }
  header h1 {
    font-size: 44px;
    margin: 0 0 8px;
  }
  header .sub {
    font-family: 'Helvetica Neue', Arial, sans-serif;
    color: var(--muted);
    font-size: 14px;
  }
  main {
    max-width: 1100px;
    margin: 0 auto;
    padding: 0 24px 80px;
  }
  .controls {
    font-family: 'Helvetica Neue', Arial, sans-serif;
    display: flex;
    flex-wrap: wrap;
    gap: 24px;
    padding: 20px;
    background: white;
    border: 1px solid var(--line);
    border-radius: 4px;
    margin-bottom: 32px;
  }
  .controls fieldset {
    border: none;
    padding: 0;
    margin: 0;
  }
  .controls legend {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: var(--muted);
    margin-bottom: 8px;
  }
  .chip-list { display: flex; flex-wrap: wrap; gap: 6px; max-width: 640px; }
  .chip {
    font-size: 12px;
    padding: 4px 10px;
    border: 1px solid var(--line);
    border-radius: 14px;
    cursor: pointer;
    background: var(--paper);
    user-select: none;
  }
  .chip.active { background: var(--ink); color: white; border-color: var(--ink); }
  .search-box input {
    font-family: 'Helvetica Neue', Arial, sans-serif;
    padding: 8px 12px;
    border: 1px solid var(--line);
    border-radius: 4px;
    width: 220px;
  }
  section h2 {
    font-size: 22px;
    border-bottom: 2px solid var(--ink);
    padding-bottom: 6px;
    margin-top: 48px;
  }
  #wordcloud {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 10px 18px;
    padding: 24px 8px;
  }
  .word {
    cursor: default;
    color: var(--ink);
  }
  .word:hover { color: var(--accent); }
  table {
    width: 100%;
    border-collapse: collapse;
    font-family: 'Helvetica Neue', Arial, sans-serif;
    font-size: 14px;
  }
  th, td {
    text-align: left;
    padding: 8px 10px;
    border-bottom: 1px solid var(--line);
  }
  th { font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: var(--muted); }
  .video-card {
    border: 1px solid var(--line);
    border-radius: 4px;
    padding: 14px 16px;
    margin-bottom: 10px;
    background: white;
  }
  .video-card h3 { margin: 0 0 4px; font-size: 16px; }
  .video-meta {
    font-family: 'Helvetica Neue', Arial, sans-serif;
    font-size: 12px;
    color: var(--muted);
    margin-bottom: 6px;
  }
  .tag {
    display: inline-block;
    font-family: 'Helvetica Neue', Arial, sans-serif;
    font-size: 11px;
    background: var(--paper);
    border: 1px solid var(--line);
    border-radius: 10px;
    padding: 2px 8px;
    margin: 2px 4px 0 0;
  }
  .empty-state {
    font-family: 'Helvetica Neue', Arial, sans-serif;
    color: var(--muted);
    padding: 40px 0;
    text-align: center;
  }
  footer {
    font-family: 'Helvetica Neue', Arial, sans-serif;
    font-size: 12px;
    color: var(--muted);
    text-align: center;
    padding: 40px 0;
  }
</style>
</head>
<body>

<header>
  <div class="kicker">Phase 1 &middot; Proof of Concept</div>
  <h1>What's Being Said</h1>
  <div class="sub">Emerging themes across %CHURCH_COUNT% congregations &middot; generated %GENERATED_AT%</div>
</header>

<main>
  <div class="controls">
    <fieldset>
      <legend>Churches</legend>
      <div class="chip-list" id="church-filters"></div>
    </fieldset>
    <fieldset class="search-box">
      <legend>Search a word</legend>
      <input type="text" id="search" placeholder="e.g. anxiety, hope, grace">
    </fieldset>
  </div>

  <section>
    <h2>Word Map</h2>
    <div id="wordcloud"></div>
    <div id="wordcloud-empty" class="empty-state" style="display:none;">No data yet for this selection -- check back after the next ingestion run.</div>
  </section>

  <section>
    <h2>Scripture Citations</h2>
    <table id="scripture-table">
      <thead><tr><th>Reference</th><th>Mentions</th></tr></thead>
      <tbody></tbody>
    </table>
  </section>

  <section>
    <h2>Recent Services</h2>
    <div id="video-list"></div>
  </section>
</main>

<footer>
  Raw transcripts stored unmodified. This view is a first-pass word/topic index -- not a semantic trend analysis yet.
</footer>

<script>
const DATA = %DATA_JSON%;

let activeChurches = new Set(Object.keys(DATA.churches));

function churchLabel(slug) {
  const c = DATA.churches[slug];
  return c ? c.name : slug;
}

function renderChurchFilters() {
  const el = document.getElementById('church-filters');
  el.innerHTML = '';
  Object.keys(DATA.churches).sort((a,b) => churchLabel(a).localeCompare(churchLabel(b))).forEach(slug => {
    const chip = document.createElement('div');
    chip.className = 'chip active';
    chip.textContent = churchLabel(slug);
    chip.onclick = () => {
      if (activeChurches.has(slug)) { activeChurches.delete(slug); chip.classList.remove('active'); }
      else { activeChurches.add(slug); chip.classList.add('active'); }
      renderAll();
    };
    el.appendChild(chip);
  });
}

function aggregateWordFreq() {
  const combined = {};
  activeChurches.forEach(slug => {
    const wf = DATA.word_freq_by_church[slug] || [];
    wf.forEach(([word, count]) => { combined[word] = (combined[word] || 0) + count; });
  });
  return Object.entries(combined).sort((a,b) => b[1]-a[1]).slice(0, 120);
}

function aggregateScripture() {
  const combined = {};
  activeChurches.forEach(slug => {
    const sc = DATA.scripture_by_church[slug] || [];
    sc.forEach(([ref, count]) => { combined[ref] = (combined[ref] || 0) + count; });
  });
  return Object.entries(combined).sort((a,b) => b[1]-a[1]).slice(0, 40);
}

function renderWordcloud() {
  const words = aggregateWordFreq();
  const container = document.getElementById('wordcloud');
  const empty = document.getElementById('wordcloud-empty');
  container.innerHTML = '';
  if (!words.length) { empty.style.display = 'block'; return; }
  empty.style.display = 'none';
  const max = words[0][1], min = words[words.length-1][1];
  words.forEach(([word, count]) => {
    const span = document.createElement('span');
    span.className = 'word';
    const scale = max === min ? 1 : (count - min) / (max - min);
    const size = 13 + scale * 42;
    span.style.fontSize = size.toFixed(1) + 'px';
    span.style.fontWeight = scale > 0.6 ? 'bold' : 'normal';
    span.style.opacity = (0.55 + scale * 0.45).toFixed(2);
    span.title = count + ' mentions';
    span.textContent = word;
    container.appendChild(span);
  });
}

function renderScripture() {
  const rows = aggregateScripture();
  const tbody = document.querySelector('#scripture-table tbody');
  tbody.innerHTML = '';
  rows.forEach(([ref, count]) => {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${ref}</td><td>${count}</td>`;
    tbody.appendChild(tr);
  });
}

function renderVideos() {
  const list = document.getElementById('video-list');
  list.innerHTML = '';
  const videos = DATA.videos
    .filter(v => activeChurches.has(v.church_slug))
    .sort((a,b) => new Date(b.published_at) - new Date(a.published_at))
    .slice(0, 40);
  if (!videos.length) {
    list.innerHTML = '<div class="empty-state">No services indexed yet for this selection.</div>';
    return;
  }
  videos.forEach(v => {
    const card = document.createElement('div');
    card.className = 'video-card';
    const date = new Date(v.published_at).toLocaleDateString(undefined, {year:'numeric', month:'short', day:'numeric'});
    card.innerHTML = `
      <h3>${v.title}</h3>
      <div class="video-meta">${churchLabel(v.church_slug)} &middot; ${date}</div>
      <div>${v.top_words.slice(0,10).map(w => `<span class="tag">${w}</span>`).join('')}</div>
    `;
    list.appendChild(card);
  });
}

function renderAll() {
  renderWordcloud();
  renderScripture();
  renderVideos();
}

document.getElementById('search').addEventListener('input', (e) => {
  const term = e.target.value.trim().toLowerCase();
  document.querySelectorAll('#wordcloud .word').forEach(el => {
    el.style.display = (!term || el.textContent.toLowerCase().includes(term)) ? '' : 'none';
  });
});

renderChurchFilters();
renderAll();
</script>
</body>
</html>
"""


def main():
    if not os.path.exists(DATA_PATH):
        data = {
            "generated_at": "not yet generated",
            "churches": {},
            "word_freq_overall": [],
            "word_freq_by_church": {},
            "scripture_overall": [],
            "scripture_by_church": {},
            "videos": [],
        }
    else:
        with open(DATA_PATH) as f:
            data = json.load(f)

    html = TEMPLATE.replace("%DATA_JSON%", json.dumps(data))
    html = html.replace("%CHURCH_COUNT%", str(len(data["churches"])))
    html = html.replace("%GENERATED_AT%", data.get("generated_at", ""))

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w") as f:
        f.write(html)
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
