import * as echarts from "/vendor/echarts/echarts.esm.min.mjs";
import "/js/lib/chart-theme.js";

const API = "/api/example/ec-analysis";
const number = (value) => value.toLocaleString("ja-JP");
const percent = (ratio, digits = 1) => `${(ratio * 100).toFixed(digits)}`;
const signed = (value, text) => `${value >= 0 ? "+" : ""}${text}`;
const sum = (values) => values.reduce((total, value) => total + value, 0);

// Colors from the guidebook palette: increase Blue 900, decrease Yellow 800 (with a pattern), total Gray 600.
const UP = "#0017C1";
const DOWN = "#A58000";
const TOTAL = "#666666";
const DECAL = { symbol: "rect", dashArrayX: [1, 0], dashArrayY: [2, 3], rotation: Math.PI / 4, color: "#FFFFFF" };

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

const daysSelect = document.getElementById("days");
const waterfallChart = echarts.init(document.getElementById("waterfall-chart"), "digital-agency");
const funnelChart = echarts.init(document.getElementById("funnel-chart"), "digital-agency");

// Waterfall of the change from the previous period, starting at 0: one step per category and
// a last bar for the total. A step is a range [from, to]; the part above 0 and the part below 0
// are stacked separately, so that a step that crosses 0 is drawn whole.
const drawWaterfall = (byCategory) => {
  const steps = byCategory
    .map((row) => ({ name: row.category, change: row.sales - row.previous_sales }))
    .sort((a, b) => b.change - a.change);
  let running = 0;
  const bars = steps.map((step) => {
    const from = running;
    running += step.change;
    return { name: step.name, from, to: running, change: step.change, kind: step.change >= 0 ? "up" : "down" };
  });
  bars.push({ name: "合計", from: 0, to: running, change: running, kind: "total" });

  const color = { up: UP, down: DOWN, total: TOTAL };
  const part = (pick, colored) =>
    bars.map((bar) => ({
      value: pick(Math.min(bar.from, bar.to), Math.max(bar.from, bar.to)),
      itemStyle: colored
        ? { color: color[bar.kind], decal: bar.kind === "down" ? DECAL : undefined }
        : { color: "transparent" },
    }));
  waterfallChart.setOption(
    {
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        formatter: ([{ dataIndex }]) =>
          `${bars[dataIndex].name}<br>${signed(bars[dataIndex].change, number(bars[dataIndex].change))} 円`,
      },
      grid: { top: 40 },
      xAxis: { type: "category", data: bars.map((bar) => bar.name) },
      yAxis: { type: "value", axisLabel: { formatter: number } },
      series: [
        { type: "bar", stack: "w", silent: true, data: part((low) => Math.max(low, 0), false) },
        { type: "bar", stack: "w", data: part((low, high) => Math.max(high, 0) - Math.max(low, 0), true) },
        { type: "bar", stack: "w", silent: true, data: part((_, high) => Math.min(high, 0), false) },
        { type: "bar", stack: "w", data: part((low, high) => Math.min(low, 0) - Math.min(high, 0), true) },
        // No visible line or marker: only the signed change above each bar.
        {
          type: "line",
          silent: true,
          symbol: "circle",
          symbolSize: 1,
          itemStyle: { color: "transparent" },
          lineStyle: { width: 0 },
          tooltip: { show: false },
          label: {
            show: true,
            position: "top",
            formatter: ({ dataIndex }) => signed(bars[dataIndex].change, number(bars[dataIndex].change)),
          },
          data: bars.map((bar) => Math.max(bar.from, bar.to)),
        },
      ],
    },
    true,
  );
};

// Funnel: the visits (sessions) and the orders they led to. The conversion rate is in the label.
const drawFunnel = (sessions, orders) => {
  funnelChart.setOption(
    {
      tooltip: { trigger: "item", valueFormatter: number },
      series: [
        {
          type: "funnel",
          left: "10%",
          width: "80%",
          top: 24,
          bottom: 24,
          sort: "none",
          min: 0,
          max: sessions,
          minSize: "4%",
          gap: 4,
          itemStyle: { borderColor: "#F8F8FB", borderWidth: 2 },
          label: {
            show: true,
            position: "inside",
            formatter: ({ name, value }) => `${name}\n${number(value)}`,
          },
          data: [
            { name: "セッション", value: sessions, label: { color: "#FFFFFF" } },
            {
              name: "注文",
              value: orders,
              // The orders are a small part of the visits: the label sits beside the bar.
              label: {
                position: "right",
                color: "#000000",
                formatter: () => `注文\n${number(orders)}\n（CVR ${percent(orders / sessions, 2)}%）`,
              },
            },
          ],
        },
      ],
    },
    true,
  );
};

const render = async (days) => {
  const query = `?days=${days}`;
  const [summary, byCategory, weekly] = await Promise.all([
    getJson(`${API}/summary${query}`),
    getJson(`${API}/by-category${query}`),
    getJson(`${API}/weekly${query}`),
  ]);

  for (const element of document.querySelectorAll("[data-period]")) {
    element.textContent = `${summary.start} 〜 ${summary.end}`;
  }
  setText("updated", summary.end);

  const salesChange = summary.sales.current / summary.sales.previous - 1;
  const ordersChange = summary.orders.current / summary.orders.previous - 1;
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

  drawWaterfall(byCategory);
  drawFunnel(sum(weekly.map((row) => row.sessions)), summary.orders.current);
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
  waterfallChart.resize();
  funnelChart.resize();
});
await show();
