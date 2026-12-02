/* =========================================================================
   DIORITE DASHBOARD JS
   Features: 550ms Skeleton Loader, Real-time ML Prediction Create/Edit/Delete,
             KPI Cards, Chart.js History Visualization, Search & State Filter
   ========================================================================= */

document.addEventListener("DOMContentLoaded", () => {
    const createForm = document.getElementById("predictionForm");
    const editForm = document.getElementById("editPredictionForm");
    const searchInput = document.getElementById("searchInput");
    const stateFilter = document.getElementById("stateFilter");
    const editModal = document.getElementById("editModal");
    const deleteModal = document.getElementById("deleteModal");
    const confirmDeleteBtn = document.getElementById("confirmDeleteBtn");

    let predictionsCache = [];
    let historyChart = null;
    let pendingDeleteId = null;

    function showSkeletons() {
        document.getElementById("kpiSkeleton").classList.remove("hidden");
        document.getElementById("kpiReal").classList.add("hidden");
        document.getElementById("chartSkeleton").classList.remove("hidden");
        document.getElementById("chartRealWrap").classList.add("hidden");
        document.getElementById("tableSkeleton").classList.remove("hidden");
        document.getElementById("tableRealWrap").classList.add("hidden");
    }

    function hideSkeletons() {
        document.getElementById("kpiSkeleton").classList.add("hidden");
        document.getElementById("kpiReal").classList.remove("hidden");
        document.getElementById("chartSkeleton").classList.add("hidden");
        document.getElementById("chartRealWrap").classList.remove("hidden");
        document.getElementById("tableSkeleton").classList.add("hidden");
        document.getElementById("tableRealWrap").classList.remove("hidden");
    }

    function renderKPIs(kpi) {
        document.getElementById("kpiTotal").textContent = kpi.total_predictions;
        document.getElementById("kpiAvgProfit").textContent = window.formatUSD(kpi.avg_profit);
        document.getElementById("kpiMaxProfit").textContent = window.formatUSD(kpi.max_profit);
        document.getElementById("kpiTotalRd").textContent = window.formatUSD(kpi.total_rd_spend);
    }

    function renderChart(items) {
        const ctx = document.getElementById("historyChart");
        if (!ctx || typeof Chart === "undefined") return;

        const ordered = [...items].reverse().slice(-10);
        const labels = ordered.map((i) => i.startup_name);
        const profits = ordered.map((i) => i.predicted_profit);
        const rdSpends = ordered.map((i) => i.rd_spend);

        if (historyChart) {
            historyChart.destroy();
        }

        historyChart = new Chart(ctx, {
            type: "bar",
            data: {
                labels: labels.length ? labels : ["No Data Yet"],
                datasets: [
                    {
                        label: "Predicted Profit ($)",
                        data: profits.length ? profits : [0],
                        backgroundColor: "#B60000",
                        borderColor: "#111111",
                        borderWidth: 2,
                    },
                    {
                        label: "R&D Spend ($)",
                        data: rdSpends.length ? rdSpends : [0],
                        backgroundColor: "#111111",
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
                            color: "#111111",
                            font: { family: "'Space Grotesk', sans-serif", weight: "bold" },
                        },
                    },
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: (v) => "$" + Number(v).toLocaleString(),
                            color: "#111111",
                        },
                    },
                    x: {
                        ticks: { color: "#111111" },
                    },
                },
            },
        });
    }

    function escapeHtml(text) {
        const div = document.createElement("div");
        div.textContent = text;
        return div.innerHTML;
    }

    function renderTable(items) {
        const tbody = document.getElementById("predictionsTbody");
        if (!tbody) return;

        if (!items.length) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="7" style="text-align:center; padding:32px; color:#4A4A55; font-weight:600;">
                        No prediction records found. Create your first startup profit projection using the form above!
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = items
            .map(
                (item) => `
            <tr>
                <td>
                    <strong>${escapeHtml(item.startup_name)}</strong>
                    <div class="mono" style="font-size:0.74rem; color:#4A4A55;">#${item.id} &middot; ${item.created_at}</div>
                </td>
                <td class="mono">${window.formatUSD(item.rd_spend)}</td>
                <td class="mono">${window.formatUSD(item.administration)}</td>
                <td class="mono">${window.formatUSD(item.marketing_spend)}</td>
                <td><span class="state-pill">${escapeHtml(item.state)}</span></td>
                <td class="mono" style="font-weight:700; color:#B60000;">${window.formatUSD(item.predicted_profit)}</td>
                <td>
                    <div class="action-group">
                        <button type="button" class="btn btn-light btn-sm" data-edit-id="${item.id}">Edit</button>
                        <button type="button" class="btn btn-dark btn-sm" data-delete-id="${item.id}">Delete</button>
                    </div>
                </td>
            </tr>
        `
            )
            .join("");

        tbody.querySelectorAll("[data-edit-id]").forEach((btn) => {
            btn.addEventListener("click", () => openEditModal(Number(btn.dataset.editId)));
        });

        tbody.querySelectorAll("[data-delete-id]").forEach((btn) => {
            btn.addEventListener("click", () => openDeleteModal(Number(btn.dataset.deleteId)));
        });
    }

    async function loadPredictions({ withSkeleton = false } = {}) {
        const startTime = Date.now();
        if (withSkeleton) showSkeletons();

        const params = new URLSearchParams();
        if (searchInput && searchInput.value.trim()) params.set("search", searchInput.value.trim());
        if (stateFilter && stateFilter.value) params.set("state", stateFilter.value);

        try {
            const res = await fetch(`/api/predictions?${params.toString()}`, {
                credentials: "same-origin",
            });
            if (!res.ok) throw new Error("Failed to load predictions.");
            const data = await res.json();

            if (withSkeleton) {
                const elapsed = Date.now() - startTime;
                const minDelay = 580; // Smoothly visible skeleton phase
                if (elapsed < minDelay) {
                    await new Promise((r) => setTimeout(r, minDelay - elapsed));
                }
            }

            predictionsCache = data.predictions || [];
            renderKPIs(data.kpi);
            renderChart(predictionsCache);
            renderTable(predictionsCache);
            if (withSkeleton) hideSkeletons();
        } catch (err) {
            if (withSkeleton) hideSkeletons();
            window.showToast(err.message || "Error loading dashboard data.", "error");
        }
    }

    // Create Prediction
    if (createForm) {
        createForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const submitBtn = document.getElementById("predictSubmitBtn");
            submitBtn.disabled = true;
            submitBtn.textContent = "Calculating...";

            const payload = {
                startup_name: document.getElementById("startupName").value.trim() || "Untitled Venture",
                rd_spend: Number(document.getElementById("rdSpend").value),
                administration: Number(document.getElementById("adminSpend").value),
                marketing_spend: Number(document.getElementById("marketingSpend").value),
                state: document.getElementById("stateInput").value,
            };

            try {
                const res = await fetch("/api/predictions", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    credentials: "same-origin",
                    body: JSON.stringify(payload),
                });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || "Could not create prediction.");

                const banner = document.getElementById("resultBanner");
                document.getElementById("resultBannerValue").textContent = window.formatUSD(
                    data.prediction.predicted_profit
                );
                document.getElementById("resultBannerName").textContent = `${data.prediction.startup_name} (${data.prediction.state})`;
                banner.classList.add("visible");

                createForm.reset();
                window.showToast("Startup profit predicted & saved to PostgreSQL!", "success");
                await loadPredictions({ withSkeleton: false });
            } catch (err) {
                window.showToast(err.message, "error");
            } finally {
                submitBtn.disabled = false;
                submitBtn.textContent = "Predict & Save Profit";
            }
        });
    }

    // Open Edit Modal
    function openEditModal(id) {
        const rec = predictionsCache.find((x) => x.id === id);
        if (!rec || !editModal) return;

        document.getElementById("editId").value = rec.id;
        document.getElementById("editStartupName").value = rec.startup_name;
        document.getElementById("editRdSpend").value = rec.rd_spend;
        document.getElementById("editAdminSpend").value = rec.administration;
        document.getElementById("editMarketingSpend").value = rec.marketing_spend;
        document.getElementById("editState").value = rec.state;
        editModal.classList.add("open");
    }

    if (editForm) {
        editForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const id = document.getElementById("editId").value;
            const payload = {
                startup_name: document.getElementById("editStartupName").value.trim() || "Untitled Venture",
                rd_spend: Number(document.getElementById("editRdSpend").value),
                administration: Number(document.getElementById("editAdminSpend").value),
                marketing_spend: Number(document.getElementById("editMarketingSpend").value),
                state: document.getElementById("editState").value,
            };

            try {
                const res = await fetch(`/api/predictions/${id}`, {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    credentials: "same-origin",
                    body: JSON.stringify(payload),
                });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || "Failed to update record.");

                editModal.classList.remove("open");
                window.showToast(
                    `Updated! New predicted profit: ${window.formatUSD(data.prediction.predicted_profit)}`,
                    "success"
                );
                await loadPredictions({ withSkeleton: false });
            } catch (err) {
                window.showToast(err.message, "error");
            }
        });
    }

    // Open Delete Modal
    function openDeleteModal(id) {
        const rec = predictionsCache.find((x) => x.id === id);
        if (!rec || !deleteModal) return;
        pendingDeleteId = id;
        document.getElementById("deleteTargetName").textContent = `${rec.startup_name} (#${rec.id})`;
        deleteModal.classList.add("open");
    }

    if (confirmDeleteBtn) {
        confirmDeleteBtn.addEventListener("click", async () => {
            if (!pendingDeleteId) return;
            try {
                const res = await fetch(`/api/predictions/${pendingDeleteId}`, {
                    method: "DELETE",
                    credentials: "same-origin",
                });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || "Failed to delete record.");

                deleteModal.classList.remove("open");
                pendingDeleteId = null;
                window.showToast("Prediction record deleted from database.", "success");
                await loadPredictions({ withSkeleton: false });
            } catch (err) {
                window.showToast(err.message, "error");
            }
        });
    }

    // Modal close buttons
    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
        btn.addEventListener("click", () => {
            if (editModal) editModal.classList.remove("open");
            if (deleteModal) deleteModal.classList.remove("open");
        });
    });

    // Search & Filter listeners
    let searchTimer = null;
    if (searchInput) {
        searchInput.addEventListener("input", () => {
            clearTimeout(searchTimer);
            searchTimer = setTimeout(() => loadPredictions({ withSkeleton: false }), 220);
        });
    }
    if (stateFilter) {
        stateFilter.addEventListener("change", () => loadPredictions({ withSkeleton: false }));
    }

    // Initial dashboard boot with Skeleton Loader
    loadPredictions({ withSkeleton: true });
});
