
let chartInstance = null;
let chartData = null;
let activeMetric = "temperature";

// Fetch chart data from Flask
async function initChart() {
    try {
        const response = await fetch("/api/chart");

        if (!response.ok) {
            throw new Error("Unable to fetch chart data");
        }

        chartData = await response.json();

        console.log("Received chart data:", chartData);

        if (
            !chartData ||
            !Array.isArray(chartData.labels) ||
            chartData.labels.length === 0
        ) {
            showChartError("No sensor readings available.");
            return;
        }

        buildChart(activeMetric);

    } catch (error) {
        console.error("Chart loading error:", error);
        showChartError("Unable to load sensor readings.");
    }
}

// Display error without removing canvas
function showChartError(message) {
    const container = document.querySelector(".chart-wrap");
    if (!container) return;

    let errorElement = document.getElementById("chart-error");

    if (!errorElement) {
        errorElement = document.createElement("p");
        errorElement.id = "chart-error";

        errorElement.style.cssText =
            "color:#f87171;text-align:center;padding:40px;";

        container.appendChild(errorElement);
    }

    errorElement.textContent = message;
}

// Build sensor chart
function buildChart(metric) {
    const canvas = document.getElementById("sensorChart");

    if (!canvas || !chartData) return;

    const errorElement = document.getElementById("chart-error");
    if (errorElement) errorElement.remove();

    activeMetric = metric;

    const labels = chartData.labels || [];
    const values = chartData[metric] || [];

    if (!labels.length || !values.length) {
        showChartError("No readings available for " + metric);
        return;
    }

    if (labels.length !== values.length) {
        showChartError("Invalid sensor data received.");
        return;
    }

    // Identify anomaly points
    const anomalyIdxs = new Set(
        (chartData.anomaly_idx || []).map(String)
    );

    const pointColors = labels.map(label =>
        anomalyIdxs.has(String(label))
            ? "rgba(248,113,113,1)"
            : "rgba(74,222,128,0.7)"
    );

    const pointRadii = labels.map(label =>
        anomalyIdxs.has(String(label)) ? 6 : 3
    );

    const pointBorder = labels.map(label =>
        anomalyIdxs.has(String(label))
            ? "rgba(248,113,113,1)"
            : "rgba(74,222,128,0.4)"
    );

    // Destroy previous chart
    if (chartInstance) {
        chartInstance.destroy();
    }

    // Create chart
    chartInstance = new Chart(canvas, {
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

                backgroundColor: (context) => {
                    const gradient =
                        context.chart.ctx.createLinearGradient(
                            0, 0, 0, 280
                        );

                    gradient.addColorStop(
                        0, "rgba(74,222,128,0.12)"
                    );

                    gradient.addColorStop(
                        1, "rgba(74,222,128,0)"
                    );

                    return gradient;
                },

                tension: 0.3
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            interaction: {
                intersect: false,
                mode: "index"
            },

            plugins: {
                legend: {
                    display: false
                },

                tooltip: {
                    backgroundColor: "#1a1e1a",
                    borderColor: "rgba(255,255,255,0.1)",
                    borderWidth: 1,
                    titleColor: "#e8ece8",
                    bodyColor: "#6e7a6e",
                    padding: 12,

                    callbacks: {
                        label: (context) => {
                            const label = String(
                                labels[context.dataIndex]
                            );

                            const isAnomaly =
                                anomalyIdxs.has(label);

                            return ` ${metric}: ${context.parsed.y} ${
                                isAnomaly ? "⚠ ANOMALY" : "✓ Normal"
                            }`;
                        }
                    }
                }
            },

            scales: {
                x: {
                    grid: {
                        color: "rgba(255,255,255,0.04)"
                    },

                    ticks: {
                        color: "#6e7a6e",

                        font: {
                            family: "'IBM Plex Mono'",
                            size: 11
                        },

                        maxTicksLimit: 20
                    }
                },

                y: {
                    grid: {
                        color: "rgba(255,255,255,0.04)"
                    },

                    ticks: {
                        color: "#6e7a6e",

                        font: {
                            family: "'IBM Plex Mono'",
                            size: 11
                        }
                    }
                }
            }
        }
    });
}

// Switch chart tabs
function switchChart(metric, btn) {
    document.querySelectorAll(".chart-tab").forEach(button => {
        button.classList.remove("active");
    });

    btn.classList.add("active");

    buildChart(metric);
}

// Initialize chart
window.addEventListener("DOMContentLoaded", initChart);
