// TeluGuard Admin Dashboard Logic
const API_BASE = 'http://localhost:8000';

document.addEventListener('DOMContentLoaded', () => {
    // Auth Check
    const token = localStorage.getItem('adminToken');
    if (!token) {
        window.location.href = 'login.html';
        return;
    }

    fetchStats();
    fetchDocuments(); // Load database view on start
    initializeEventListeners();
});

function initializeEventListeners() {
    // Logout
    document.getElementById('logoutBtn')?.addEventListener('click', () => {
        localStorage.removeItem('adminToken');
        window.location.href = 'login.html';
    });

    // Refresh Data
    document.getElementById('refreshDataBtn').addEventListener('click', fetchDocuments);

    // Index All
    document.getElementById('indexAllBtn').addEventListener('click', indexAllDocuments);

    // PDF Selection
    const pdfInput = document.getElementById('pdfUpload');
    const fileNameDisplay = document.getElementById('fileNameDisplay');
    const uploadBtn = document.getElementById('uploadBtn');

    pdfInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            fileNameDisplay.textContent = e.target.files[0].name;
            uploadBtn.disabled = false;
        }
    });

    // Upload Action
    uploadBtn.addEventListener('click', uploadPdf);

    // Clear Database
    document.getElementById('clearDbBtn').addEventListener('click', clearDatabase);
}

async function fetchStats() {
    try {
        const response = await fetch(`${API_BASE}/api/admin/stats`);
        const data = await response.json();

        document.getElementById('totalDocs').textContent = data.total_documents || 0;
        document.getElementById('vectorDim').textContent = data.dimension || 384;

        const statusEl = document.getElementById('systemStatus');
        statusEl.textContent = 'Online';
        statusEl.className = 'stat-value status-healthy';
    } catch (error) {
        console.error('Stats fetch error:', error);
        document.getElementById('systemStatus').textContent = 'Error';
        document.getElementById('systemStatus').className = 'stat-value status-error';
    }
}

async function indexAllDocuments() {
    const btn = document.getElementById('indexAllBtn');
    const feedback = document.getElementById('indexProgress');

    btn.disabled = true;
    btn.textContent = 'Indexing...';
    feedback.textContent = 'Scanning raw data directory...';

    try {
        const response = await fetch(`${API_BASE}/api/admin/index/all`, { method: 'POST' });
        const data = await response.json();

        if (response.ok) {
            feedback.innerHTML = `✅ ${data.message}`;
            fetchStats();
        } else {
            feedback.innerHTML = `❌ Error: ${data.detail || 'Indexing failed'}`;
        }
    } catch (error) {
        feedback.innerHTML = `❌ Error: ${error.message}`;
    } finally {
        btn.disabled = false;
        btn.textContent = 'Index Now';
    }
}

async function uploadPdf() {
    const fileInput = document.getElementById('pdfUpload');
    const btn = document.getElementById('uploadBtn');
    const feedback = document.getElementById('uploadProgress');

    if (fileInput.files.length === 0) return;

    const file = fileInput.files[0];
    const formData = new FormData();
    formData.append('file', file);

    btn.disabled = true;
    btn.textContent = 'Uploading...';
    feedback.textContent = 'Processing PDF chunks...';

    try {
        const response = await fetch(`${API_BASE}/api/admin/upload/pdf`, {
            method: 'POST',
            body: formData
        });
        const data = await response.json();

        if (response.ok) {
            feedback.innerHTML = `✅ Uploaded! Indexed ${data.chunks_indexed} chunks.`;
            fetchStats();
            fileInput.value = '';
            document.getElementById('fileNameDisplay').textContent = '';
        } else {
            feedback.innerHTML = `❌ Error: ${data.detail || 'Upload failed'}`;
        }
    } catch (error) {
        feedback.innerHTML = `❌ Error: ${error.message}`;
    } finally {
        btn.disabled = false;
        btn.textContent = 'Upload & Index';
    }
}

async function clearDatabase() {
    if (!confirm('Are you absolutely sure? This will delete all indexed data and the AI will stop answering questions until you re-index.')) {
        return;
    }

    const btn = document.getElementById('clearDbBtn');
    const feedback = document.getElementById('clearProgress');

    btn.disabled = true;
    feedback.textContent = 'Clearing...';

    try {
        const response = await fetch(`${API_BASE}/api/admin/clear`, { method: 'DELETE' });
        if (response.ok) {
            feedback.textContent = '✅ Database cleared successfully.';
            fetchStats();
        } else {
            feedback.textContent = '❌ Failed to clear database.';
        }
    } catch (error) {
        feedback.textContent = `❌ Error: ${error.message}`;
    } finally {
        btn.disabled = false;
    }
}

async function fetchDocuments() {
    const tableBody = document.getElementById('documentsTableBody');
    tableBody.innerHTML = '<tr><td colspan="4" style="text-align: center; padding: 2rem;">Loading data...</td></tr>';

    try {
        const response = await fetch(`${API_BASE}/api/admin/documents`);
        const documents = await response.json();

        if (documents.length === 0) {
            tableBody.innerHTML = '<tr><td colspan="4" style="text-align: center; padding: 2rem;">No documents indexed.</td></tr>';
            return;
        }

        tableBody.innerHTML = documents.map(doc => {
            const metadata = doc.metadata || {};
            return `
                <tr>
                    <td><strong>${metadata.scheme_id || 'Unknown'}</strong></td>
                    <td><div class="chunk-text">${doc.text}</div></td>
                    <td><span class="lang-badge">${metadata.language || 'N/A'}</span></td>
                    <td><small>${metadata.source || 'JSON Data'}</small></td>
                </tr>
            `;
        }).join('');
    } catch (error) {
        console.error('Error fetching documents:', error);
        tableBody.innerHTML = '<tr><td colspan="4" style="text-align: center; padding: 2rem; color: var(--danger);">Error loading data.</td></tr>';
    }
}
