import * as echarts from "/vendor/echarts/echarts.esm.min.mjs";

const chart = echarts.init(document.getElementById("chart"));
chart.setOption({
  tooltip: {},
  xAxis: { type: "category", data: ["A", "B"] },
  yAxis: { type: "value" },
  series: [{ type: "bar", data: [1, 2] }],
});
