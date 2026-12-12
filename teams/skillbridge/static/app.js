let state = {
  employees: [],
  projects: [],
  approvedAssignments: [],
  lastAnalysis: null,
  datasetMode: "official_8",
};

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => el.classList.add("hidden"), 3200);
}

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function api(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error || "Request failed");
  }
  return data;
}

function switchTab(tabName) {
  document.querySelectorAll(".tab").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `tab-${tabName}`);
  });
  if (tabName === "gaps") loadGaps();
  if (tabName === "directory") renderDirectory();
  if (tabName === "portal") renderPortal();
  if (tabName === "metrics") loadMetrics();
}

async function refreshData() {
  const [empRes, projRes] = await Promise.all([
    api("/api/employees"),
    api("/api/projects"),
  ]);
  state.employees = empRes.employees;
  state.approvedAssignments = empRes.approved_assignments || [];
  state.datasetMode = empRes.dataset_mode;
  state.projects = projRes.projects;

  document.getElementById("mode-8").classList.toggle("active", state.datasetMode === "official_8");
  document.getElementById("mode-60").classList.toggle("active", state.datasetMode === "nimbus_60");

  populatePortalSelect();
  renderDirectory();
}

async function switchDataset(mode) {
  await api("/api/dataset/mode", {
    method: "POST",
    body: JSON.stringify({ mode }),
  });
  await refreshData();
  showToast(`Switched dataset to ${mode === "nimbus_60" ? "Nimbus Retail Scale (60)" : "Official Sample (8)"}`);
  await runPresetProject("p001");
}

async function resetDemo() {
  await switchDataset(state.datasetMode);
}

async function runPresetProject(projectId) {
  const proj = state.projects.find((p) => p.id === projectId);
  if (proj) {
    document.getElementById("proj-name").value = proj.name;
    document.getElementById("proj-weeks").value = proj.duration_weeks;
    document.getElementById("proj-desc").value = proj.description;
  }
  const analysis = await api("/api/projects/analyze", {
    method: "POST",
    body: JSON.stringify({ project_id: projectId }),
  });
  state.lastAnalysis = analysis;
  renderStaffingAnalysis(analysis);
}

async function analyzeCustomProject() {
  const name = document.getElementById("proj-name").value.trim() || "Custom Project";
  const duration_weeks = parseInt(document.getElementById("proj-weeks").value || "12", 10);
  const description = document.getElementById("proj-desc").value.trim();
  if (!description) {
    showToast("Enter a project description first.");
    return;
  }
  const analysis = await api("/api/projects/analyze", {
    method: "POST",
    body: JSON.stringify({ name, duration_weeks, description }),
  });
  state.lastAnalysis = analysis;
  renderStaffingAnalysis(analysis);
}

function renderStaffingAnalysis(data) {
  const out = document.getElementById("staffing-output");
  const s = data.summary;
  const proj = data.project;

  const summaryHtml = `
    <div class="card">
      <div class="card-header-row">
        <div>
          <h2>${esc(proj.name)} — Staffing Plan</h2>
          <p class="muted">${esc(proj.description)} (${proj.duration_weeks} weeks • extraction: <strong>${esc(proj.extraction_mode)}</strong>)</p>
        </div>
        <span class="badge badge-hidden">${s.hidden_talent_discoveries} Hidden Talent Match(es)</span>
      </div>
      <div class="kpi-grid">
        <div class="kpi"><div class="val">${s.filled_internally} / ${s.total_roles}</div><div class="lbl">Roles Filled Internally (${s.internal_fill_rate_percent}%)</div></div>
        <div class="kpi"><div class="val">${s.reallocation_candidates}</div><div class="lbl">Need Capacity Reallocation</div></div>
        <div class="kpi"><div class="val">${s.external_hires_needed}</div><div class="lbl">External Hires Needed</div></div>
        <div class="kpi"><div class="val">INR ${Number(s.estimated_cost_savings_inr).toLocaleString()}</div><div class="lbl">Est. Hiring Cost Saved</div></div>
      </div>
      <p class="muted" style="margin:0">${esc(s.assumptions_note)}</p>
    </div>
  `;

  const rolesHtml = data.roles.map((r) => {
    const rec = r.recommendation;
    const badgeClass = `badge-${rec.badge}`;
    const candsHtml = r.candidates.map((c) => {
      const cardClasses = [
        "cand-card",
        c.is_hidden_talent_match ? "hidden-highlight" : "",
        c.availability_status === "unavailable" ? "blocked" : "",
      ].join(" ");

      const availBadge =
        c.availability_status === "available"
          ? `<span class="badge badge-ready">${c.availability_percent}% free</span>`
          : c.availability_status === "partial"
          ? `<span class="badge badge-reallocate">${c.availability_percent}% free (needs ${c.required_allocation_percent}%)</span>`
          : `<span class="badge badge-hire">0% free (Booked)</span>`;

      const hiddenBadge = c.is_hidden_talent_match
        ? `<span class="badge badge-hidden">Hidden Talent: ${esc(c.hidden_matched_skills.join(", "))}</span>`
        : "";

      const isApproved = state.approvedAssignments.some(
        (a) => a.project_id === proj.id && a.role === r.role && a.employee_id === c.employee_id && a.decision === "approved"
      );

      const learningHtml = c.learning_plan.length
        ? `<div class="learning-box"><strong>Learning path:</strong> ${c.learning_plan.map((lp) => `${esc(lp.skill)} (~${lp.estimated_days}d): ${esc(lp.plan)}`).join(" | ")}</div>`
        : "";

      return `
        <div class="${cardClasses}">
          <div>
            <div class="cand-header">
              <div>
                <strong>${esc(c.name)}</strong>
                <div class="muted" style="margin:0">${esc(c.title)} • ${esc(c.department)} (${esc(c.location)})</div>
              </div>
              <div class="score-box">
                <strong>${c.overall_score}</strong>
                <span>fit ${c.skill_fit_percent}%</span>
              </div>
            </div>
            <div class="pill-wrap" style="margin:8px 0">
              ${availBadge}
              ${hiddenBadge}
            </div>
            <ul class="evidence-list">
              ${c.reasons.map((reason) => `<li>${esc(reason)}</li>`).join("")}
            </ul>
            ${learningHtml}
          </div>
          <div class="actions-row" style="justify-content:space-between; margin-top:6px;">
            <span class="muted" style="margin:0; font-size:0.78rem;">${isApproved ? "Approved by manager" : "Requires human approval"}</span>
            <div class="actions-row">
              <button class="btn-approve" onclick="decideAssignment('${esc(proj.id)}','${esc(proj.name)}','${esc(r.role)}','${esc(c.employee_id)}',${r.allocation_percent},'approved')">${isApproved ? "Approved" : "Approve"}</button>
              <button class="btn-decline" onclick="decideAssignment('${esc(proj.id)}','${esc(proj.name)}','${esc(r.role)}','${esc(c.employee_id)}',${r.allocation_percent},'declined')">Decline</button>
            </div>
          </div>
        </div>
      `;
    }).join("");

    return `
      <div class="role-card">
        <div class="role-top">
          <div>
            <h3>${esc(r.role)} <span class="muted">(${esc(r.level)} • ${r.allocation_percent}% allocation)</span></h3>
            <div class="pill-wrap">
              ${r.required_skills.map((sk) => `<span class="badge badge-skill">${esc(sk)}</span>`).join("")}
            </div>
          </div>
          <div style="text-align:right; max-width:440px;">
            <span class="badge ${badgeClass}">${esc(rec.action)}</span>
            <div class="muted" style="margin:6px 0 0 0;">${esc(rec.summary)}</div>
          </div>
        </div>
        <div class="cand-list">${candsHtml}</div>
      </div>
    `;
  }).join("");

  out.innerHTML = summaryHtml + rolesHtml;
}

async function decideAssignment(projectId, projectName, role, employeeId, alloc, decision) {
  await api("/api/assignments/decide", {
    method: "POST",
    body: JSON.stringify({
      project_id: projectId,
      project_name: projectName,
      role,
      employee_id: employeeId,
      allocation_percent: alloc,
      decision,
    }),
  });
  await refreshData();
  if (state.lastAnalysis) {
    if (state.lastAnalysis.project.id && state.projects.some((p) => p.id === state.lastAnalysis.project.id)) {
      await runPresetProject(state.lastAnalysis.project.id);
    } else {
      await analyzeCustomProject();
    }
  }
  showToast(`Assignment ${decision} for ${employeeId} (${role}).`);
}

async function loadGaps() {
  const data = await api("/api/gaps");
  const covered = data.gaps.filter((g) => g.status.startsWith("Covered")).length;
  const critical = data.gaps.filter((g) => g.status.startsWith("Critical")).length;
  const constrained = data.gaps.length - covered - critical;

  document.getElementById("gaps-summary").innerHTML = `
    <div class="kpi"><div class="val">${data.total_employees}</div><div class="lbl">Employees Indexed</div></div>
    <div class="kpi"><div class="val">${covered}</div><div class="lbl">Skills Covered Internally</div></div>
    <div class="kpi"><div class="val">${constrained}</div><div class="lbl">Capacity Constrained</div></div>
    <div class="kpi"><div class="val">${critical}</div><div class="lbl">Critical Gaps (Train/Hire)</div></div>
  `;

  const rows = data.gaps.map((g) => {
    const badgeCls = g.status.startsWith("Covered")
      ? "badge-ready"
      : g.status.startsWith("Critical")
      ? "badge-hire"
      : "badge-reallocate";
    const pct = g.demand_alloc_pct > 0 ? Math.min(100, Math.round((g.available_capacity_pct / g.demand_alloc_pct) * 100)) : 100;
    return `
      <tr>
        <td><strong>${esc(g.skill)}</strong><div class="muted" style="margin:0;font-size:0.78rem">${esc(g.projects.join(", "))}</div></td>
        <td>${g.roles_needing} role(s) (${g.demand_alloc_pct}%)</td>
        <td>${g.internal_people_available}/${g.internal_people_total} free (${g.available_capacity_pct}% cap)
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
        </td>
        <td>${g.hidden_talent_count > 0 ? `<span class="badge badge-hidden">${g.hidden_talent_count} hidden</span>` : "—"}</td>
        <td><span class="badge ${badgeCls}">${esc(g.status)}</span></td>
      </tr>
    `;
  }).join("");

  document.getElementById("gaps-table-wrap").innerHTML = `
    <table>
      <thead>
        <tr><th>Skill</th><th>Project Demand</th><th>Available Supply</th><th>Hidden Talent</th><th>Status</th></tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

function fillSampleCv() {
  document.getElementById("cv-input").value =
    "Built the monthly cash-flow forecast in Python using ARIMA and Prophet; replaced a manual Excel process. Built a small ReactJS dashboard with Looker Studio charts. Google UX Design Certificate.";
}

async function extractCvDemo() {
  const text = document.getElementById("cv-input").value.trim();
  if (!text) return showToast("Paste CV or project text first.");
  const res = await api("/api/cv/extract", {
    method: "POST",
    body: JSON.stringify({ text }),
  });
  document.getElementById("cv-output").innerHTML = `
    <div class="pill-wrap" style="margin-bottom:10px;">
      ${res.skills.map((s) => `<span class="badge badge-skill">${esc(s.skill)} • ${esc(s.proficiency)} (${Math.round(s.confidence * 100)}%)</span>`).join("")}
    </div>
    <ul class="evidence-list">
      ${res.skills.map((s) => `<li><strong>${esc(s.skill)}:</strong> [${esc(s.evidence[0].source_type)}] "${esc(s.evidence[0].quote)}"</li>`).join("")}
    </ul>
  `;
}

async function addEmployee() {
  const name = document.getElementById("new-name").value.trim() || "New Employee";
  const title = document.getElementById("new-title").value.trim() || "Analyst";
  const department = document.getElementById("new-dept").value.trim() || "Operations";
  const availability_percent = parseInt(document.getElementById("new-avail").value || "50", 10);
  const project_history = document
    .getElementById("new-history")
    .value.split("\n")
    .map((s) => s.trim())
    .filter(Boolean);

  await api("/api/employees", {
    method: "POST",
    body: JSON.stringify({ name, title, department, availability_percent, project_history }),
  });
  await refreshData();
  showToast(`Added ${name} and extracted evidence-backed profile.`);
}

function renderDirectory() {
  const q = (document.getElementById("dir-search")?.value || "").toLowerCase();
  const list = state.employees.filter((e) => {
    if (!q) return true;
    const blob = `${e.name} ${e.title} ${e.department} ${e.skills.map((s) => s.skill).join(" ")}`.toLowerCase();
    return blob.includes(q);
  });

  document.getElementById("directory-grid").innerHTML = list.map((e) => `
    <div class="cand-card ${e.hidden_skills.length ? "hidden-highlight" : ""}">
      <div>
        <div class="cand-header">
          <div>
            <strong>${esc(e.name)}</strong> <span class="muted">(${esc(e.id)})</span>
            <div class="muted" style="margin:0">${esc(e.title)} • ${esc(e.department)} • ${esc(e.location)}</div>
          </div>
          <span class="badge ${e.availability_percent > 0 ? "badge-ready" : "badge-hire"}">${e.availability_percent}% free</span>
        </div>
        ${e.hidden_skills.length ? `<div class="pill-wrap"><span class="badge badge-hidden">Hidden: ${esc(e.hidden_skills.join(", "))}</span></div>` : ""}
        <div class="pill-wrap">
          ${e.skills.map((s) => `<span class="badge badge-skill" title="Confidence ${Math.round(s.confidence*100)}%">${esc(s.skill)} (${esc(s.proficiency)})</span>`).join("")}
        </div>
      </div>
      <div class="muted" style="margin:0; font-size:0.78rem;">
        Top evidence: "${esc(e.project_history[0] || e.certifications[0] || "Self-reported only")}"
      </div>
    </div>
  `).join("");
}

function populatePortalSelect() {
  const sel = document.getElementById("portal-emp-select");
  const prev = sel.value || "e001";
  sel.innerHTML = state.employees
    .map((e) => `<option value="${esc(e.id)}">${esc(e.name)} — ${esc(e.title)}</option>`)
    .join("");
  if (state.employees.some((e) => e.id === prev)) sel.value = prev;
}

function renderPortal() {
  const empId = document.getElementById("portal-emp-select").value;
  const emp = state.employees.find((e) => e.id === empId);
  if (!emp) return;

  const empSkillSet = new Set(emp.skills.map((s) => s.skill));
  const fittingRoles = [];
  state.projects.forEach((p) => {
    p.roles.forEach((r) => {
      const overlap = r.skills.filter((sk) => empSkillSet.has(sk));
      if (overlap.length > 0) {
        fittingRoles.push({ project: p.name, role: r.role, overlap, alloc: r.allocation_percent });
      }
    });
  });

  document.getElementById("portal-content").innerHTML = `
    <div class="split-2">
      <div>
        <h3>Your Extracted Skill Profile (${esc(emp.name)})</h3>
        <p class="muted">${esc(emp.title)} • ${emp.availability_percent}% available</p>
        <table>
          <thead><tr><th>Skill</th><th>Level</th><th>Evidence Source</th><th>Action</th></tr></thead>
          <tbody>
            ${emp.skills.map((s) => `
              <tr>
                <td><strong>${esc(s.skill)}</strong> ${s.is_hidden_talent ? `<span class="badge badge-hidden">Hidden</span>` : ""}</td>
                <td>${esc(s.proficiency)} (${Math.round(s.confidence * 100)}%)</td>
                <td style="font-size:0.8rem">${esc(s.evidence[0]?.source_type || "")}: "${esc(s.evidence[0]?.quote || "")}"</td>
                <td><button class="btn-decline btn-sm" onclick="correctSkill('${esc(emp.id)}','remove','${esc(s.skill)}')">Remove</button></td>
              </tr>
            `).join("")}
          </tbody>
        </table>
        <div class="actions-row mt-16">
          <input id="portal-add-skill" type="text" placeholder="Add or verify a skill (e.g. SQL)" />
          <button class="btn-primary" onclick="addPortalSkill('${esc(emp.id)}')">Add &amp; Verify</button>
        </div>
      </div>

      <div>
        <h3>Open Internal Projects Matching Your Skills</h3>
        <div class="stack" style="margin-top:8px;">
          ${fittingRoles.length ? fittingRoles.map((f) => `
            <div class="cand-card">
              <div>
                <strong>${esc(f.role)}</strong> — <span class="muted">${esc(f.project)}</span>
                <div class="pill-wrap">${f.overlap.map((o) => `<span class="badge badge-skill">${esc(o)}</span>`).join("")}</div>
              </div>
              <div class="actions-row" style="justify-content:space-between">
                <span class="muted" style="margin:0">${f.alloc}% allocation</span>
                <button class="btn-secondary btn-sm" onclick="showToast('Interest noted for ${esc(f.role)}!')">Express Interest</button>
              </div>
            </div>
          `).join("") : `<p class="muted">No open role matches right now.</p>`}
        </div>
      </div>
    </div>
  `;
}

async function correctSkill(empId, action, skill) {
  await api(`/api/employees/${empId}/correct`, {
    method: "POST",
    body: JSON.stringify({ action, skill }),
  });
  await refreshData();
  renderPortal();
  showToast(`Profile updated: ${action}ed '${skill}'.`);
}

async function addPortalSkill(empId) {
  const input = document.getElementById("portal-add-skill");
  const skill = input.value.trim();
  if (!skill) return;
  await correctSkill(empId, "add", skill);
  input.value = "";
}

async function loadMetrics() {
  const m = await api("/api/metrics");
  document.getElementById("metrics-output").innerHTML = `
    <div class="kpi-grid">
      <div class="kpi"><div class="val">${m.extraction.precision_percent}% / ${m.extraction.recall_percent}%</div><div class="lbl">Extraction Precision / Recall (${m.extraction.cv_count} CVs)</div></div>
      <div class="kpi"><div class="val">${m.matching.top3_hit_rate_percent}%</div><div class="lbl">Top-3 Match Quality (${m.matching.project_count} projects)</div></div>
      <div class="kpi"><div class="val">${m.matching.internal_fill_rate_percent}%</div><div class="lbl">Internal Role Fill Rate</div></div>
      <div class="kpi"><div class="val">${m.matching.hidden_talent_rate_percent}%</div><div class="lbl">Hidden Talent Discovery Rate</div></div>
    </div>
    <div class="split-2">
      <div class="cand-card">
        <h3>Measurement Method</h3>
        <p class="muted">${esc(m.extraction.method)}. TP=${m.extraction.true_positives}, FP=${m.extraction.false_positives}, FN=${m.extraction.false_negatives} (F1: ${m.extraction.f1_percent}%).</p>
        <p class="muted" style="margin:0">${esc(m.matching.method)}.</p>
      </div>
      <div class="cand-card">
        <h3>Responsible AI &amp; Privacy Guardrails</h3>
        <ul class="evidence-list">
          <li>Protected attributes stripped &amp; blocked: <strong>${m.ethics_audit.protected_attributes_blocked ? "PASS" : "FAIL"}</strong> (tested: ${esc(m.ethics_audit.stripped_fields_in_test.join(", "))})</li>
          <li>Private chat / surveillance used: <strong>${m.ethics_audit.surveillance_sources_used ? "Yes" : "No (Strictly prohibited)"}</strong></li>
          <li>Human-in-the-loop approval required: <strong>${m.ethics_audit.human_in_the_loop_required ? "Yes" : "No"}</strong></li>
        </ul>
      </div>
    </div>
  `;
}

window.addEventListener("DOMContentLoaded", async () => {
  await refreshData();
  await runPresetProject("p001");
});
