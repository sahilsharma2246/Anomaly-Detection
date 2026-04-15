/**
 * chart.js (static/js/chart.js)
 * ─────────────────────────────
 * Fetches sensor data from /api/chart and renders an interactive
 * Chart.js line chart. Anomaly points are marked in red.
 */

let chartInstance = null;
let chartData     = null;
let activeMetric  = "temperature";

// Fetch data from Flask API and build the chart
async function initChart() {
  try {
    const resp = await fetch("/api/chart");
    chartData  = await resp.json();
    if (!chartData || !chartData.labels) return;
    buildChart(activeMetric);
  } catch (e) {
    console.error("Chart load error:", e);
  }
}

function buildChart(metric) {
  const ctx    = document.getElementById("sensorChart");
  if (!ctx || !chartData) return;

  activeMetric = metric;

  const values      = chartData[metric] || [];
  const anomalyIdxs = new Set(chartData.anomaly_idx || []);
  const labels      = chartData.labels || [];

  // Build per-point colors: red for anomaly, green for normal
  const pointColors = labels.map((_, i) =>
    anomalyIdxs.has(i) ? "rgba(248,113,113,1)" : "rgba(74,222,128,0.7)"
  );
  const pointRadii = labels.map((_, i) =>
    anomalyIdxs.has(i) ? 6 : 3
  );
  const pointBorder = labels.map((_, i) =>
    anomalyIdxs.has(i) ? "rgba(248,113,113,1)" : "rgba(74,222,128,0.4)"
  );

  // Destroy previous chart if exists
  if (chartInstance) chartInstance.destroy();

  chartInstance = new Chart(ctx, {
    type: "line",
    data: {
      labels: labels,
      datasets: [{
        label: metric.charAt(0).toUpperCase() + metric.slice(1),
        data: values,
        borderColor: "rgba(74,222,128,0.5)",
        borderWidth: 1.5,
        pointBackgroundColor: pointColors,
        pointBorderColor: pointBorder,
        pointRadius: pointRadii,
        pointHoverRadius: 8,
        fill: true,
        backgroundColor: (ctx) => {
          const gradient = ctx.chart.ctx.createLinearGradient(0, 0, 0, 280);
          gradient.addColorStop(0, "rgba(74,222,128,0.12)");
          gradient.addColorStop(1, "rgba(74,222,128,0.0)");
          return gradient;
        },
        tension: 0.3,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { intersect: false, mode: "index" },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "#1a1e1a",
          borderColor: "rgba(255,255,255,0.1)",
          borderWidth: 1,
          titleColor: "#e8ece8",
          bodyColor: "#6e7a6e",
          padding: 12,
          callbacks: {
            label: (ctx) => {
              const idx = ctx.dataIndex;
              const isAnomaly = anomalyIdxs.has(idx);
              return `  ${metric}: ${ctx.parsed.y}  ${isAnomaly ? "⚠ ANOMALY" : "✓ Normal"}`;
            }
          }
        }
      },
      scales: {
        x: {
          grid: { color: "rgba(255,255,255,0.04)" },
          ticks: {
            color: "#6e7a6e", font: { family: "'IBM Plex Mono'", size: 11 },
            maxTicksLimit: 20
          },
          border: { color: "rgba(255,255,255,0.08)" }
        },
        y: {
          grid: { color: "rgba(255,255,255,0.04)" },
          ticks: { color: "#6e7a6e", font: { family: "'IBM Plex Mono'", size: 11 } },
          border: { color: "rgba(255,255,255,0.08)" }
        }
      }
    }
  });
}

// Called by chart tab buttons in results.html
function switchChart(metric, btn) {
  document.querySelectorAll(".chart-tab").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  buildChart(metric);
}

// Init on page load
window.addEventListener("DOMContentLoaded", initChart);
