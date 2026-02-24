const pretty = (obj) => JSON.stringify(obj, null, 2);

async function postJson(url, payload) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return await res.json();
}

function formToJson(form) {
  const data = new FormData(form);
  const out = {};
  for (const [k, v] of data.entries()) out[k] = v;
  return out;
}

function bindJsonForm(formId, endpoint, targetId) {
  const form = document.getElementById(formId);
  if (!form) return;
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = formToJson(form);
    ["taxpayer_id", "issue_id"].forEach((n) => {
      if (payload[n] !== undefined) payload[n] = Number(payload[n]);
    });
    ["amount", "value", "commission_pct", "withholding_pct", "rate", "base_pct"].forEach((n) => {
      if (payload[n] !== undefined && payload[n] !== "") payload[n] = Number(payload[n]);
    });
    const data = await postJson(endpoint, payload);
    document.getElementById(targetId).textContent = pretty(data);
  });
}

bindJsonForm("formOnboarding", "/api/onboarding", "onboardingResult");
bindJsonForm("formTaxpayer", "/api/taxpayers", "onboardingResult");
bindJsonForm("formOperation", "/api/operations/classify", "operationResult");
bindJsonForm("formContract", "/api/contracts", "operationResult");
bindJsonForm("formCalculate", "/api/calculate/run", "simulationResult");
bindJsonForm("formCompare", "/api/scenarios/compare", "simulationResult");
bindJsonForm("formClose", "/api/close-period", "simulationResult");
bindJsonForm("formTask", "/api/tasks", "auditResult");
bindJsonForm("formRule", "/api/rules/publish", "auditResult");

const importForm = document.getElementById("formImport");
if (importForm) {
  importForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(importForm);
    const res = await fetch("/api/import/upload", { method: "POST", body: fd });
    const data = await res.json();
    document.getElementById("operationResult").textContent = pretty(data);
  });
}
