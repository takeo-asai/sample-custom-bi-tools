// ECharts theme "digital-agency", based on the Digital Agency Power BI theme (Blue):
// https://github.com/digital-go-jp/policy-dashboard-assets
// Colors follow the guidebook palette. Font sizes are 12px, larger than the 8pt axis
// labels of the Power BI theme, to stay readable.
//
// Import this module for its side effect, then use the theme by name:
//   import * as echarts from "/vendor/echarts/echarts.esm.min.mjs";
//   import "/js/lib/chart-theme.js";
//   const chart = echarts.init(element, "digital-agency");
import * as echarts from "/vendor/echarts/echarts.esm.min.mjs";

// Charts measure their text once and remember it. Wait for the font first, or a chart drawn
// before the font arrives is laid out with the width of another font.
await Promise.all([
  document.fonts.load("400 12px 'Noto Sans JP'", "0123456789,.%円月火水木金土日"),
  document.fonts.load("700 12px 'Noto Sans JP'", "0123456789,.%円月火水木金土日"),
]);

const TEXT = "#000000";
const GRID_LINE = "#E6E6E6";
const AXIS_LINE = "#949494";
const BACKGROUND = "#F8F8FB";
const FONT = { fontFamily: "'Noto Sans JP', sans-serif", fontSize: 12, color: TEXT };

echarts.registerTheme("digital-agency", {
  // Blue 900, Blue 600, Blue 400, Blue 200. Blue 400 and lighter are below 3:1 against the
  // background: use them only with labels, and prefer the first two for lines and bars.
  color: ["#0017C1", "#3460FB", "#7096F8", "#C5D7FB"],
  backgroundColor: BACKGROUND,
  textStyle: FONT,
  // The Japanese aria-label in the HTML stays: the generated English one is turned off.
  aria: { enabled: true, label: { enabled: false } },
  grid: { top: 24, left: 16, right: 16, bottom: 16, containLabel: true },
  categoryAxis: {
    axisLine: { show: true, lineStyle: { color: AXIS_LINE } },
    axisTick: { show: false },
    axisLabel: FONT,
    splitLine: { show: false },
  },
  valueAxis: {
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: FONT,
    splitLine: { show: true, lineStyle: { type: "solid", color: GRID_LINE } },
  },
  line: { lineStyle: { width: 2 }, symbol: "circle", symbolSize: 4 },
  bar: { barMaxWidth: 32 },
  legend: { bottom: 8, textStyle: FONT },
  tooltip: {
    backgroundColor: "#FFFFFF",
    borderColor: GRID_LINE,
    textStyle: FONT,
  },
});
