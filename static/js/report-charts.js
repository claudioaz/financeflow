(function () {
  const dataEl = document.getElementById("report-chart-data");
  if (!dataEl || typeof Chart === "undefined") return;

  const d = JSON.parse(dataEl.textContent);
  const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  const PALETTE = ["#0f766e", "#1d4ed8", "#a16207", "#b91c1c", "#7c3aed", "#0891b2", "#be185d", "#64748b"];

  Chart.defaults.font.family = '"Segoe UI", system-ui, sans-serif';
  Chart.defaults.color = "#6b7789";

  function showEmpty(id) {
    document.getElementById(id).parentElement.innerHTML =
      '<p class="empty chart-empty">Sem dados para exibir.</p>';
  }
  function hasData(values) {
    return values.some(function (v) { return v !== 0; });
  }
  const moneyTicks = { callback: function (v) { return brl.format(v); } };
  const moneyTooltip = {
    callbacks: { label: function (c) { return c.dataset.label + ": " + brl.format(c.parsed.y); } },
  };

  if (!hasData(d.income) && !hasData(d.expense)) {
    showEmpty("rc-monthly");
  } else {
    new Chart(document.getElementById("rc-monthly"), {
      type: "bar",
      data: {
        labels: d.labels,
        datasets: [
          { label: "Receitas", data: d.income, backgroundColor: "#15803d", borderRadius: 4 },
          { label: "Despesas", data: d.expense, backgroundColor: "#b91c1c", borderRadius: 4 },
        ],
      },
      options: {
        maintainAspectRatio: false,
        scales: { y: { beginAtZero: true, ticks: moneyTicks } },
        plugins: { tooltip: moneyTooltip },
      },
    });
  }

  if (!hasData(d.balance)) {
    showEmpty("rc-balance");
  } else {
    new Chart(document.getElementById("rc-balance"), {
      type: "line",
      data: {
        labels: d.labels,
        datasets: [{
          label: "Saldo", data: d.balance, borderColor: "#0f766e",
          backgroundColor: "rgba(15, 118, 110, 0.12)", fill: true, tension: 0.3, pointRadius: 4,
        }],
      },
      options: {
        maintainAspectRatio: false,
        scales: { y: { ticks: moneyTicks } },
        plugins: { legend: { display: false }, tooltip: moneyTooltip },
      },
    });
  }

  const cats = d.expense_categories;
  if (!cats.values.length) {
    showEmpty("rc-categories");
  } else {
    new Chart(document.getElementById("rc-categories"), {
      type: "doughnut",
      data: {
        labels: cats.labels,
        datasets: [{
          data: cats.values,
          backgroundColor: cats.labels.map(function (_, i) { return PALETTE[i % PALETTE.length]; }),
          borderWidth: 2, borderColor: "#fff",
        }],
      },
      options: {
        maintainAspectRatio: false, cutout: "60%",
        plugins: {
          legend: { position: "right" },
          tooltip: { callbacks: { label: function (c) { return c.label + ": " + brl.format(c.parsed); } } },
        },
      },
    });
  }
})();