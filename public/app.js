const analyzeForm = document.querySelector("#analyze-form");
const analyzeStatus = document.querySelector("#analyze-status");
const analyzeResult = document.querySelector("#analyze-result");

const rankForm = document.querySelector("#rank-form");
const rankStatus = document.querySelector("#rank-status");
const rankResult = document.querySelector("#rank-result");
const thresholdInput = document.querySelector('input[name="threshold"]');
const thresholdValue = document.querySelector("#threshold-value");

thresholdInput.addEventListener("input", () => {
  thresholdValue.textContent = `${thresholdInput.value}%`;
});

analyzeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setLoading(analyzeStatus, analyzeResult, true, "Analyzing resume...");
  toggleButton(analyzeForm, true);

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      body: new FormData(analyzeForm),
    });
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "Unable to analyze the resume.");
    }

    analyzeResult.innerHTML = renderSingleResult(data);
    analyzeResult.classList.remove("hidden");
    analyzeStatus.textContent = "Analysis complete.";
  } catch (error) {
    analyzeResult.classList.add("hidden");
    analyzeStatus.textContent = error.message;
  } finally {
    toggleButton(analyzeForm, false);
  }
});

rankForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setLoading(rankStatus, rankResult, true, "Running ATS simulation...");
  toggleButton(rankForm, true);

  try {
    const response = await fetch("/api/rank", {
      method: "POST",
      body: new FormData(rankForm),
    });
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "Unable to run ATS simulation.");
    }

    rankResult.innerHTML = renderRankResult(data);
    rankResult.classList.remove("hidden");
    rankStatus.textContent = "ATS simulation complete.";
    bindDownloadButton(data.rankings);
  } catch (error) {
    rankResult.classList.add("hidden");
    rankStatus.textContent = error.message;
  } finally {
    toggleButton(rankForm, false);
  }
});

function setLoading(statusEl, resultEl, clearResult, message) {
  statusEl.textContent = message;
  if (clearResult) {
    resultEl.classList.add("hidden");
    resultEl.innerHTML = "";
  }
}

function toggleButton(form, disabled) {
  const button = form.querySelector('button[type="submit"]');
  button.disabled = disabled;
}

function renderSingleResult(data) {
  return `
    <div class="metrics-grid">
      ${metricCard("Match Score", `${data.match_score}%`)}
      ${metricCard("ATS Score", `${data.ats_score}%`)}
      ${metricCard("Skill Coverage", `${data.skill_coverage}%`)}
      ${metricCard("Semantic Similarity", `${data.semantic_similarity}%`)}
    </div>

    <h3 class="section-title">Candidate</h3>
    <div class="info-card">
      <strong>${escapeHtml(data.candidate_name)}</strong>
      <p class="mono">${escapeHtml(data.source_file)}</p>
      <p>${[data.email, data.phone].filter(Boolean).map(escapeHtml).join(" | ") || "No contact details detected."}</p>
    </div>

    <h3 class="section-title">Matched Skills</h3>
    <div class="chips">${renderChipList(data.matched_skills, "success", "No strong matched skills detected.")}</div>

    <h3 class="section-title">Missing Skills</h3>
    <div class="chips">${renderChipList(data.missing_skills, "warning", "No major skill gaps detected.")}</div>

    <h3 class="section-title">Suggestions</h3>
    <div class="card-grid">
      ${(data.suggestions || []).map((item) => `<div class="info-card">${escapeHtml(item)}</div>`).join("") || '<div class="info-card">No suggestions generated.</div>'}
    </div>

    <h3 class="section-title">ATS Keyword Hits</h3>
    ${renderKeywordHits(data.keyword_hits)}
  `;
}

function renderRankResult(data) {
  return `
    <div class="metrics-grid">
      ${metricCard("Threshold", `${data.threshold}%`)}
      ${metricCard("Resumes Ranked", `${data.rankings.length}`)}
      ${metricCard("Shortlisted", `${data.shortlisted.length}`)}
      ${metricCard("Failures", `${data.failures.length}`)}
    </div>

    <h3 class="section-title">Ranking Table</h3>
    ${renderRankingTable(data.rankings)}

    <div class="panel-actions" style="margin-top:16px;">
      <button id="download-csv" type="button" class="button-secondary">Download CSV</button>
    </div>

    <h3 class="section-title">Top Candidate</h3>
    <div class="info-card">
      <strong>${escapeHtml(data.top_candidate.candidate_name)}</strong>
      <p>Match Score: ${data.top_candidate.match_score}% | ATS Score: ${data.top_candidate.ats_score}%</p>
      <p>Matched skills: ${escapeHtml((data.top_candidate.matched_skills || []).join(", ") || "None detected")}</p>
      <p>Missing skills: ${escapeHtml((data.top_candidate.missing_skills || []).join(", ") || "No major gaps detected")}</p>
    </div>

    ${data.failures.length ? `<h3 class="section-title">Failed Files</h3>${renderFailures(data.failures)}` : ""}
  `;
}

function renderKeywordHits(hits) {
  if (!hits || !hits.length) {
    return '<div class="info-card">No ATS keyword hits detected.</div>';
  }

  return `
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Keyword</th>
            <th>Hits</th>
          </tr>
        </thead>
        <tbody>
          ${hits.map((hit) => `
            <tr>
              <td>${escapeHtml(hit.keyword)}</td>
              <td>${hit.hits}</td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </div>
  `;
}

function renderRankingTable(rows) {
  return `
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Rank</th>
            <th>Candidate</th>
            <th>File</th>
            <th>Match</th>
            <th>ATS</th>
            <th>Coverage</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          ${rows.map((row) => `
            <tr>
              <td>${row.rank}</td>
              <td>${escapeHtml(row.candidate_name)}</td>
              <td class="mono">${escapeHtml(row.source_file)}</td>
              <td>${row.match_score}%</td>
              <td>${row.ats_score}%</td>
              <td>${row.skill_coverage}%</td>
              <td><span class="${row.status === "Shortlisted" ? "tag-pass" : "tag-fail"}">${row.status}</span></td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </div>
  `;
}

function renderFailures(failures) {
  return failures.map((item) => `
    <div class="info-card">
      <strong>${escapeHtml(item.file)}</strong>
      <p>${escapeHtml(item.error)}</p>
    </div>
  `).join("");
}

function renderChipList(items, tone, emptyText) {
  if (!items || !items.length) {
    return `<span class="chip neutral">${escapeHtml(emptyText)}</span>`;
  }

  return items.map((item) => `<span class="chip ${tone}">${escapeHtml(item)}</span>`).join("");
}

function metricCard(label, value) {
  return `
    <div class="metric-card">
      <span class="metric-label">${escapeHtml(label)}</span>
      <span class="metric-value">${escapeHtml(value)}</span>
    </div>
  `;
}

function bindDownloadButton(rows) {
  const button = document.querySelector("#download-csv");
  if (!button) {
    return;
  }

  button.addEventListener("click", () => {
    const csv = toCsv(rows);
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "ats_ranking.csv";
    anchor.click();
    URL.revokeObjectURL(url);
  }, { once: true });
}

function toCsv(rows) {
  const headers = ["rank", "candidate_name", "source_file", "match_score", "ats_score", "skill_coverage", "matched_skills_count", "missing_skills_count", "status"];
  const lines = [
    headers.join(","),
    ...rows.map((row) => headers.map((header) => csvEscape(row[header])).join(",")),
  ];
  return lines.join("\n");
}

function csvEscape(value) {
  const stringValue = String(value ?? "");
  return `"${stringValue.replaceAll('"', '""')}"`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
