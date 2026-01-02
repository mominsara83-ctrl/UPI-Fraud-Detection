document.addEventListener('DOMContentLoaded', function () {
    // Theme Management
    const themeToggle = document.getElementById('theme-toggle');
    const themeIcon = document.querySelector('.theme-icon');
    const savedTheme = localStorage.getItem('theme') || 'light';
    
    document.documentElement.setAttribute('data-theme', savedTheme);
    themeIcon.textContent = savedTheme === 'dark' ? '☀️' : '🌙';

    themeToggle.addEventListener('click', () => {
        const currentTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
        themeIcon.textContent = newTheme === 'dark' ? '☀️' : '🌙';
        if (heatmapChart) heatmapChart.update();
    });

    // Single Prediction Logic
    const transactionForm = document.getElementById('transaction-form');
    transactionForm.addEventListener('submit', async function (e) {
        e.preventDefault();
        const submitBtn = document.getElementById('check-btn');
        const originalContent = submitBtn.innerHTML;
        
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fas fa-circle-notch fa-spin"></i> SECURING...';

        try {
            // Get form data and convert to object
            const formData = new FormData(this);
            const data = Object.fromEntries(formData.entries());
            
            // Convert numeric fields
            data.amount = parseFloat(data.amount);
            data.behavior_score = parseFloat(data.behavior_score);
            
            // Validate required fields
            if (!data.amount || isNaN(data.amount) || data.amount <= 0) {
                throw new Error('Amount must be a positive number');
            }
            
            if (isNaN(data.behavior_score) || data.behavior_score < 0 || data.behavior_score > 1) {
                throw new Error('Behavior score must be between 0 and 1');
            }
            
            // Get current timestamp if not provided
            if (!data.time) {
                data.time = new Date().toISOString();
            }

            const response = await fetch('/predict', {
                method: 'POST',
                headers: { 
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-API-Key': 'default-api-key'  // For development only
                },
                body: JSON.stringify(data)
            });
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.error || `Server error: ${response.status}`);
            }
            
            const result = await response.json();
            
            updateDashboard(result);
            addToLiveTransactions(data, result);
            showNotify('Transaction analyzed successfully', 'success');
        } catch (error) {
            console.error('Prediction error:', error);
            showNotify(`Security analysis failed: ${error.message}`, 'danger');
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalContent;
        }
    });

    // Batch Prediction Logic
    const batchForm = document.getElementById('batch-upload-form');
    batchForm.addEventListener('submit', async function (e) {
        e.preventDefault();
        const batchBtn = document.querySelector('.batch-submit-btn');
        const originalContent = batchBtn.innerHTML;
        const fileInput = document.getElementById('batch_csv_file');
        
        if (!fileInput.files[0]) return showNotify('Upload a CSV first', 'warning');

        batchBtn.disabled = true;
        batchBtn.innerHTML = '<i class="fas fa-microchip fa-spin"></i> ANALYZING BATCH...';

        const formData = new FormData();
        formData.append('file', fileInput.files[0]);

        try {
            const response = await fetch('/batch_predict', {
                method: 'POST', 
                headers: {
                    'X-API-Key': 'default-api-key'  // For development only
                },
                body: formData
            });
            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || 'Batch processing reported an error');
            }
            
            const blob = await response.blob();
            const text = await blob.text();
            processBatchSummary(text, blob);
            showNotify('Batch analysis complete', 'success');
        } catch (error) {
            console.error('Batch error:', error);
            showNotify('Batch processing failed: ' + error.message, 'danger');
        } finally {
            batchBtn.disabled = false;
            batchBtn.innerHTML = originalContent;
        }
    });

    let batchResultsBlob = null;
    function processBatchSummary(csvText, blob) {
        batchResultsBlob = blob;
        const lines = csvText.split('\n').map(l => l.trim()).filter(l => l);
        if (lines.length < 2) return;
    
        const headers = lines[0].split(',').map(h => h.trim().toLowerCase());
        const pIdx = headers.indexOf('prediction');
        const probIdx = headers.indexOf('probability');
    
        if (pIdx === -1 || probIdx === -1) {
            console.error('Headers missing keys:', headers);
            return;
        }
    
        let fraud = 0, legit = 0, totalProb = 0;
        const rows = lines.slice(1);
            
        rows.forEach(line => {
            const vals = line.split(',');
            const pred = vals[pIdx]?.trim().toLowerCase();
            if (pred === 'fraud') fraud++; else legit++; 
            totalProb += parseFloat(vals[probIdx] || 0);
        });
    
        document.getElementById('total-transactions').textContent = rows.length;
        document.getElementById('fraud-count').textContent = fraud;
        document.getElementById('legit-count').textContent = legit;
        document.getElementById('avg-fraud-prob').textContent = ((totalProb / rows.length) * 100).toFixed(1) + '%';
            
        const resultContainer = document.getElementById('batch-result-container');
        resultContainer.style.display = 'block';
        resultContainer.classList.add('animated-fade');
        resultContainer.scrollIntoView({ behavior: 'smooth' });
    }
    
    document.getElementById('download-results-btn').addEventListener('click', () => {
        if (!batchResultsBlob) return;
        const url = window.URL.createObjectURL(batchResultsBlob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `Risk_Analysis_${new Date().getTime()}.csv`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
    });
    
    // Dashboard UI Components
    function updateDashboard(result) {
        const status = document.getElementById('prediction-status');
        const prob = document.getElementById('prediction-probability');
        const fill = document.getElementById('gauge-fill');
    
        status.textContent = result.prediction;
        status.className = 'prediction-status ' + result.prediction.toLowerCase();
        prob.textContent = (result.probability * 100).toFixed(1) + '%';
            
        // Ensure fill width stays in range
        const pVal = result.probability * 100;
        fill.style.width = pVal + '%';
    
        const factors = document.getElementById('factors-container');
        factors.innerHTML = '';
        if (result.top_features && result.top_features.length > 0) {
            result.top_features.forEach(f => {
                const item = document.createElement('div');
                item.className = 'factor-item animated-fade';
                item.innerHTML = `
                    <div class="factor-header">
                        <span>${f.feature.replace(/_/g, ' ')}</span>
                        <span class="factor-value ${f.contribution > 0 ? 'positive' : 'negative'}">
                            ${f.contribution > 0 ? '+' : ''}${f.contribution.toFixed(3)}
                        </span>
                    </div>
                    <div class="factor-explanation">${f.explanation}</div>
                `;
                factors.appendChild(item);
            });
        } else {
            factors.innerHTML = '<div class="factors-placeholder">No high-impact factors detected</div>';
        }
        updateRiskHeatmap(result.probability);
    }
    
    // Heatmap Visualization
    let heatmapChart = null;
    function initializeHeatmap() {
        const canvas = document.getElementById('heatmap-chart');
        if (!canvas) return;
            
        const ctx = canvas.getContext('2d');
        // Initial simulated data for visual impact
        const initialData = [12, 45, 28, 15, 8, 4, 3, 2, 8, 14];
            
        heatmapChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['0-10%', '10-20%', '20-30%', '30-40%', '40-50%', '50-60%', '60-70%', '70-80%', '80-90%', '90-100%'],
                datasets: [{
                    data: initialData,
                    backgroundColor: 'rgba(99, 102, 241, 0.4)',
                    borderColor: '#6366f1',
                    borderWidth: 2,
                    borderRadius: 6,
                    hoverBackgroundColor: '#6366f1'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { 
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: '#0f172a',
                        titleFont: { family: 'Inter', weight: '700' },
                        bodyFont: { family: 'Inter' }
                    }
                },
                scales: {
                    y: { 
                        beginAtZero: true, 
                        grid: { color: 'rgba(148, 163, 184, 0.1)', drawBorder: false },
                        ticks: { color: '#64748b', font: { size: 10 } }
                    },
                    x: { 
                        grid: { display: false },
                        ticks: { color: '#64748b', font: { size: 10 } }
                    }
                }
            }
        });
    }
    
    function updateRiskHeatmap(prob) {
        if (!heatmapChart) initializeHeatmap();
        if (!heatmapChart) return;
        const bin = Math.min(Math.floor(prob * 10), 9);
        heatmapChart.data.datasets[0].data[bin]++;
        heatmapChart.update();
    }
        
    // Initialize heatmap with proper error handling
    function initializeHeatmap() {
        const canvas = document.getElementById('heatmap-chart');
        if (!canvas) {
            console.error('Heatmap canvas not found');
            return;
        }
            
        const ctx = canvas.getContext('2d');
        if (!ctx) {
            console.error('Failed to get canvas context');
            return;
        }
            
        // Initial simulated data for visual impact
        const initialData = [12, 45, 28, 15, 8, 4, 3, 2, 8, 14];
            
        heatmapChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['0-10%', '10-20%', '20-30%', '30-40%', '40-50%', '50-60%', '60-70%', '70-80%', '80-90%', '90-100%'],
                datasets: [{
                    data: initialData,
                    backgroundColor: 'rgba(99, 102, 241, 0.4)',
                    borderColor: '#6366f1',
                    borderWidth: 2,
                    borderRadius: 6,
                    hoverBackgroundColor: '#6366f1'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { 
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: '#0f172a',
                        titleFont: { family: 'Inter', weight: '700' },
                        bodyFont: { family: 'Inter' }
                    }
                },
                scales: {
                    y: { 
                        beginAtZero: true, 
                        grid: { color: 'rgba(148, 163, 184, 0.1)', drawBorder: false },
                        ticks: { color: '#64748b', font: { size: 10 } }
                    },
                    x: { 
                        grid: { display: false },
                        ticks: { color: '#64748b', font: { size: 10 } }
                    }
                }
            }
        });
    }
    
    // Initialize Socket.IO connection
    const socket = io();
        
    // Listen for new transactions from the server
    socket.on('new_transaction', (data) => {
        addToLiveTransactions(data.transaction, data.result);
        updateRiskHeatmap(data.result.probability);
    });
        
    // Listen for connection status
    socket.on('connect', () => {
        console.log('Connected to server');
        showNotify('Connected to threat monitoring system', 'success');
    });
        
    socket.on('disconnect', () => {
        console.log('Disconnected from server');
        showNotify('Disconnected from threat monitoring system', 'warning');
    });
        
    // Request initial stats on page load
    socket.emit('request_stats');

    function addToLiveTransactions(data, result) {
        const tbody = document.getElementById('transactions-body');
        if (tbody.querySelector('.italic')) tbody.innerHTML = '';
        
        const row = document.createElement('tr');
        row.className = 'animated-row ' + (result.probability > 0.5 ? 'fraud-row' : '');
        
        const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        const probVal = (result.probability * 100).toFixed(1);
        const probClass = result.probability > 0.7 ? 'text-danger fw-bold' : (result.probability > 0.3 ? 'text-warning' : 'text-success');

        row.innerHTML = `
            <td><code class="text-secondary" style="font-family: 'JetBrains Mono';">${time}</code></td>
            <td>
                <div class="fw-bold" style="font-size: 0.8rem;">${data.merchant_id}</div>
                <div class="small text-muted" style="font-size: 0.7rem; font-family: 'JetBrains Mono';">${data.device_id.substring(0,12)}...</div>
            </td>
            <td class="fw-bold">₹${parseFloat(data.amount).toLocaleString()}</td>
            <td class="${probClass}">${probVal}%</td>
            <td>
                <span class="badge ${result.prediction === 'Fraud' ? 'bg-danger' : 'bg-success'}" 
                      style="font-size: 0.65rem; padding: 4px 10px; border-radius: 6px;">
                    ${result.prediction.toUpperCase()}
                </span>
            </td>
            <td>
                <button class="icon-btn btn-sm action-mark-incorrect" data-txid="${data.transaction_id || Date.now()}" title="Flag Prediction">
                   <i class="fas fa-triangle-exclamation"></i>
                </button>
            </td>
        `;
        tbody.prepend(row);
        if (tbody.children.length > 15) tbody.lastElementChild.remove();

        row.querySelector('.action-mark-incorrect').addEventListener('click', function() {
            markAsIncorrect(this.dataset.txid, result.prediction, this);
        });
    }

    async function markAsIncorrect(txid, pred, btn) {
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

    function showNotify(msg, type) {
        // Simple notification implementation or console
        console.log(`[${type.toUpperCase()}] ${msg}`);
        // Optionally inject a toast if needed
    }

    initializeHeatmap();
});