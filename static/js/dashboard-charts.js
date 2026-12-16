(function () {
  const dataEl = document.getElementById("chart-data");
  if (!dataEl || typeof Chart === "undefined") return;

  const data = JSON.parse(dataEl.textContent);
  const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

  const GREEN = "#15803d";
  const RED = "#b91c1c";
  const TEAL = "#0f766e";
  const PALETTE = ["#0f766e", "#1d4ed8", "#a16207", "#b91c1c", "#7c3aed", "#0891b2", "#be185d", "#64748b"];

  Chart.defaults.font.family = '"Segoe UI", system-ui, sans-serif';
  Chart.defaults.color = "#6b7789";

  function showEmpty(canvasId) {
    const box = document.getElementById(canvasId).parentElement;
    box.innerHTML = '<p class="empty chart-empty">Sem dados para exibir.</p>';
  }

  function hasData(values) {
    return values.some(function (v) { return v !== 0; });
  }

  const moneyAxis = {
    beginAtZero: true,
    ticks: { callback: function (v) { return brl.format(v); } },
  };
  const moneyTooltip = {
    callbacks: {
      label: function (ctx) { return ctx.dataset.label + ": " + brl.format(ctx.parsed.y); },
    },
  };

  // 1. Receitas x despesas
  (function () {
    const m = data.monthly;
    if (!hasData(m.income) && !hasData(m.expense)) return showEmpty("chart-monthly");
    new Chart(document.getElementById("chart-monthly"), {
      type: "bar",
      data: {
        labels: m.labels,
        datasets: [
          { label: "Receitas", data: m.income, backgroundColor: GREEN, borderRadius: 4 },
          { label: "Despesas", data: m.expense, backgroundColor: RED, borderRadius: 4 },
        ],
      },
      options: {
        maintainAspectRatio: false,
        scales: { y: moneyAxis },
        plugins: { tooltip: moneyTooltip },
      },
    });
  })();

  // 2. Evolução do saldo
  (function () {
    const b = data.balance;
    if (!hasData(b.values)) return showEmpty("chart-balance");
    new Chart(document.getElementById("chart-balance"), {
      type: "line",
      data: {
        labels: b.labels,
        datasets: [{
          label: "Saldo",
          data: b.values,
          borderColor: TEAL,
          backgroundColor: "rgba(15, 118, 110, 0.12)",
          fill: true,
          tension: 0.3,
          pointRadius: 4,
        }],
      },
      options: {
        maintainAspectRatio: false,
        scales: { y: { ticks: moneyAxis.ticks } },
        plugins: { legend: { display: false }, tooltip: moneyTooltip },
      },
    });
  })();

  // 3 a 5. Roscas
  function doughnut(canvasId, series) {
    if (!series.values.length || !hasData(series.values)) return showEmpty(canvasId);
    new Chart(document.getElementById(canvasId), {
      type: "doughnut",
      data: {
        labels: series.labels,
        datasets: [{
          data: series.values,
          backgroundColor: series.labels.map(function (_, i) { return PALETTE[i % PALETTE.length]; }),
          borderWidth: 2,
          borderColor: "#fff",
        }],
      },
      options: {
        maintainAspectRatio: false,
        cutout: "60%",
        plugins: {
          legend: { position: "right" },
          tooltip: {
            callbacks: {
              label: function (ctx) { return ctx.label + ": " + brl.format(ctx.parsed); },
            },
          },
        },
      },
    });
  }

  doughnut("chart-expense-cat", data.expense_categories);
  doughnut("chart-income-cat", data.income_categories);
  doughnut("chart-wallets", data.wallets);
})();