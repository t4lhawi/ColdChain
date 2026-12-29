# Editing the dashboard

Start the backend with `docker compose up -d` from the project root. In a second terminal, use Node 22.12+ and run the following from the project root.

```sh
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173 and save an edit to see the page reload. Run `npm ci` only on first setup or after the lockfile changes. Vite reads live measurements through the local Django API on port 8000. Stop the preview with Ctrl+C.

## Where to edit

All paths below start in `frontend/src/`.

| Change | File |
| --- | --- |
| Section order, cards and alert banners | `Dashboard.jsx` |
| Brand, connection badge and theme button | `components/Header.jsx` |
| Page title, latest timestamp and CSV download | `components/DashboardIntro.jsx` |
| Temperature and humidity values | `components/Metric.jsx` |
| Alpine illustration | `components/Alpine.jsx` |
| Thermal status card and labels | `components/ThermalStatus.jsx`, `utils/temperature.js` |
| Chart controls and summary statistics | `components/ReadingHistory.jsx` |
| Chart.js rendering | `components/Trend.jsx` |
| Recent readings table | `components/RecentReadings.jsx` |
| Refresh interval, stale timeout and row counts | `config.js` |
| API request and polling | `api/readings.js`, `hooks/useReadings.js` |
| Dates and number formatting | `utils/format.js` |
| Colors and fonts | `styles/theme.css` |
| Layout, cards, chart and table | `styles/layout.css`, `styles/metrics.css`, `styles/history.css`, `styles/table.css` |
| Mobile and tablet breakpoints | `styles/responsive.css` |

For example, change `DEFAULT_LIMIT` to `100` to start the chart with the latest 100 samples. Keep it in `HISTORY_LIMITS`. The API returns up to 500 readings, newest first. The chart and CSV use the selected range in chronological order.

Temperature limits come from Django. Keep sensor and notification credentials in the project root `.env` and out of frontend code.

## Update the Docker dashboard

Run these commands from the project root when you want the preview changes on port 8000. The build generates `backend/static/app.js` and `app.css`. Edit the sources above instead of editing those outputs.

```sh
npm --prefix frontend run build
docker compose build migrate
docker compose up -d
```
