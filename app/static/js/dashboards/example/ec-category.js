import * as echarts from "/vendor/echarts/echarts.esm.min.mjs";
import "/js/lib/chart-theme.js";

const API = "/api/example/ec-analysis";
const DAYS = 56; // the longest period the API returns
const DEFAULT_DAYS = 28;
const DIM = 0.25;

const number = (value) => value.toLocaleString("ja-JP");
const signed = (value, text) => `${value >= 0 ? "+" : ""}${text}`;
const sum = (values) => values.reduce((total, value) => total + value, 0);

const getJson = async (url) => {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
};

const setText = (id, text) => {
  document.getElementById(id).textContent = text;
};
const setAll = (selector, text) => {
  for (const element of document.querySelectorAll(selector)) element.textContent = text;
};

const checked = (name) => document.querySelector(`input[name="${name}"]:checked`).value;
const setChecked = (name, value) => {
  document.querySelector(`input[name="${name}"][value="${value}"]`).checked = true;
};
const compareSwitch = document.getElementById("compare");
const startPicker = document.getElementById("start-date");
const endPicker = document.getElementById("end-date");

const weeklyChart = echarts.init(document.getElementById("weekly-chart"), "digital-agency");
const compareChart = echarts.init(document.getElementById("compare-chart"), "digital-agency");
const dailyChart = echarts.init(document.getElementById("daily-chart"), "digital-agency");

// daily: one row per day of the whole period. range: the selected days, as indexes into daily.
let daily = [];
let range = { start: 0, end: 0 };
// The selected category (selected in the chart); "" is all categories.
let category = "";

const dateOf = (index) => daily[index].date;
const sales = (row, category) => (category ? row.sales[category] : sum(Object.values(row.sales)));

// The days before the selected ones, as long as the selected ones. null if the data does not reach back that far.
const previousRange = () => {
  const length = range.end - range.start + 1;
  return range.start - length >= 0 ? { start: range.start - length, end: range.start - 1 } : null;
};

const sumCategory = (category, from, to) => sum(daily.slice(from, to + 1).map((row) => row.sales[category]));

// Date pickers: the values are in the three inputs of each picker.
const pickerInputs = (picker) => ({
  year: picker.querySelector("[data-js-year-input]"),
  month: picker.querySelector("[data-js-month-input]"),
  day: picker.querySelector("[data-js-day-input]"),
});

const writePicker = (picker, dateText) => {
  const [year, month, day] = dateText.split("-");
  const inputs = pickerInputs(picker);
  inputs.year.value = year;
  inputs.month.value = month;
  inputs.day.value = day;
};

const readPicker = (picker) => {
  const { year, month, day } = pickerInputs(picker);
  return `${year.value.padStart(4, "0")}-${month.value.padStart(2, "0")}-${day.value.padStart(2, "0")}`;
};

// Patterns on the second and the third series, so that the categories do not differ by color only.
const decals = [
  undefined,
  { symbol: "rect", dashArrayX: [1, 0], dashArrayY: [2, 3], rotation: Math.PI / 4, color: "#FFFFFF" },
  { symbol: "circle", symbolSize: 0.8, dashArrayX: [2, 3], dashArrayY: [2, 3], color: "#FFFFFF" },
];

// Weeks of the selected days, counted from the first selected day. The last one can be shorter.
const weekRanges = () => {
  const ranges = [];
  for (let start = range.start; start <= range.end; start += 7) {
    ranges.push({ start, end: Math.min(start + 6, range.end) });
  }
  return ranges;
};

const drawWeekly = (selected) => {
  const categories = Object.keys(daily[0].sales);
  const weeks = weekRanges();
  const starts = weeks.map((week) => `${dateOf(week.start)}〜`);
  const amounts = Object.fromEntries(
    categories.map((category) => [category, weeks.map((week) => sumCategory(category, week.start, week.end))]),
  );
  const totals = weeks.map((_, index) => sum(categories.map((c) => amounts[c][index])));
  const share = checked("unit") === "share";
  setText("weekly-unit", share ? "%" : "円");

  // A category that is not selected is dimmed.
  weeklyChart.setOption(
    {
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        valueFormatter: share ? (value) => `${value.toFixed(1)}%` : number,
      },
      legend: {},
      grid: { bottom: 48 },
      xAxis: { type: "category", data: starts },
      yAxis: share
        ? { type: "value", min: 0, max: 100, axisLabel: { formatter: (value) => `${value}%` } }
        : { type: "value", min: 0, axisLabel: { formatter: number } },
      series: categories.map((category, index) => ({
        name: category,
        type: "bar",
        stack: "sales",
        itemStyle: {
          borderColor: "#F8F8FB",
          borderWidth: 1,
          opacity: !selected || selected === category ? 1 : DIM,
          decal: decals[index % decals.length],
        },
        data: weeks.map((_, week) =>
          share ? (amounts[category][week] / totals[week]) * 100 : amounts[category][week],
        ),
      })),
    },
    true,
  );
};

const drawCompare = (selected) => {
  const categories = Object.keys(daily[0].sales);
  const rows = categories
    .map((category) => ({
      category,
      current: sumCategory(category, range.start, range.end),
      previous: previousRange() && sumCategory(category, previousRange().start, previousRange().end),
    }))
    .sort((a, b) => b.current - a.current);
  const item = (row, value) => ({
    value,
    itemStyle: { opacity: !selected || selected === row.category ? 1 : DIM },
  });
  const label = { show: true, position: "right", formatter: ({ value }) => number(value) };
  const series = [{ name: "今期", type: "bar", label, data: rows.map((row) => item(row, row.current)) }];
  if (compareSwitch.getAttribute("aria-checked") === "true" && previousRange()) {
    series.push({
      name: "前期",
      type: "bar",
      itemStyle: { decal: decals[1] },
      label,
      data: rows.map((row) => item(row, row.previous)),
    });
  }
  compareChart.setOption(
    {
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, valueFormatter: number },
      legend: {},
      grid: { right: 88, bottom: 48 },
      xAxis: { type: "value", min: 0, show: false },
      yAxis: { type: "category", inverse: true, data: rows.map((row) => row.category) },
      series,
    },
    true,
  );
};

// The selected days as a line. With the switch on, the days before are a dashed line with square
// markers, drawn on the same days. Dragging over the chart narrows the days (see the brushEnd handler).
const drawDaily = (selected) => {
  const days = daily.slice(range.start, range.end + 1);
  const previous = previousRange();
  const series = [
    { name: selected || "すべてのカテゴリ", type: "line", data: days.map((row) => sales(row, selected)) },
  ];
  if (compareSwitch.getAttribute("aria-checked") === "true" && previous) {
    series.push({
      name: "前期",
      type: "line",
      symbol: "rect",
      lineStyle: { type: "dashed" },
      data: daily.slice(previous.start, previous.end + 1).map((row) => sales(row, selected)),
    });
  }
  dailyChart.setOption(
    {
      tooltip: { trigger: "axis", valueFormatter: number },
      legend: {},
      grid: { right: 32, bottom: 48 },
      toolbox: { show: false },
      brush: { toolbox: [], xAxisIndex: 0, brushType: "lineX", brushMode: "single", removeOnClick: false },
      xAxis: { type: "category", data: days.map((row) => row.date) },
      yAxis: { type: "value", min: 0, axisLabel: { formatter: number } },
      series,
    },
    true,
  );
  // Turn the drag selection on, so that no toolbar button is needed.
  dailyChart.dispatchAction({
    type: "takeGlobalCursor",
    key: "brush",
    brushOption: { brushType: "lineX", brushMode: "single" },
  });
};

const drawSummary = (selected) => {
  const rows = daily.slice(range.start, range.end + 1);
  const values = rows.map((row) => sales(row, selected));
  const total = sum(values);
  setAll("[data-scope]", selected || "すべてのカテゴリ");
  setAll("[data-period]", `${dateOf(range.start)} 〜 ${dateOf(range.end)}`);
  setText("kpi-sales", number(total));
  setText("kpi-avg", number(Math.round(total / values.length)));
  setText("kpi-max", number(Math.max(...values)));
  const all = sum(rows.map((row) => sales(row, "")));
  setText("kpi-share", (all ? (total / all) * 100 : 0).toFixed(1));

  const previous = previousRange();
  const changeBox = document.getElementById("kpi-sales-changebox");
  changeBox.hidden = !previous;
  if (previous) {
    const before = sum(daily.slice(previous.start, previous.end + 1).map((row) => sales(row, selected)));
    const change = total / before - 1;
    setText("kpi-sales-change", signed(change, `${(change * 100).toFixed(1)}%`));
    document.getElementById("kpi-sales-delta").dataset.direction = change >= 0 ? "up" : "down";
  }
};

const draw = () => {
  const selected = category;
  writePicker(startPicker, dateOf(range.start));
  writePicker(endPicker, dateOf(range.end));
  drawSummary(selected);
  drawWeekly(selected);
  drawCompare(selected);
  drawDaily(selected);
};

const setRange = (start, end) => {
  range = { start, end };
  draw();
};
const defaultRange = () => setRange(daily.length - DEFAULT_DAYS, daily.length - 1);

// The pickers: a date that is not in the data, or a start after the end, is put back.
const onPickerChange = (event) => {
  const text = event.detail?.date ? event.detail.date.toLocaleDateString("sv-SE") : readPicker(event.currentTarget);
  const index = daily.findIndex((row) => row.date === text);
  const isStart = event.currentTarget === startPicker;
  if (daily.length && index >= 0) {
    const next = isStart ? { start: index, end: range.end } : { start: range.start, end: index };
    if (next.start <= next.end) range = next;
  }
  if (daily.length) draw();
};
for (const picker of [startPicker, endPicker]) {
  picker.addEventListener("change", onPickerChange);
  picker.addEventListener("date-selected", onPickerChange);
}

for (const name of ["unit"]) {
  for (const input of document.querySelectorAll(`input[name="${name}"]`)) {
    input.addEventListener("change", () => daily.length && draw());
  }
}
compareSwitch.addEventListener("change", () => daily.length && draw());

// Selecting a bar selects the category; selecting it again clears it.
compareChart.on("click", ({ name }) => {
  category = category === name ? "" : name;
  draw();
});

// Selecting a week narrows the days to the week.
weeklyChart.on("click", ({ dataIndex }) => {
  const week = weekRanges()[dataIndex];
  setRange(week.start, week.end);
});

// Dragging over the daily chart narrows the days to the ones under the drag.
dailyChart.on("brushEnd", ({ areas }) => {
  if (!areas.length) return;
  const [from, to] = areas[0].coordRange;
  const last = range.end - range.start;
  const start = Math.max(0, Math.min(last, Math.round(from)));
  const end = Math.max(0, Math.min(last, Math.round(to)));
  dailyChart.dispatchAction({ type: "brush", areas: [] });
  setRange(range.start + Math.min(start, end), range.start + Math.max(start, end));
});

document.getElementById("reset").addEventListener("click", () => {
  setChecked("unit", "amount");
  category = "";
  compareSwitch.setAttribute("aria-checked", "true");
  defaultRange();
});

window.addEventListener("resize", () => {
  weeklyChart.resize();
  compareChart.resize();
  dailyChart.resize();
});

try {
  daily = await getJson(`${API}/daily-by-category?days=${DAYS}`);
  // The calendars of the pickers only offer the days that have data.
  for (const calendar of document.querySelectorAll("dads-calendar")) {
    calendar.setAttribute("min-date", dateOf(0));
    calendar.setAttribute("max-date", dateOf(daily.length - 1));
  }
  setText("updated", dateOf(daily.length - 1));
  defaultRange();
} catch (error) {
  console.error(error);
  document.getElementById("error").hidden = false;
}
