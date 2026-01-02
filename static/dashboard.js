document.addEventListener('DOMContentLoaded', function () {
    const socket = io();
    
    // Theme Management
    const themeToggle = document.getElementById('theme-toggle');
    const themeIcon = document.querySelector('.theme-icon');
    const savedTheme = localStorage.getItem('theme') || 'dark';
    
    document.documentElement.setAttribute('data-theme', savedTheme);
    themeIcon.textContent = savedTheme === 'dark' ? '☀️' : '🌙';

    themeToggle.addEventListener('click', () => {
        const currentTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
        themeIcon.textContent = newTheme === 'dark' ? '☀️' : '🌙';
        if (fraudRatioChart) fraudRatioChart.update();
        if (fraudTrendsChart) fraudTrendsChart.update();
    });

    // Chart.js Default Config
    Chart.defaults.font.family = "'Inter', sans-serif";
    Chart.defaults.color = '#94a3b8';

    // Risk Ratio Chart (Doughnut)
    let fraudRatioChart;
    const fraudRatioCtx = document.getElementById('fraud-ratio-chart').getContext('2d');
    fraudRatioChart = new Chart(fraudRatioCtx, {
        type: 'doughnut',
        data: {
            labels: ['LEGITIMATE', 'FRAUDULENT'],
            datasets: [{
                data: [85, 15], // Initial simulated data
                backgroundColor: ['#10b981', '#ef4444'],
                hoverBackgroundColor: ['#059669', '#dc2626'],
                borderWidth: 0,
                weight: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '80%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        usePointStyle: true,
                        pointStyle: 'circle',
                        padding: 20,
                        font: { size: 10, weight: '700' }
                    }
                },
                tooltip: {
                    backgroundColor: '#0f172a',
                    padding: 12,
                    titleFont: { size: 14, weight: '800' }
                }
            }
        }
    });

    // Trends Chart (Line)
    let fraudTrendsChart;
    const fraudTrendsCtx = document.getElementById('fraud-trends-chart').getContext('2d');
    fraudTrendsChart = new Chart(fraudTrendsCtx, {
        type: 'line',
        data: {
            labels: ['13:00', '13:10', '13:20', '13:30', '13:40', '13:50', '14:00'],
            datasets: [{
                label: 'Risk Activity',
                data: [4, 12, 8, 19, 14, 25, 12],
                borderColor: '#6366f1',
                borderWidth: 3,
                backgroundColor: (context) => {
                    const ctx = context.chart.ctx;
                    const gradient = ctx.createLinearGradient(0, 0, 0, 150);
                    gradient.addColorStop(0, 'rgba(99, 102, 241, 0.2)');
                    gradient.addColorStop(1, 'rgba(99, 102, 241, 0)');
                    return gradient;
                },
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                pointHoverRadius: 6,
                pointHoverBackgroundColor: '#6366f1',
                pointHoverBorderColor: '#ffffff',
                pointHoverBorderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: { 
                    beginAtZero: true, 
                    grid: { color: 'rgba(148, 163, 184, 0.05)', drawBorder: false },
                    ticks: { display: false } 
                },
                x: { 
                    grid: { display: false },
                    ticks: { font: { size: 9, weight: '600' } }
                }
            },
            interaction: { intersect: false, mode: 'index' }
        }
    });

    // Stat Synchronization
    socket.on('stats_update', (stats) => {
        if (stats.feedback_stats) {
            document.getElementById('total-transactions').textContent = stats.feedback_stats.total_feedback || 0;
            document.getElementById('fraud-cases').textContent = stats.feedback_stats.fraud_feedback || 0;
            const rate = stats.feedback_stats.fraud_percentage || 0;
            document.getElementById('fraud-rate').textContent = rate.toFixed(1) + '%';
            
            const legit = stats.feedback_stats.total_feedback - stats.feedback_stats.fraud_feedback;
            fraudRatioChart.data.datasets[0].data = [legit > 0 ? legit : 85, stats.feedback_stats.fraud_feedback > 0 ? stats.feedback_stats.fraud_feedback : 15];
            fraudRatioChart.update();
        }
        if (stats.model_stats) {
            // Update model stats if elements exist
            const versionBadge = document.getElementById('model-version-badge');
            const perfBadge = document.getElementById('model-performance-badge');
            if (versionBadge) versionBadge.textContent = 'v' + stats.model_stats.model_version;
            if (perfBadge) perfBadge.textContent = (stats.model_stats.accuracy * 100).toFixed(1) + '% ACC';
        }
    });

    socket.on('new_transaction', (data) => {
        addTransaction(data.transaction, data.result);
        updateTrends();
    });

    // Transaction Feed Logic
    function addTransaction(tx, res) {
        const tbody = document.getElementById('transactions-body');
        if (tbody.querySelector('.italic')) tbody.innerHTML = '';
        
        const row = document.createElement('tr');
        row.className = 'animated-row ' + (res.probability > 0.5 ? 'fraud-row' : '');
        
        const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        const probVal = (res.probability * 100).toFixed(1);
        const probClass = res.probability > 0.7 ? 'text-danger fw-bold' : (res.probability > 0.3 ? 'text-warning' : 'text-success');

        row.innerHTML = `
            <td><code class="text-secondary" style="font-family: 'JetBrains Mono';">${time}</code></td>
            <td>
                <div class="fw-bold" style="font-size: 0.8rem;">${tx.merchant_id}</div>
                <div class="small text-muted" style="font-size: 0.7rem; font-family: 'JetBrains Mono';">${tx.device_id.substring(0,12)}...</div>
            </td>
            <td class="fw-bold">₹${parseFloat(tx.amount).toLocaleString()}</td>
            <td class="${probClass}">${probVal}%</td>
            <td>
                <span class="badge ${res.prediction === 'Fraud' ? 'bg-danger' : 'bg-success'}" 
                      style="font-size: 0.65rem; padding: 4px 10px; border-radius: 6px;">
                    ${res.prediction.toUpperCase()}
                </span>
            </td>
            <td>
                <button class="icon-btn btn-sm action-mark-incorrect" data-txid="${tx.transaction_id || Date.now()}" title="Flag Prediction">
                   <i class="fas fa-triangle-exclamation"></i>
                </button>
            </td>
        `;
        tbody.prepend(row);
        if (tbody.children.length > 15) tbody.lastElementChild.remove();

        row.querySelector('.action-mark-incorrect').addEventListener('click', function() {
            markIncorrect(this.dataset.txid, res.prediction, this);
        });

        updateConfidence(res.probability);
    }

    async function markIncorrect(txid, pred, btn) {
        const originalContent = btn.innerHTML;
        btn.innerHTML = '<i class="fas fa-cog fa-spin"></i>';
        btn.disabled = true;

        try {
            const response = await fetch('/api/feedback', {
                method: 'POST',
                headers: { 
                    'Content-Type': 'application/json',
                    'X-API-Key': 'default-api-key'  // For development only
                },
                body: JSON.stringify({
                    transaction_id: txid,
                    true_label: pred === 'Fraud' ? 'Legit' : 'Fraud'
                })
            });
            const data = await response.json();
            if (data.status === 'success') {
                btn.innerHTML = '<i class="fas fa-check"></i>';
                btn.style.color = 'var(--success)';
                btn.style.borderColor = 'var(--success)';
            } else { throw new Error(data.error); }
        } catch (e) {
            btn.innerHTML = '<i class="fas fa-times"></i>';
            btn.style.color = 'var(--danger)';
            btn.disabled = false;
        }
    }
    
    function updateConfidence(prob) {
        const bar = document.getElementById('confidence-bar');
        const textArea = document.getElementById('confidence-text-display');
        const avgDisplay = document.getElementById('avg-confidence');
        const p = (prob * 100).toFixed(1);
        if (bar) bar.style.width = p + '%';
        if (textArea) textArea.textContent = p + '%';
        if (avgDisplay) avgDisplay.textContent = (100 - parseFloat(p)).toFixed(1);
    }

    // Trend Simulation for Demo
    let trendData = [4, 12, 8, 19, 14, 25, 12];
    let trendLabels = ['13:00', '13:10', '13:20', '13:30', '13:40', '13:50', '14:00'];
    function updateTrends() {
        trendData.push(Math.floor(Math.random() * 30));
        trendLabels.push(new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }));
        if (trendData.length > 12) { trendData.shift(); trendLabels.shift(); }
        fraudTrendsChart.data.labels = trendLabels;
        fraudTrendsChart.data.datasets[0].data = trendData;
        fraudTrendsChart.update('none');
    }

    // Control Center Stream
    let streamInterval = null;
    const streamBtn = document.getElementById('start-stream');
    if (streamBtn) {
        streamBtn.addEventListener('click', () => {
            if (streamInterval) {
                clearInterval(streamInterval);
                streamInterval = null;
                streamBtn.textContent = 'Connect Monitor';
                streamBtn.classList.remove('btn-glow-danger');
                streamBtn.classList.add('btn-glow-success');
            } else {
                streamInterval = setInterval(() => {
                    const tx = { amount: 500 + Math.random()*15000, merchant_id: 'MID_' + Math.floor(Math.random()*9000), device_id: 'DEV_' + Math.floor(Math.random()*9000) };
                    const isFraud = Math.random() > 0.8;
                    const res = { prediction: isFraud ? 'Fraud' : 'Legit', probability: isFraud ? 0.7 + Math.random()*0.3 : Math.random()*0.4 };
                    addTransaction(tx, res);
                }, 3000);
                streamBtn.textContent = 'Disconnecting...';
                setTimeout(() => { streamBtn.textContent = 'Active Monitor'; }, 500);
                streamBtn.classList.remove('btn-glow-success');
                streamBtn.classList.add('btn-glow-danger');
            }
        });
    }

    // Filter functionality
    const applyFiltersBtn = document.getElementById('apply-filters');
    const clearFiltersBtn = document.getElementById('clear-filters');
    
    if (applyFiltersBtn) {
        applyFiltersBtn.addEventListener('click', () => {
            const merchantFilter = document.getElementById('merchant-filter');
            const amountFilter = document.getElementById('amount-filter');
            
            if (merchantFilter && amountFilter) {
                const merchant = merchantFilter.value;
                const amount = amountFilter.value;
                
                console.log('Filters applied:', { merchant, amount });
                showNotify('Filters applied successfully', 'success');
            }
        });
    }
    
    if (clearFiltersBtn) {
        clearFiltersBtn.addEventListener('click', () => {
            const merchantFilter = document.getElementById('merchant-filter');
            const amountFilter = document.getElementById('amount-filter');
            
            if (merchantFilter) merchantFilter.value = '';
            if (amountFilter) amountFilter.value = '';
            
            console.log('Filters cleared');
            showNotify('Filters reset', 'info');
        });
    }
    
    socket.emit('request_stats');
});

function showNotify(msg, type) {
    // Simple notification implementation or console
    console.log(`[${type.toUpperCase()}] ${msg}`);
    // Optionally inject a toast if needed
}