import * as echarts from "/vendor/echarts/echarts.esm.min.mjs";
import "/js/lib/chart-theme.js";

const API = "/api/example/ec-analysis";
const WEEKDAYS = ["月", "火", "水", "木", "金", "土", "日"];
const number = (value) => value.toLocaleString("ja-JP");
const sum = (values) => values.reduce((total, value) => total + value, 0);

const getJson = async (url) => {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
};

const setText = (id, text) => {
  document.getElementById(id).textContent = text;
};

const heatmapChart = echarts.init(document.getElementById("heatmap-chart"), "digital-agency");
const scatterChart = echarts.init(document.getElementById("scatter-chart"), "digital-agency");
const dialog = document.getElementById("detail");
const checkboxes = [...document.querySelectorAll('input[name="category"]')];

let daily = [];

// Monday is 0. The dates are written as YYYY-MM-DD, which Date reads as UTC.
const weekdayOf = (date) => (new Date(date).getUTCDay() + 6) % 7;
const selectedCategories = () => checkboxes.filter((box) => box.checked).map((box) => box.value);
const totalOf = (row, categories = Object.keys(row.sales)) => sum(categories.map((name) => row.sales[name]));

// A day of the data as a row of the dialog's description list.
const addItem = (term, text) => {
  const item = document.createElement("div");
  item.className = "dads-description-list__item";
  const dt = document.createElement("dt");
  dt.textContent = term;
  const dd = document.createElement("dd");
  dd.textContent = text;
  item.append(dt, dd);
  document.getElementById("detail-list").append(item);
};

const openDetail = (date) => {
  const row = daily.find((candidate) => candidate.date === date);
  const rank = [...daily].sort((a, b) => totalOf(b) - totalOf(a)).findIndex((candidate) => candidate.date === date) + 1;
  setText("detail-title", `${date}（${WEEKDAYS[weekdayOf(date)]}曜日）の売上`);
  document.getElementById("detail-list").replaceChildren();
  for (const [name, value] of Object.entries(row.sales)) addItem(`${name}（円）`, number(value));
  addItem("合計（円）", number(totalOf(row)));
  addItem("順位", `${daily.length} 日中 ${rank} 位`);
  dialog.showModal();
};

const drawHeatmap = (categories) => {
  // Columns are weeks that start on Monday; the first and the last week can have fewer days.
  const offset = weekdayOf(daily[0].date);
  const cells = daily.map((row, index) => ({
    week: Math.floor((index + offset) / 7),
    weekday: weekdayOf(row.date),
    date: row.date,
    value: totalOf(row, categories),
  }));
  const weeks = cells.at(-1).week + 1;
  const weekLabels = Array.from({ length: weeks }, (_, week) => `${cells.find((cell) => cell.week === week).date}〜`);
  const values = cells.map((cell) => cell.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  heatmapChart.setOption(
    {
      tooltip: {
        formatter: ({ data }) => `${data.date}（${WEEKDAYS[data.value[1]]}）<br>${number(data.value[2])} 円`,
      },
      grid: { top: 16, right: 16, bottom: 72 },
      xAxis: { type: "category", data: weekLabels, splitArea: { show: true } },
      yAxis: { type: "category", inverse: true, data: WEEKDAYS, splitArea: { show: true } },
      // Blue 200 to Blue 900. The number in each cell is dark on light cells and white on dark ones.
      visualMap: {
        min,
        max,
        orient: "horizontal",
        left: "center",
        bottom: 8,
        text: ["多い", "少ない"],
        formatter: (value) => number(Math.round(value / 10000)),
        inRange: { color: ["#C5D7FB", "#0017C1"] },
      },
      series: [
        {
          type: "heatmap",
          itemStyle: { borderColor: "#F8F8FB", borderWidth: 2 },
          label: { show: true, formatter: ({ data }) => number(Math.round(data.value[2] / 10000)) },
          emphasis: { itemStyle: { borderColor: "#000000" } },
          data: cells.map((cell) => ({
            date: cell.date,
            value: [cell.week, cell.weekday, cell.value],
            label: { color: (cell.value - min) / (max - min) > 0.5 ? "#FFFFFF" : "#000000" },
          })),
        },
      ],
    },
    true,
  );
};

// Two categories on the two axes; weekdays and weekends differ in the shape of the point.
const drawScatter = () => {
  const point = (row) => ({ date: row.date, value: [row.sales.衣料品, row.sales.家電] });
  const weekend = (row) => weekdayOf(row.date) >= 5;
  const axis = { type: "value", scale: true, axisLabel: { formatter: number } };
  scatterChart.setOption(
    {
      tooltip: {
        formatter: ({ data }) =>
          `${data.date}<br>衣料品 ${number(data.value[0])} 円<br>家電 ${number(data.value[1])} 円`,
      },
      legend: {},
      grid: { right: 32, bottom: 48 },
      xAxis: axis,
      yAxis: axis,
      series: [
        {
          name: "平日",
          type: "scatter",
          symbol: "circle",
          symbolSize: 10,
          data: daily.filter((r) => !weekend(r)).map(point),
        },
        { name: "土日", type: "scatter", symbol: "diamond", symbolSize: 12, data: daily.filter(weekend).map(point) },
      ],
    },
    true,
  );
};

const drawSummary = (categories) => {
  const totals = daily.map((row) => totalOf(row, categories));
  const total = sum(totals);
  setText("kpi-total", number(total));
  setText("kpi-average", number(Math.round(total / daily.length)));
  const averages = WEEKDAYS.map((_, weekday) => {
    const days = totals.filter((_, index) => weekdayOf(daily[index].date) === weekday);
    return sum(days) / days.length;
  });
  setText("kpi-weekday", `${WEEKDAYS[averages.indexOf(Math.max(...averages))]}曜日`);
};

const draw = () => {
  const categories = selectedCategories();
  drawSummary(categories);
  drawHeatmap(categories);
};

// At least one category stays selected.
for (const box of checkboxes) {
  box.addEventListener("change", () => {
    if (!selectedCategories().length) box.checked = true;
    draw();
  });
}

heatmapChart.on("click", ({ data }) => openDetail(data.date));
scatterChart.on("click", ({ data }) => openDetail(data.date));

// The keyboard path to the dialog: the day with the largest sales.
document.getElementById("open-top").addEventListener("click", () => {
  const top = daily.reduce((best, row) => (totalOf(row) > totalOf(best) ? row : best));
  openDetail(top.date);
});

// The buttons of the dialog close it with the command attribute; this is for browsers without it.
for (const button of dialog.querySelectorAll('[command="close"]')) {
  button.addEventListener("click", () => dialog.close());
}

window.addEventListener("resize", () => {
  heatmapChart.resize();
  scatterChart.resize();
});

const loading = document.getElementById("loading");
try {
  daily = await getJson(`${API}/daily-by-category?days=56`);
  for (const element of document.querySelectorAll("[data-period]")) {
    element.textContent = `${daily[0].date} 〜 ${daily.at(-1).date}`;
  }
  setText("updated", daily.at(-1).date);
  draw();
  drawScatter();
} catch (error) {
  console.error(error);
  document.getElementById("error").hidden = false;
} finally {
  loading.stop();
  loading.hidden = true;
}
