import re

from flask import Flask, jsonify, request

from main import audit_sequence, parse_sequence

app = Flask(__name__)


def parse_audit_sections(audit_text: str) -> dict:
    sections = {}
    parts = re.split(r"^## ", audit_text, flags=re.MULTILINE)
    for part in parts[1:]:
        lines = part.strip().split("\n", 1)
        title = lines[0].strip()
        body = lines[1].strip() if len(lines) > 1 else ""
        key = title.lower().replace(" ", "_").replace("'", "")
        sections[key] = {"title": title, "body": body}
    return sections


@app.route("/")
def index():
    return HTML_PAGE


@app.post("/api/audit")
def api_audit():
    data = request.get_json()
    sequence_text = (data.get("sequence_text") or "").strip()
    target_icp = (data.get("target_icp") or "").strip()

    if not target_icp:
        return jsonify({"error": "Add your target ICP so the rewrites are specific to your prospect"}), 400

    sequence_data = parse_sequence(sequence_text)

    if sequence_data["total_touches"] < 2:
        return jsonify({
            "error": "Couldn't find at least 2 labeled touches. Make sure each touch starts with a label like 'Email 1:' or 'LinkedIn DM:'"
        }), 400

    audit_text = audit_sequence(sequence_data, target_icp)
    if audit_text is None:
        return jsonify({"error": "Audit failed. Check that your ANTHROPIC_API_KEY is set correctly in .env"}), 500

    sections = parse_audit_sections(audit_text)

    return jsonify({
        "summary": {
            "total_touches": sequence_data["total_touches"],
            "channels_used": sequence_data["channels_used"],
            "touches": [
                {"label": t["label"], "channel": t["channel"], "word_count": t["word_count"]}
                for t in sequence_data["touches"]
            ],
        },
        "sections": sections,
        "raw_audit": audit_text,
    })


HTML_PAGE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sequence Auditor</title>
<style>
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  background: #fff; color: #1a1a1a; line-height: 1.6;
}
.wrap { max-width: 900px; margin: 0 auto; padding: 48px 24px 80px; }
h1 { font-size: 32px; font-weight: 700; }
.subtitle { color: #666; font-size: 17px; margin-top: 4px; }
.form-section { margin-top: 36px; }
label { display: block; font-weight: 600; font-size: 14px; margin-bottom: 6px; }
input[type="text"], textarea {
  width: 100%; border: 1px solid #d1d5db; border-radius: 8px; padding: 12px 14px;
  font-size: 15px; font-family: inherit; transition: border-color .15s;
}
input[type="text"]:focus, textarea:focus { outline: none; border-color: #7c3aed; box-shadow: 0 0 0 3px rgba(124,58,237,.12); }
textarea { min-height: 300px; resize: vertical; }
.hint { font-size: 13px; color: #888; margin-top: 6px; }
.field-error { color: #dc2626; font-size: 13px; margin-top: 4px; display: none; }
.btn {
  display: inline-flex; align-items: center; gap: 8px; margin-top: 20px;
  background: #7c3aed; color: #fff; border: none; border-radius: 8px;
  padding: 12px 28px; font-size: 16px; font-weight: 600; cursor: pointer;
  transition: background .15s;
}
.btn:hover { background: #6d28d9; }
.btn:disabled { background: #a78bfa; cursor: not-allowed; }

/* Loading */
.loading { display: none; margin-top: 24px; }
.loading.active { display: block; }
.loading-step { display: flex; align-items: center; gap: 10px; padding: 8px 0; color: #888; font-size: 15px; }
.loading-step.active { color: #7c3aed; font-weight: 600; }
.loading-step.done { color: #16a34a; }
.spinner { width: 18px; height: 18px; border: 2.5px solid #e5e7eb; border-top-color: #7c3aed; border-radius: 50%; animation: spin .6s linear infinite; }
.check::before { content: "✓"; font-weight: 700; }
@keyframes spin { to { transform: rotate(360deg); } }

/* Results */
#results { display: none; margin-top: 40px; }
#results.visible { display: block; }
.summary-bar {
  background: #f5f3ff; border: 1px solid #e9e5f5; border-radius: 10px;
  padding: 16px 20px; display: flex; gap: 32px; flex-wrap: wrap; font-size: 15px;
}
.summary-bar strong { color: #7c3aed; }
.card {
  border: 1px solid #e5e7eb; border-radius: 10px; padding: 24px; margin-top: 20px;
  background: #fff;
}
.card h2 { font-size: 18px; font-weight: 700; margin-bottom: 12px; }
.card-green { border-color: #bbf7d0; background: #f0fdf4; }
.card-yellow { border-color: #fde68a; background: #fffbeb; }
.card-overview { border-color: #c4b5fd; background: #faf5ff; }

/* Weak touch cards */
.weak-touch { border: 1px solid #e5e7eb; border-radius: 10px; padding: 20px; margin-top: 16px; }
.weak-header { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; flex-wrap: wrap; }
.weak-header h3 { font-size: 16px; font-weight: 700; }
.badge {
  display: inline-block; font-size: 12px; font-weight: 700; padding: 2px 10px;
  border-radius: 100px; text-transform: uppercase; letter-spacing: .3px;
}
.badge-critical { background: #fee2e2; color: #dc2626; }
.badge-moderate { background: #fef3c7; color: #b45309; }
.badge-minor { background: #f3f4f6; color: #6b7280; }
.rewrite-box {
  background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 8px;
  padding: 16px; margin-top: 12px; position: relative; white-space: pre-wrap;
  font-size: 14px; line-height: 1.7;
}
.copy-btn {
  position: absolute; top: 10px; right: 10px; background: #7c3aed; color: #fff;
  border: none; border-radius: 6px; padding: 4px 12px; font-size: 12px;
  font-weight: 600; cursor: pointer;
}
.copy-btn:hover { background: #6d28d9; }

/* CTA table */
.cta-table { width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 14px; }
.cta-table th { text-align: left; font-weight: 700; padding: 10px 12px; border-bottom: 2px solid #e5e7eb; }
.cta-table td { padding: 10px 12px; border-bottom: 1px solid #f3f4f6; vertical-align: top; }

/* Top fixes */
.fix-card {
  display: flex; gap: 16px; padding: 16px; margin-top: 12px;
  border: 1px solid #e5e7eb; border-radius: 10px;
}
.fix-num {
  flex-shrink: 0; width: 36px; height: 36px; background: #7c3aed; color: #fff;
  border-radius: 50%; display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 16px;
}

.download-btn {
  display: inline-flex; align-items: center; gap: 8px; margin-top: 28px;
  background: #fff; color: #7c3aed; border: 2px solid #7c3aed; border-radius: 8px;
  padding: 10px 24px; font-size: 15px; font-weight: 600; cursor: pointer;
  transition: background .15s, color .15s;
}
.download-btn:hover { background: #7c3aed; color: #fff; }

.error-banner {
  display: none; margin-top: 20px; padding: 14px 18px; background: #fef2f2;
  border: 1px solid #fecaca; border-radius: 8px; color: #dc2626; font-size: 14px; font-weight: 500;
}
.error-banner.visible { display: block; }

.prose p { margin-bottom: 10px; }
.prose ul, .prose ol { margin: 8px 0 8px 20px; }
.prose li { margin-bottom: 4px; }

/* Tabs */
.tabs { display: flex; gap: 0; margin-bottom: 12px; }
.tab {
  padding: 8px 20px; font-size: 14px; font-weight: 600; cursor: pointer;
  border: 1px solid #d1d5db; background: #f9fafb; color: #666;
  transition: background .15s, color .15s;
}
.tab:first-child { border-radius: 8px 0 0 8px; }
.tab:last-child { border-radius: 0 8px 8px 0; border-left: none; }
.tab.active { background: #7c3aed; color: #fff; border-color: #7c3aed; }
.tab-panel { display: none; }
.tab-panel.active { display: block; }

/* Drop zone */
.drop-zone {
  border: 2px dashed #d1d5db; border-radius: 10px; padding: 48px 24px;
  text-align: center; cursor: pointer; transition: border-color .15s, background .15s;
}
.drop-zone:hover, .drop-zone.dragover { border-color: #7c3aed; background: #faf5ff; }
.drop-zone-icon { font-size: 36px; color: #a78bfa; margin-bottom: 12px; }
.drop-zone-text { font-size: 15px; color: #666; }
.drop-zone-text strong { color: #7c3aed; }
.drop-zone-hint { font-size: 13px; color: #aaa; margin-top: 6px; }
.file-loaded { display: none; margin-top: 10px; font-size: 13px; color: #16a34a; font-weight: 600; }
.file-loaded.visible { display: block; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Sequence Auditor</h1>
  <p class="subtitle">Paste your full campaign. Find out what's weak before you launch.</p>

  <div class="form-section">
    <label for="icp">Who are you targeting?</label>
    <input type="text" id="icp" placeholder="e.g. VP of Sales, Series B SaaS, 50-200 employees">
    <div class="field-error" id="icp-error">Add your target ICP so the rewrites are specific to your prospect</div>
  </div>

  <div class="form-section">
    <label>Your Full Sequence</label>
    <div class="tabs">
      <div class="tab active" data-tab="paste" onclick="switchTab('paste')">Paste Sequence</div>
      <div class="tab" data-tab="upload" onclick="switchTab('upload')">Upload File</div>
    </div>
    <div class="tab-panel active" id="panel-paste">
      <textarea id="sequence" placeholder="Email 1:
Subject: Your subject line here

Your email body here...

---

LinkedIn Connection Request:
Your connection note here...

---

Email 2:
Subject: Follow-up subject line

Your follow-up body here..."></textarea>
    </div>
    <div class="tab-panel" id="panel-upload">
      <div class="drop-zone" id="drop-zone" onclick="document.getElementById('file-input').click()">
        <div class="drop-zone-icon">&#8593;</div>
        <div class="drop-zone-text">Drag and drop a <strong>.txt</strong> file here, or click to browse</div>
        <div class="drop-zone-hint">The file contents will be loaded into the editor</div>
        <input type="file" id="file-input" accept=".txt,text/plain" style="display:none">
      </div>
    </div>
    <div class="file-loaded" id="file-loaded"></div>
    <p class="hint">Label each touch with its channel and number (Email 1, LinkedIn DM, Call Script, etc.) and separate them with ---</p>
  </div>

  <button class="btn" id="audit-btn" onclick="runAudit()">Audit My Sequence</button>

  <div class="error-banner" id="error-banner"></div>

  <div class="loading" id="loading">
    <div class="loading-step" id="step-parse"><span class="spinner"></span> Parsing sequence...</div>
    <div class="loading-step" id="step-eval"><span class="spinner"></span> Evaluating touches...</div>
    <div class="loading-step" id="step-rewrite"><span class="spinner"></span> Writing rewrites...</div>
  </div>

  <div id="results">
    <div class="summary-bar" id="summary-bar"></div>
    <div id="results-body"></div>
    <button class="download-btn" id="download-btn" onclick="downloadAudit()">Download Full Audit</button>
  </div>
</div>

<script>
let rawAudit = "";

function switchTab(name) {
  document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
  document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
  document.querySelector('.tab[data-tab="' + name + '"]').classList.add("active");
  document.getElementById("panel-" + name).classList.add("active");
}

function loadFile(file) {
  if (!file) return;
  const reader = new FileReader();
  reader.onload = function(e) {
    document.getElementById("sequence").value = e.target.result;
    const msg = document.getElementById("file-loaded");
    msg.textContent = "Loaded " + file.name;
    msg.classList.add("visible");
    switchTab("paste");
  };
  reader.readAsText(file);
}

(function() {
  const zone = document.getElementById("drop-zone");
  const input = document.getElementById("file-input");

  input.addEventListener("change", function() { loadFile(this.files[0]); this.value = ""; });

  zone.addEventListener("dragover", function(e) { e.preventDefault(); zone.classList.add("dragover"); });
  zone.addEventListener("dragleave", function() { zone.classList.remove("dragover"); });
  zone.addEventListener("drop", function(e) {
    e.preventDefault();
    zone.classList.remove("dragover");
    const file = e.dataTransfer.files[0];
    if (file) loadFile(file);
  });
})();

function runAudit() {
  const icp = document.getElementById("icp").value.trim();
  const seq = document.getElementById("sequence").value.trim();
  const btn = document.getElementById("audit-btn");
  const icpErr = document.getElementById("icp-error");
  const errBanner = document.getElementById("error-banner");

  icpErr.style.display = "none";
  errBanner.classList.remove("visible");
  document.getElementById("results").classList.remove("visible");

  if (!icp) { icpErr.style.display = "block"; return; }

  btn.disabled = true;
  btn.textContent = "Auditing...";

  const loading = document.getElementById("loading");
  loading.classList.add("active");
  resetSteps();
  activateStep("step-parse");

  setTimeout(() => completeStep("step-parse") || activateStep("step-eval"), 1200);
  setTimeout(() => completeStep("step-eval") || activateStep("step-rewrite"), 2800);

  fetch("/api/audit", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({sequence_text: seq, target_icp: icp})
  })
  .then(r => r.json().then(d => ({ok: r.ok, data: d})))
  .then(({ok, data}) => {
    loading.classList.remove("active");
    btn.disabled = false;
    btn.textContent = "Audit My Sequence";
    if (!ok) {
      errBanner.textContent = data.error;
      errBanner.classList.add("visible");
      return;
    }
    rawAudit = data.raw_audit;
    renderResults(data);
  })
  .catch(() => {
    loading.classList.remove("active");
    btn.disabled = false;
    btn.textContent = "Audit My Sequence";
    errBanner.textContent = "Something went wrong. Check the server logs.";
    errBanner.classList.add("visible");
  });
}

function resetSteps() {
  document.querySelectorAll(".loading-step").forEach(s => {
    s.classList.remove("active","done");
    s.querySelector("span").className = "spinner";
  });
}
function activateStep(id) { document.getElementById(id).classList.add("active"); }
function completeStep(id) {
  const el = document.getElementById(id);
  el.classList.remove("active"); el.classList.add("done");
  el.querySelector("span").className = "check";
}

function renderResults(data) {
  const s = data.summary;
  const sec = data.sections;

  document.getElementById("summary-bar").innerHTML =
    "<div><strong>" + s.total_touches + "</strong> touches parsed</div>" +
    "<div>Channels: <strong>" + s.channels_used.join(", ") + "</strong></div>" +
    s.touches.map(t => "<div>" + t.label + " &mdash; " + t.word_count + " words</div>").join("");

  let html = "";

  if (sec.sequence_overview) {
    html += '<div class="card card-overview"><h2>Sequence Overview</h2><div class="prose">' +
      mdToHtml(sec.sequence_overview.body) + '</div></div>';
  }
  if (sec.whats_working) {
    html += '<div class="card card-green"><h2>What\\x27s Working</h2><div class="prose">' +
      mdToHtml(sec.whats_working.body) + '</div></div>';
  }
  if (sec.weak_touches) {
    html += '<div><h2 style="margin-top:28px;font-size:18px;font-weight:700">Weak Touches</h2>' +
      renderWeakTouches(sec.weak_touches.body) + '</div>';
  }
  if (sec.sequence_arc) {
    html += '<div class="card card-yellow"><h2>Sequence Arc</h2><div class="prose">' +
      mdToHtml(sec.sequence_arc.body) + '</div></div>';
  }
  if (sec.cta_audit) {
    html += '<div class="card"><h2>CTA Audit</h2>' + renderCtaTable(sec.cta_audit.body) + '</div>';
  }
  if (sec.top_3_fixes) {
    html += '<div><h2 style="margin-top:28px;font-size:18px;font-weight:700">Top 3 Fixes</h2>' +
      renderFixes(sec.top_3_fixes.body) + '</div>';
  }

  document.getElementById("results-body").innerHTML = html;
  document.getElementById("results").classList.add("visible");
  document.getElementById("results").scrollIntoView({behavior: "smooth", block: "start"});
}

function renderWeakTouches(body) {
  const blocks = body.split(/\\n(?=\\*\\*Touch )/);
  const touchRegex = /\*\*(?:Touch\s+\d+\s*[-–—]\s*)?(.+?)\*\*/;
  const sevRegex = /\*\*Severity\*\*[:\s]*(Critical|Moderate|Minor)/i;
  const parts = body.split(/(?=\*\*Touch\s)/);

  let html = "";
  for (const part of parts) {
    if (!part.trim()) continue;
    const nameM = part.match(touchRegex);
    const sevM = part.match(sevRegex);
    const name = nameM ? nameM[1].replace(/\*\*/g,"").trim() : "Touch";
    const sev = sevM ? sevM[1] : "";
    const sevLower = sev.toLowerCase();
    const badgeClass = sevLower === "critical" ? "badge-critical" : sevLower === "moderate" ? "badge-moderate" : "badge-minor";

    let problem = "";
    let rewrite = "";
    const probM = part.match(/\*\*Problem\*\*[:\s]*([\s\S]*?)(?=\*\*Severity|$)/i);
    if (probM) problem = probM[1].trim();

    const rewriteM = part.match(/\*\*Rewrite\*\*[:\s]*([\s\S]*?)(?=\*\*Touch|\s*$)/i);
    if (rewriteM) rewrite = rewriteM[1].trim();

    html += '<div class="weak-touch"><div class="weak-header"><h3>' + esc(name) + '</h3>';
    if (sev) html += '<span class="badge ' + badgeClass + '">' + esc(sev) + '</span>';
    html += '</div>';
    if (problem) html += '<p style="font-size:14px;color:#444">' + mdToHtml(problem) + '</p>';
    if (rewrite) {
      const rid = "rw-" + Math.random().toString(36).slice(2,8);
      html += '<div class="rewrite-box" id="' + rid + '">' + esc(rewrite) +
        '<button class="copy-btn" onclick="copyRewrite(\\x27' + rid + '\\x27)">Copy Rewrite</button></div>';
    }
    html += '</div>';
  }
  return html;
}

function renderCtaTable(body) {
  const lines = body.split("\\n").filter(l => l.trim());
  const rows = [];
  const entryRegex = /^\d+\.\s*\*\*(.+?)\*\*[:\s]*(.*)/;
  let cur = null;

  for (const raw of body.split("\\n")) {
    const line = raw.trim();
    const m = line.match(entryRegex);
    if (m) {
      if (cur) rows.push(cur);
      cur = {touch: m[1], rest: m[2]};
    } else if (cur && line) {
      cur.rest += " " + line;
    }
  }
  if (cur) rows.push(cur);

  if (rows.length === 0) return '<div class="prose">' + mdToHtml(body) + '</div>';

  let html = '<table class="cta-table"><thead><tr><th>Touch</th><th>CTA</th><th>Appropriate?</th><th>Recommendation</th></tr></thead><tbody>';
  for (const r of rows) {
    const parts = r.rest.split(/\s*[-–—]\s*/);
    const cta = parts[0] || "";
    const approp = parts[1] || "";
    const rec = parts.slice(2).join(" — ") || "";
    html += '<tr><td>' + esc(r.touch) + '</td><td>' + esc(cta.replace(/^"|"$/g,"")) +
      '</td><td>' + esc(approp) + '</td><td>' + esc(rec) + '</td></tr>';
  }
  html += '</tbody></table>';
  return html;
}

function renderFixes(body) {
  let html = "";
  const fixes = body.split(/(?=\d+\.\s*\*\*)/);
  let n = 1;
  for (const fix of fixes) {
    if (!fix.trim()) continue;
    const cleaned = fix.replace(/^\d+\.\s*/, "");
    html += '<div class="fix-card"><div class="fix-num">' + n + '</div><div class="prose" style="font-size:14px">' +
      mdToHtml(cleaned) + '</div></div>';
    n++;
  }
  return html;
}

function mdToHtml(md) {
  if (!md) return "";
  let h = esc(md);
  h = h.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  h = h.replace(/\*(.+?)\*/g, "<em>$1</em>");
  h = h.replace(/`(.+?)`/g, "<code>$1</code>");
  h = h.replace(/\\n\\n/g, "</p><p>");
  h = h.replace(/\\n- /g, "</p><ul><li>") ;
  h = h.replace(/<\\/li>\\n/g, "</li>");
  h = "<p>" + h + "</p>";
  return h;
}

function esc(s) {
  const d = document.createElement("div");
  d.textContent = s;
  return d.innerHTML;
}

function copyRewrite(id) {
  const el = document.getElementById(id);
  const text = el.textContent.replace("Copy Rewrite","").trim();
  navigator.clipboard.writeText(text).then(() => {
    const btn = el.querySelector(".copy-btn");
    btn.textContent = "Copied!";
    setTimeout(() => btn.textContent = "Copy Rewrite", 1500);
  });
}

function downloadAudit() {
  const blob = new Blob([rawAudit], {type: "text/markdown"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "sequence-audit.md";
  a.click();
  URL.revokeObjectURL(a.href);
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    app.run(port=5005, debug=True)
