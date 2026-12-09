import {
  Chart as ChartJS, CategoryScale, LinearScale, PointElement,
  LineElement, BarElement, Tooltip, Legend, Filler,
} from "chart.js";
import { Line, Bar } from "react-chartjs-2";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, Tooltip, Legend, Filler);
ChartJS.defaults.font.family = "'IBM Plex Sans', sans-serif";
ChartJS.defaults.color = "#51605a";

const grid = { color: "#e3e8e4" };
const money = (v) => "R$ " + Number(v).toLocaleString("en", { maximumFractionDigits: 0 });

export function SalesLine({ history, forecast = [] }) {
  const labels = [...history.map((d) => d.date), ...forecast.map((d) => d.date)];
  const pad = (n) => Array(n).fill(null);
  const data = {
    labels,
    datasets: [
      { label: "Actual sales", data: [...history.map((d) => d.sales), ...pad(forecast.length)],
        borderColor: "#1f6f5c", backgroundColor: "rgba(31,111,92,.10)", fill: true, pointRadius: 0, borderWidth: 1.6, tension: 0.2 },
      ...(forecast.length ? [{ label: "Forecast", data: [...pad(history.length - 1), history.at(-1).sales, ...forecast.map((d) => d.sales)],
        borderColor: "#d9951c", borderDash: [6, 4], pointRadius: 2, borderWidth: 2, tension: 0.2 }] : []),
    ],
  };
  const options = {
    responsive: true, maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
    scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 8 } }, y: { grid, ticks: { callback: money } } },
    plugins: { tooltip: { callbacks: { label: (c) => `${c.dataset.label}: ${money(c.parsed.y)}` } } },
  };
  return <Line data={data} options={options} />;
}

export function RankBars({ items, color = "#1f6f5c", percent = false }) {
  const data = { labels: items.map((i) => i.name), datasets: [{ data: items.map((i) => i.sales), backgroundColor: color, borderRadius: 3 }] };
  const options = {
    indexAxis: "y", responsive: true, maintainAspectRatio: false,
    scales: { x: { grid, ticks: { callback: (v) => (percent ? v + "%" : money(v / 1000) + "k") } }, y: { grid: { display: false } } },
    plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => (percent ? c.parsed.x + "%" : money(c.parsed.x)) } } },
  };
  return <Bar data={data} options={options} />;
}
