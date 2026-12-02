/* =========================================================================
   DIORITE GLOBAL JS — Toast Notifications & Landing Page Chart.js Visualizations
   ========================================================================= */

window.showToast = function (message, type = "success") {
    const container = document.getElementById("toastContainer");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transform = "translateX(20px)";
        toast.style.transition = "all 0.2s ease";
        setTimeout(() => toast.remove(), 220);
    }, 3600);
};

window.formatUSD = function (value) {
    const num = Number(value || 0);
    return new Intl.NumberFormat("en-US", {
        style: "currency",
        currency: "USD",
        maximumFractionDigits: 2,
    }).format(num);
};

document.addEventListener("DOMContentLoaded", () => {
    // Show toast if redirected after logout
    const params = new URLSearchParams(window.location.search);
    if (params.get("logged_out") === "1") {
        window.showToast("You have been signed out of Diorite.", "success");
        window.history.replaceState({}, document.title, window.location.pathname);
    }

    // Render Landing Page AI Model Chart (Actual vs Predicted)
    const landingChartEl = document.getElementById("landingModelChart");
    if (landingChartEl && window.DIORITE_MODEL_META && typeof Chart !== "undefined") {
        const comp = window.DIORITE_MODEL_META.test_comparison || [];
        new Chart(landingChartEl, {
            type: "bar",
            data: {
                labels: comp.map((c) => c.sample),
                datasets: [
                    {
                        label: "Actual Profit ($)",
                        data: comp.map((c) => c.actual),
                        backgroundColor: "#111111",
                        borderColor: "#111111",
                        borderWidth: 2,
                    },
                    {
                        label: "Predicted Profit ($)",
                        data: comp.map((c) => c.predicted),
                        backgroundColor: "#B60000",
                        borderColor: "#111111",
                        borderWidth: 2,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            font: { family: "'Space Grotesk', sans-serif", weight: "bold" },
                            color: "#111111",
                        },
                    },
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: (val) => "$" + Number(val).toLocaleString(),
                            color: "#111111",
                        },
                        grid: { color: "rgba(17,17,17,0.08)" },
                    },
                    x: {
                        ticks: { color: "#111111" },
                        grid: { display: false },
                    },
                },
            },
        });
    }

    // Render Landing Page State Average Profit Chart
    const stateChartEl = document.getElementById("landingStateChart");
    if (stateChartEl && window.DIORITE_MODEL_META && typeof Chart !== "undefined") {
        const stateAvg = window.DIORITE_MODEL_META.state_avg_profit || {};
        const labels = Object.keys(stateAvg);
        const values = Object.values(stateAvg);
        new Chart(stateChartEl, {
            type: "bar",
            data: {
                labels,
                datasets: [
                    {
                        label: "Average Startup Profit ($)",
                        data: values,
                        backgroundColor: ["#B60000", "#27272E", "#71717A"],
                        borderColor: "#111111",
                        borderWidth: 2.5,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: (val) => "$" + Number(val).toLocaleString(),
                            color: "#111111",
                        },
                    },
                },
            },
        });
    }
});
