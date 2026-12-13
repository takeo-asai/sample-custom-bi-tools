import * as echarts from "/vendor/echarts/echarts.esm.min.mjs";

const yen = (value) => (value == null ? "" : value.toLocaleString("ja-JP"));

try {
  const response = await fetch("/api/example/ec/daily");
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const rows = await response.json();

  const chart = echarts.init(document.getElementById("chart"));
  chart.setOption({
    // The Japanese aria-label in the HTML stays; the table below carries the values.
    aria: { enabled: true, label: { enabled: false } },
    tooltip: { trigger: "axis", valueFormatter: yen },
    legend: { top: 0 },
    grid: { top: 40, left: 80, right: 16 },
    xAxis: { type: "category", data: rows.map((row) => row.date) },
    yAxis: { type: "value", axisLabel: { formatter: yen } },
    series: [
      {
        name: "売上",
        type: "line",
        data: rows.map((row) => row.sales),
        color: "#3460fb",
      },
      {
        name: "7日移動平均",
        type: "line",
        data: rows.map((row) => row.sales_ma7),
        color: "#767676",
        lineStyle: { type: "dashed" },
      },
    ],
  });
  window.addEventListener("resize", () => chart.resize());

  const tbody = document.getElementById("rows");
  for (const row of rows) {
    const tr = document.createElement("tr");
    for (const text of [row.date, yen(row.sales), yen(row.sales_ma7)]) {
      const td = document.createElement("td");
      td.textContent = text;
      tr.append(td);
    }
    tbody.append(tr);
  }
} catch (error) {
  console.error(error);
  document.getElementById("error").hidden = false;
}
