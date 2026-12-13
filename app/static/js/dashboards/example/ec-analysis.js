import * as echarts from "/vendor/echarts/echarts.esm.min.mjs";
import "/js/lib/chart-theme.js";

const number = (value) => value.toLocaleString("ja-JP");
const percent = (ratio, digits = 1) => `${(ratio * 100).toFixed(digits)}`;
const signed = (value, text) => `${value >= 0 ? "+" : ""}${text}`;

const getJson = async (url) => {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
};

const setText = (id, text) => {
  document.getElementById(id).textContent = text;
};

// A KPI card: the markup is in the HTML; only the numbers and the direction are set here.
const setKpi = (name, value, changeText, direction) => {
  setText(`kpi-${name}`, value);
  setText(`kpi-${name}-change`, changeText);
  document.getElementById(`kpi-${name}-delta`).dataset.direction = direction;
};

const rateChange = ({ current, previous }) => current / previous - 1;

const fillRows = (tbodyId, rows) => {
  const tbody = document.getElementById(tbodyId);
  tbody.replaceChildren();
  for (const cells of rows) {
    const tr = document.createElement("tr");
    for (const cell of cells) {
      const td = document.createElement("td");
      if (cell instanceof Node) td.append(cell);
      else td.textContent = cell;
      tr.append(td);
    }
    tbody.append(tr);
  }
};

// The change from the previous period as a chip label. The text carries the direction too, so
// that the color is not the only cue.
const changeChip = (rate) => {
  const chip = document.createElement("span");
  chip.className = "dads-chip-label";
  chip.dataset.style = "outlined";
  chip.dataset.color = rate >= 0 ? "blue" : "red";
  chip.textContent = `${rate >= 0 ? "増加" : "減少"} ${signed(rate, percent(rate))}%`;
  return chip;
};

const daysSelect = document.getElementById("days");
const areaChart = echarts.init(document.getElementById("area-chart"), "digital-agency");
const donutChart = echarts.init(document.getElementById("donut-chart"), "digital-agency");
const weeklyChart = echarts.init(document.getElementById("weekly-chart"), "digital-agency");

const render = async (days) => {
  const query = `?days=${days}`;
  const [summary, daily, byCategory, weekly] = await Promise.all([
    getJson(`/api/example/ec-analysis/summary${query}`),
    getJson(`/api/example/ec-analysis/daily-by-category${query}`),
    getJson(`/api/example/ec-analysis/by-category${query}`),
    getJson(`/api/example/ec-analysis/weekly${query}`),
  ]);

  // Period and update date.
  const period = `${summary.start} 〜 ${summary.end}`;
  for (const element of document.querySelectorAll("[data-period]")) element.textContent = period;
  setText("updated", summary.end);

  // KPI cards, with the change from the previous period.
  const salesChange = rateChange(summary.sales);
  const ordersChange = rateChange(summary.orders);
  const cvrDiff = (summary.cvr.current - summary.cvr.previous) * 100;
  setKpi(
    "sales",
    number(summary.sales.current),
    signed(salesChange, `${percent(salesChange)}%`),
    salesChange >= 0 ? "up" : "down",
  );
  setKpi(
    "orders",
    number(summary.orders.current),
    signed(ordersChange, `${percent(ordersChange)}%`),
    ordersChange >= 0 ? "up" : "down",
  );
  setKpi(
    "cvr",
    percent(summary.cvr.current, 2),
    signed(cvrDiff, `${cvrDiff.toFixed(2)}pt`),
    cvrDiff >= 0 ? "up" : "down",
  );

  // Stacked area: daily sales per category. The boundary lines differ in line type, not only in color.
  const categories = Object.keys(daily[0].sales);
  const lineTypes = ["solid", "dashed", "dotted"];
  areaChart.setOption(
    {
      tooltip: { trigger: "axis", valueFormatter: number },
      legend: {},
      grid: { right: 32, bottom: 48 },
      xAxis: { type: "category", boundaryGap: false, data: daily.map((row) => row.date) },
      yAxis: { type: "value", min: 0, axisLabel: { formatter: number } },
      series: categories.map((category, index) => ({
        name: category,
        type: "line",
        stack: "sales",
        showSymbol: false,
        areaStyle: {},
        lineStyle: { type: lineTypes[index % lineTypes.length] },
        data: daily.map((row) => row.sales[category]),
      })),
    },
    true,
  );

  // Donut: share of each category; the total is in the center. The legend carries the share, so
  // that no label has to fit around the ring. The values are in the table below.
  const total = byCategory.reduce((sum, row) => sum + row.sales, 0);
  const shareText = Object.fromEntries(
    byCategory.map((row) => [row.category, `${((row.sales / total) * 100).toFixed(1)}%`]),
  );
  donutChart.setOption(
    {
      tooltip: { trigger: "item", valueFormatter: number },
      legend: { formatter: (name) => `${name} ${shareText[name]}` },
      title: {
        text: "売上合計（円）",
        subtext: number(total),
        left: "center",
        top: "36%",
        itemGap: 4,
        textStyle: { fontSize: 12, fontWeight: "normal" },
        subtextStyle: { fontSize: 16, fontWeight: "bold", color: "#000000" },
      },
      series: [
        {
          type: "pie",
          radius: ["55%", "80%"],
          center: ["50%", "45%"],
          label: { show: false },
          itemStyle: { borderColor: "#F8F8FB", borderWidth: 2 },
          data: byCategory.map((row) => ({ name: row.category, value: row.sales })),
        },
      ],
    },
    true,
  );

  // Two axes: sales (bars, left, from 0) and CVR (dashed line with square markers, right, from 0).
  // The axis titles carry the units and have the color of their series.
  const salesColor = "#0017C1";
  const cvrColor = "#A58000";
  weeklyChart.setOption(
    {
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
      legend: {},
      grid: { top: 48, bottom: 48 },
      xAxis: { type: "category", data: weekly.map((row) => `${row.week_start}〜`) },
      yAxis: [
        {
          type: "value",
          min: 0,
          name: "売上（円）",
          nameTextStyle: { color: salesColor, align: "left" },
          axisLabel: { formatter: number },
        },
        {
          type: "value",
          min: 0,
          name: "CVR（%）",
          nameTextStyle: { color: cvrColor, align: "right" },
          axisLabel: { formatter: (value) => value.toFixed(1) },
          splitLine: { show: false },
        },
      ],
      series: [
        {
          name: "売上（円）",
          type: "bar",
          yAxisIndex: 0,
          color: salesColor,
          tooltip: { valueFormatter: number },
          data: weekly.map((row) => row.sales),
        },
        {
          name: "CVR（%）",
          type: "line",
          yAxisIndex: 1,
          color: cvrColor,
          symbol: "rect",
          tooltip: { valueFormatter: (value) => `${value.toFixed(2)}%` },
          lineStyle: { type: "dashed", color: cvrColor },
          label: { show: true, position: "top", formatter: ({ value }) => `${value.toFixed(2)}%` },
          data: weekly.map((row) => Number(percent(row.cvr, 3))),
        },
      ],
    },
    true,
  );

  // Tables.
  fillRows(
    "category-rows",
    byCategory.map((row) => [
      row.category,
      number(row.sales),
      number(row.orders),
      changeChip(row.sales / row.previous_sales - 1),
    ]),
  );
  fillRows(
    "weekly-rows",
    weekly.map((row) => [
      row.week_start,
      number(row.sales),
      number(row.orders),
      number(row.sessions),
      percent(row.cvr, 2),
    ]),
  );
};

const show = async () => {
  try {
    await render(daysSelect.value);
    document.getElementById("error").hidden = true;
  } catch (error) {
    console.error(error);
    document.getElementById("error").hidden = false;
  }
};

daysSelect.addEventListener("change", show);
window.addEventListener("resize", () => {
  areaChart.resize();
  donutChart.resize();
  weeklyChart.resize();
});
await show();
