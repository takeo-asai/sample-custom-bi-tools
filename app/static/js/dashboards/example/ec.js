import * as echarts from "/vendor/echarts/echarts.esm.min.mjs";
import "/js/lib/chart-theme.js";

const yen = (value) => (value == null ? "" : value.toLocaleString("ja-JP"));
const percent = (value) => `${value >= 0 ? "+" : ""}${(value * 100).toFixed(1)}%`;

const getJson = async (url) => {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
};

const setText = (id, text) => {
  document.getElementById(id).textContent = text;
};

const fillRows = (tbodyId, rows) => {
  const tbody = document.getElementById(tbodyId);
  for (const cells of rows) {
    const tr = document.createElement("tr");
    for (const text of cells) {
      const td = document.createElement("td");
      td.textContent = text;
      tr.append(td);
    }
    tbody.append(tr);
  }
};

try {
  const [daily, summary, byCategory] = await Promise.all([
    getJson("/api/example/ec/daily"),
    getJson("/api/example/ec/summary"),
    getJson("/api/example/ec/by-category"),
  ]);

  // KPI cards: the markup is in the HTML; only the numbers are set here.
  const { period, all, change_rate: changeRate } = summary;
  setText("kpi-total", yen(period.total));
  setText("kpi-average", yen(period.daily_average));
  setText("kpi-change", percent(changeRate));
  setText("kpi-all-average", yen(all.daily_average));

  // Daily sales and the 7-day moving average. The two series differ by line type and marker
  // shape as well as by color.
  const dailyChart = echarts.init(document.getElementById("chart"), "digital-agency");
  dailyChart.setOption({
    tooltip: { trigger: "axis", valueFormatter: yen },
    legend: {},
    grid: { bottom: 48 },
    xAxis: { type: "category", data: daily.map((row) => row.date) },
    yAxis: { type: "value", axisLabel: { formatter: yen } },
    series: [
      {
        name: "売上",
        type: "line",
        data: daily.map((row) => row.sales),
      },
      {
        name: "7日移動平均",
        type: "line",
        data: daily.map((row) => row.sales_ma7),
        symbol: "rect",
        lineStyle: { type: "dashed" },
      },
    ],
  });
  fillRows(
    "rows",
    daily.map((row) => [row.date, yen(row.sales), yen(row.sales_ma7)]),
  );

  // Sales per category, largest first (the API returns them in that order).
  const categoryTotal = byCategory.reduce((sum, row) => sum + row.sales, 0);
  const categoryChart = echarts.init(document.getElementById("category-chart"), "digital-agency");
  categoryChart.setOption({
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, valueFormatter: yen },
    grid: { right: 88 },
    // The value axis starts at 0 and is hidden; each bar carries its value as a label.
    xAxis: { type: "value", min: 0, show: false },
    yAxis: { type: "category", inverse: true, data: byCategory.map((row) => row.category) },
    series: [
      {
        type: "bar",
        data: byCategory.map((row) => row.sales),
        label: { show: true, position: "right", formatter: ({ value }) => yen(value) },
      },
    ],
  });
  fillRows(
    "category-rows",
    byCategory.map((row) => [
      row.category,
      yen(row.sales),
      `${((row.sales / categoryTotal) * 100).toFixed(1)}%`,
    ]),
  );

  window.addEventListener("resize", () => {
    dailyChart.resize();
    categoryChart.resize();
  });
} catch (error) {
  console.error(error);
  document.getElementById("error").hidden = false;
}
