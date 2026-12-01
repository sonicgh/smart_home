document.querySelectorAll("canvas.history-chart").forEach(async (canvas) => {
  const nodeId = canvas.dataset.node;
  const deviceId = canvas.dataset.device;
  if (!nodeId || !deviceId) {
    return;
  }

  try {
    const response = await fetch(
      `/api/history/${encodeURIComponent(nodeId)}/${encodeURIComponent(deviceId)}?hours=24`,
    );
    if (!response.ok) {
      throw new Error(`History request failed: ${response.status}`);
    }
    const rows = await response.json();
    const points = rows
      .filter((row) => typeof row.value === "number")
      .map((row) => ({ x: row.ts * 1000, y: row.value }));

    if (points.length === 0) {
      canvas.insertAdjacentHTML(
        "afterend",
        '<p class="muted small">No numeric history recorded yet.</p>',
      );
      return;
    }

    new Chart(canvas, {
      type: "line",
      data: {
        labels: points.map((point) =>
          new Date(point.x).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
          }),
        ),
        datasets: [
          {
            label: `${nodeId}/${deviceId}`,
            data: points.map((point) => point.y),
            borderColor: "#38bdf8",
            backgroundColor: "rgba(56, 189, 248, 0.16)",
            borderWidth: 2,
            fill: true,
            pointRadius: 0,
            tension: 0.3,
          },
        ],
      },
      options: {
        animation: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          x: {
            grid: { color: "rgba(148, 163, 184, 0.12)" },
            ticks: { color: "#8ea0bf", maxTicksLimit: 6 },
          },
          y: {
            grid: { color: "rgba(148, 163, 184, 0.12)" },
            ticks: { color: "#8ea0bf" },
          },
        },
      },
    });
  } catch (error) {
    console.warn("Unable to render history chart", error);
  }
});
