/**
 * AquaTrack – Chart.js Analytics & Dashboard Visualizations
 */
(function () {
  if (typeof Chart === "undefined") return;

  Chart.defaults.font.family = "'Plus Jakarta Sans', 'Inter', sans-serif";
  Chart.defaults.color = "#556E87";

  const chartInstances = {};

  function destroyIfExists(key) {
    if (chartInstances[key]) {
      chartInstances[key].destroy();
      delete chartInstances[key];
    }
  }

  function formatLitresTooltip(ctx) {
    const val = ctx.parsed.y !== undefined ? ctx.parsed.y : ctx.parsed;
    return ` ${ctx.dataset.label || ctx.label}: ${Number(val).toLocaleString()} L`;
  }

  // ---------------- Dashboard Charts ----------------
  const dashDataEl = document.getElementById("dashboardChartsData");
  if (dashDataEl) {
    const data = JSON.parse(dashDataEl.textContent);

    const weekCanvas = document.getElementById("dashboardWeeklyChart");
    if (weekCanvas) {
      new Chart(weekCanvas, {
        type: "bar",
        data: {
          labels: data.last7Days.labels,
          datasets: [
            {
              label: "Daily Usage (L)",
              data: data.last7Days.values,
              backgroundColor: "rgba(14, 165, 233, 0.85)",
              hoverBackgroundColor: "#0284C7",
              borderRadius: 8,
              borderSkipped: false,
              barPercentage: 0.6,
            },
            {
              type: "line",
              label: "Daily Goal (L)",
              data: data.last7Days.goalLine,
              borderColor: "#0B1F3A",
              borderDash: [6, 5],
              borderWidth: 2,
              pointRadius: 0,
              fill: false,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "top", align: "end" },
            tooltip: {
              callbacks: { label: formatLitresTooltip },
            },
          },
          scales: {
            y: {
              beginAtZero: true,
              grid: { color: "#EEF4FA" },
              ticks: { callback: (v) => `${v} L` },
            },
            x: { grid: { display: false } },
          },
        },
      });
    }

    const catCanvas = document.getElementById("dashboardCategoryChart");
    if (catCanvas) {
      const hasValues = data.categories.values.some((v) => v > 0);
      new Chart(catCanvas, {
        type: "doughnut",
        data: {
          labels: hasValues ? data.categories.labels : ["No Usage Recorded Yet"],
          datasets: [
            {
              data: hasValues ? data.categories.values : [1],
              backgroundColor: hasValues ? data.categories.colors : ["#E2E8F0"],
              borderWidth: 2,
              borderColor: "#FFFFFF",
              hoverOffset: 8,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: "66%",
          plugins: {
            legend: { position: "bottom", labels: { padding: 14, usePointStyle: true } },
            tooltip: {
              callbacks: {
                label: (ctx) =>
                  hasValues ? ` ${ctx.label}: ${Number(ctx.parsed).toLocaleString()} L` : " No records logged yet",
              },
            },
          },
        },
      });
    }
  }

  // ---------------- Analytics Page Charts ----------------
  const analyticsDataEl = document.getElementById("analyticsDataJson");
  if (analyticsDataEl) {
    let initialData = JSON.parse(analyticsDataEl.textContent);
    renderAnalyticsCharts(initialData);

    const rangeButtons = document.querySelectorAll(".js-analytics-range");
    rangeButtons.forEach((btn) => {
      btn.addEventListener("click", async () => {
        const days = btn.dataset.days;
        rangeButtons.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");

        try {
          const response = await fetch(`/api/analytics/?days=${days}`);
          if (!response.ok) return;
          const freshData = await response.json();
          renderAnalyticsCharts(freshData);
        } catch (err) {
          console.error("Failed to refresh analytics:", err);
        }
      });
    });
  }

  function renderAnalyticsCharts(data) {
    // 1. Daily Usage Chart
    const dailyCanvas = document.getElementById("analyticsDailyChart");
    if (dailyCanvas) {
      destroyIfExists("daily");
      chartInstances.daily = new Chart(dailyCanvas, {
        type: "line",
        data: {
          labels: data.daily.labels,
          datasets: [
            {
              label: "Daily Usage (L)",
              data: data.daily.values,
              borderColor: "#0284C7",
              backgroundColor: "rgba(14, 165, 233, 0.14)",
              borderWidth: 3,
              tension: 0.35,
              fill: true,
              pointRadius: 4,
              pointBackgroundColor: "#0284C7",
            },
            {
              label: "Daily Goal (L)",
              data: data.daily.goalLine,
              borderColor: "#0B1F3A",
              borderDash: [6, 5],
              borderWidth: 2,
              pointRadius: 0,
              fill: false,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "top", align: "end" },
            tooltip: { callbacks: { label: formatLitresTooltip } },
          },
          scales: {
            y: { beginAtZero: true, grid: { color: "#EEF4FA" }, ticks: { callback: (v) => `${v} L` } },
            x: { grid: { display: false } },
          },
        },
      });
    }

    // 2. Weekly Usage Chart
    const weeklyCanvas = document.getElementById("analyticsWeeklyChart");
    if (weeklyCanvas) {
      destroyIfExists("weekly");
      chartInstances.weekly = new Chart(weeklyCanvas, {
        type: "bar",
        data: {
          labels: data.weekly.labels,
          datasets: [
            {
              label: "Weekly Total (L)",
              data: data.weekly.values,
              backgroundColor: "#0EA5E9",
              hoverBackgroundColor: "#0369A1",
              borderRadius: 8,
              barPercentage: 0.58,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: { callbacks: { label: formatLitresTooltip } },
          },
          scales: {
            y: { beginAtZero: true, grid: { color: "#EEF4FA" }, ticks: { callback: (v) => `${v} L` } },
            x: { grid: { display: false } },
          },
        },
      });
    }

    // 3. Monthly Usage Chart
    const monthlyCanvas = document.getElementById("analyticsMonthlyChart");
    if (monthlyCanvas) {
      destroyIfExists("monthly");
      chartInstances.monthly = new Chart(monthlyCanvas, {
        type: "bar",
        data: {
          labels: data.monthly.labels,
          datasets: [
            {
              label: "Monthly Consumption (L)",
              data: data.monthly.values,
              backgroundColor: [
                "#7DD3FC",
                "#38BDF8",
                "#0EA5E9",
                "#0284C7",
                "#0369A1",
                "#0B1F3A",
              ],
              borderRadius: 8,
              barPercentage: 0.55,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: { callbacks: { label: formatLitresTooltip } },
          },
          scales: {
            y: { beginAtZero: true, grid: { color: "#EEF4FA" }, ticks: { callback: (v) => `${v} L` } },
            x: { grid: { display: false } },
          },
        },
      });
    }

    // 4. Category-wise Chart
    const categoryCanvas = document.getElementById("analyticsCategoryChart");
    if (categoryCanvas) {
      destroyIfExists("category");
      chartInstances.category = new Chart(categoryCanvas, {
        type: "bar",
        data: {
          labels: data.categories.labels,
          datasets: [
            {
              label: "Total Litres",
              data: data.categories.values,
              backgroundColor: data.categories.colors,
              borderRadius: 8,
              barPercentage: 0.6,
            },
          ],
        },
        options: {
          indexAxis: "y",
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: (ctx) => ` ${Number(ctx.parsed.x).toLocaleString()} L`,
              },
            },
          },
          scales: {
            x: { beginAtZero: true, grid: { color: "#EEF4FA" }, ticks: { callback: (v) => `${v} L` } },
            y: { grid: { display: false } },
          },
        },
      });
    }

    // 5. Current Month vs Previous Month Comparison Chart
    const comparisonCanvas = document.getElementById("analyticsMonthCompareChart");
    if (comparisonCanvas) {
      destroyIfExists("compare");
      chartInstances.compare = new Chart(comparisonCanvas, {
        type: "line",
        data: {
          labels: data.month_comparison.days.map((d) => `Day ${d}`),
          datasets: [
            {
              label: data.month_comparison.current_month_label,
              data: data.month_comparison.current_daily,
              borderColor: "#0284C7",
              backgroundColor: "rgba(2, 132, 199, 0.12)",
              borderWidth: 3,
              tension: 0.3,
              fill: true,
              spanGaps: false,
            },
            {
              label: data.month_comparison.previous_month_label,
              data: data.month_comparison.previous_daily,
              borderColor: "#0B1F3A",
              borderDash: [5, 5],
              borderWidth: 2,
              tension: 0.3,
              fill: false,
              spanGaps: false,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "top", align: "end" },
            tooltip: { callbacks: { label: formatLitresTooltip } },
          },
          scales: {
            y: { beginAtZero: true, grid: { color: "#EEF4FA" }, ticks: { callback: (v) => `${v} L` } },
            x: { grid: { display: false }, ticks: { maxTicksLimit: 12 } },
          },
        },
      });
    }
  }
})();
