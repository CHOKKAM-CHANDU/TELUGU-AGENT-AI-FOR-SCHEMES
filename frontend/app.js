// TeluGuard Frontend Application
const API_BASE = 'http://localhost:8000';

// State
let currentLanguage = 'te';
let isRecording = false;
let recognition = null;

// DOM Elements
const messagesContainer = document.getElementById('messages');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const voiceBtn = document.getElementById('voiceBtn');
const sourcesModal = document.getElementById('sourcesModal');
const closeModal = document.getElementById('closeModal');
const modalBody = document.getElementById('modalBody');
const langButtons = document.querySelectorAll('.nav-btn');
const quickBtns = document.querySelectorAll('.quick-btn');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeEventListeners();
    initializeSpeechRecognition();
    loadDynamicSchemes(); // Load schemes dynamically on startup
});

function initializeEventListeners() {
    // Send message
    sendBtn.addEventListener('click', sendMessage);
    messageInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendMessage();
    });

    // Voice input
    voiceBtn.addEventListener('click', toggleVoiceRecording);

    // Language toggle
    langButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            langButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            currentLanguage = btn.dataset.lang;
            updatePlaceholder();
        });
    });

    // Quick questions
    quickBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            messageInput.value = btn.dataset.question;
            sendMessage();
        });
    });

    // Brand link to show schemes
    document.querySelector('.logo').addEventListener('click', (e) => {
        e.preventDefault();
        showSupportedSchemes();
    });

    // Modal
    closeModal.addEventListener('click', () => {
        sourcesModal.classList.remove('active');
    });
    sourcesModal.addEventListener('click', (e) => {
        if (e.target === sourcesModal) {
            sourcesModal.classList.remove('active');
        }
    });
}

function updatePlaceholder() {
    if (currentLanguage === 'te') {
        messageInput.placeholder = 'మీ ప్రశ్నను ఇక్కడ టైప్ చేయండి...';
    } else {
        messageInput.placeholder = 'Type your question here...';
    }
}

// Speech Recognition
function initializeSpeechRecognition() {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = true;
        recognition.lang = 'te-IN';

        recognition.onresult = (event) => {
            const transcript = Array.from(event.results)
                .map(result => result[0].transcript)
                .join('');
            messageInput.value = transcript;
        };

        recognition.onend = () => {
            isRecording = false;
            voiceBtn.classList.remove('recording');
            if (messageInput.value.trim()) {
                sendMessage();
            }
        };

        recognition.onerror = (event) => {
            console.error('Speech recognition error:', event.error);
            isRecording = false;
            voiceBtn.classList.remove('recording');
        };
    }
}

function toggleVoiceRecording() {
    if (!recognition) {
        alert('Speech recognition is not supported in your browser.');
        return;
    }

    if (isRecording) {
        recognition.stop();
        isRecording = false;
        voiceBtn.classList.remove('recording');
    } else {
        recognition.lang = currentLanguage === 'te' ? 'te-IN' : 'en-US';
        recognition.start();
        isRecording = true;
        voiceBtn.classList.add('recording');
    }
}

// Message Handling
async function sendMessage() {
    const question = messageInput.value.trim();
    if (!question) return;

    // Clear input
    messageInput.value = '';

    // Add user message
    addMessage(question, 'user');

    // Show loading
    const loadingId = showLoading();

    try {
        const response = await fetch(`${API_BASE}/api/query`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                question: question,
                language: currentLanguage
            })
        });

        if (!response.ok) {
            throw new Error('API request failed');
        }

        const data = await response.json();

        // Remove loading
        removeLoading(loadingId);

        // Add assistant message
        addAssistantMessage(data);

    } catch (error) {
        console.error('Error:', error);
        removeLoading(loadingId);
        addMessage(
            currentLanguage === 'te'
                ? 'క్షమించండి, ఏదో తప్పు జరిగింది. దయచేసి మళ్ళీ ప్రయత్నించండి.'
                : 'Sorry, something went wrong. Please try again.',
            'assistant',
            { error: true }
        );
    }
}

function addMessage(text, type, options = {}) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;

    const avatar = type === 'user' ? '👤' : '🤖';

    messageDiv.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-content">
            <div class="message-text">${formatText(text)}</div>
        </div>
    `;

    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
}

function addAssistantMessage(data) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message assistant';

    // Determine verification status
    const score = data.verification?.overall_score || 0;
    let badgeClass, badgeText;

    if (score >= 70) {
        badgeClass = 'verified';
        badgeText = '✓ Verified';
    } else if (score >= 40) {
        badgeClass = 'partial';
        badgeText = '⚠️ Partially Verified';
    } else {
        badgeClass = 'unverified';
        badgeText = '❌ Unverified';
    }

    messageDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div class="message-text">${formatText(data.answer)}</div>
            <div class="message-meta">
                <span class="verification-badge ${badgeClass}">${badgeText} (${score.toFixed(0)}%)</span>
                <button class="sources-btn" onclick="showSources(${JSON.stringify(data.sources).replace(/"/g, '&quot;')})">
                    📚 View Sources (${data.sources?.length || 0})
                </button>
                <span>${data.response_time_ms?.toFixed(0) || 0}ms</span>
            </div>
        </div>
    `;

    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
}

function formatText(text) {
    // Convert source citations to styled spans
    return text.replace(/\[Source (\d+)\]/g, '<span style="color: #818cf8; font-weight: 500;">[Source $1]</span>');
}

async function showSupportedSchemes() {
    try {
        const response = await fetch(`${API_BASE}/api/admin/stats`);
        const stats = await response.json();

        const schemes = [
            { name: "రైతు భరోసా (Rythu Bharosa)", icon: "🌾" },
            { name: "అమ్మ ఒడి (Amma Vodi)", icon: "👩‍👧" },
            { name: "పెన్షన్ కానుక (Pension Kanuka)", icon: "👴" },
            { name: "ఆరోగ్యశ్రీ (Aarogyasri)", icon: "🏥" }
        ];

        modalBody.innerHTML = `
            <div style="padding: 10px;">
                <p style="margin-bottom: 20px; color: var(--text-secondary);">
                    ప్రస్తుతం మా సిస్టమ్ కింది పథకాల గురించి సమాచారాన్ని కలిగి ఉంది:
                </p>
                <div style="display: flex; flex-direction: column; gap: 12px;">
                    ${schemes.map(s => `
                        <div style="background: var(--bg-input); padding: 15px; border-radius: 12px; display: flex; align-items: center; gap: 15px; border: 1px solid var(--border);">
                            <span style="font-size: 1.5rem;">${s.icon}</span>
                            <span style="font-weight: 600;">${s.name}</span>
                        </div>
                    `).join('')}
                </div>
                <div style="margin-top: 20px; padding: 10px; background: rgba(16, 185, 129, 0.1); border-radius: 8px; font-size: 0.9rem; color: var(--secondary); text-align: center;">
                    మొత్తం ${stats.total_documents} డాక్యుమెంట్ భాగాలు ఇండెక్స్ చేయబడ్డాయి.
                </div>
            </div>
        `;
        sourcesModal.querySelector('h3').textContent = "🛡️ మద్దతు ఉన్న పథకాలు (Supported Schemes)";
        sourcesModal.classList.add('active');
    } catch (error) {
        console.error('Error fetching scheme list:', error);
    }
}

async function loadDynamicSchemes() {
    const grid = document.getElementById('schemesGrid');
    if (!grid) return;

    try {
        const response = await fetch(`${API_BASE}/api/admin/list_schemes`);
        const schemes = await response.json();

        if (schemes.length === 0) {
            grid.innerHTML = '<p style="grid-column: 1/-1; color: var(--text-muted);">No schemes indexed yet. Use the Admin Dashboard to add data.</p>';
            return;
        }

        // Define friendly metadata for categories or specific IDs
        const metaMapping = {
            'vidya': { icon: '🎓', desc: 'విద్య మరియు ఫీజు రీయింబర్స్మెంట్' },
            'vasathi': { icon: '🏠', desc: 'వసతి మరియు భోజన ఖర్చులు' },
            'rythu': { icon: '🌾', desc: 'రైతు పెట్టుబడి సాయం' },
            'amma': { icon: '👩‍👧', desc: 'పిల్లలను బడికి పంపే తల్లులకు' },
            'pension': { icon: '👴', desc: 'వృద్ధాప్య మరియు సామాజిక పెన్షన్' },
            'aarogyasri': { icon: '🏥', desc: 'నగదు రహిత వైద్య సేవలు' },
            'cheyutha': { icon: '🤝', desc: 'మహిళా స్వయం శక్తి' },
            'asara': { icon: '💸', desc: 'పొదుపు సంఘాల రుణ మాఫీ' },
            'thodu': { icon: '🛒', desc: 'చిరు వ్యాపారులకు వడ్డీ లేని రుణం' },
            'netanna': { icon: '🧶', desc: 'నేత కార్మికులకు ఆర్థిక సాయం' },
            'matsyakara': { icon: '🚤', desc: 'మత్స్యకారుల భరోసా' },
            'ebc': { icon: '💎', desc: 'పేద అగ్రవర్ణ మహిళలకు సాయం' },
            'kapu': { icon: '🚩', desc: 'కాపు మహిళలకు ఆర్థిక సాయం' },
            'chedodu': { icon: '✂️', desc: 'రజక, నయీ బ్రాహ్మణ, దర్జీలకు' },
            'housing': { icon: '🏘️', desc: 'పేదలందరికీ సొంత ఇల్లు' },
            'kanti': { icon: '👁️', desc: 'ఉచిత కంటి పరీక్షలు మరియు చికిత్స' },
            'bima': { icon: '🛡️', desc: 'కుటుంబానికి భీమా రక్షణ' },
            'nadu': { icon: '🏗️', desc: 'పాఠశాలలు/ఆసుపత్రుల ఆధునీకరణ' },
            'poshana': { icon: '🥗', desc: 'స్త్రీలు మరియు పిల్లలకు పోషకాహారం' },
            'sunna': { icon: '0️⃣', desc: 'వడ్డీ లేని రుణాలు' },
            'kalyana': { icon: '💍', desc: 'ముస్లిం/బీసీ యువతుల వివాహ సాయం' },
            'shaadi': { icon: '👰', desc: 'మైనారిటీ యువతుల పెళ్లి కానుక' },
            'videshi': { icon: '✈️', desc: 'విదేశీ విద్య కోసం సాయం' }
        };

        grid.innerHTML = schemes.map((scheme, index) => {
            // Find a match in mapping by checking if ID contains the keyword
            const lowerId = scheme.id.toLowerCase();
            let meta = { icon: '📜', desc: 'అధికారిక సంక్షేమ పథకం', category: 'social' };

            for (const [key, value] of Object.entries(metaMapping)) {
                if (lowerId.includes(key)) {
                    meta = { ...value, category: key };
                    break;
                }
            }

            // Map keywords to specific CSS category classes for glows
            const catMap = {
                'rythu': 'agri',
                'vidya': 'edu', 'vasathi': 'edu',
                'aarogya': 'health', 'kanti': 'health', 'poshana': 'health',
                'amma': 'social', 'pension': 'social', 'cheyutha': 'social', 'asara': 'social'
            };
            const catClass = `cat-${catMap[meta.category] || 'social'}`;

            return `
                <div class="scheme-card ${catClass}" style="animation-delay: ${index * 0.05}s">
                    <div class="scheme-icon">${meta.icon}</div>
                    <h3 class="scheme-name">${scheme.name}</h3>
                    <p class="scheme-desc">${meta.desc}</p>
                </div>
            `;
        }).join('');

    } catch (error) {
        console.error('Error loading dynamic schemes:', error);
        grid.innerHTML = '<p style="grid-column: 1/-1; color: var(--danger);">Failed to load schemes.</p>';
    }
}

function showLoading() {
    const id = 'loading-' + Date.now();
    const loadingDiv = document.createElement('div');
    loadingDiv.id = id;
    loadingDiv.className = 'message assistant';
    loadingDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div class="loading-dots">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </div>
    `;
    messagesContainer.appendChild(loadingDiv);
    scrollToBottom();
    return id;
}

function removeLoading(id) {
    const loadingDiv = document.getElementById(id);
    if (loadingDiv) {
        loadingDiv.remove();
    }
}

function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// Sources Modal
window.showSources = function (sources) {
    if (!sources || sources.length === 0) {
        modalBody.innerHTML = '<p style="color: var(--text-muted);">No sources available.</p>';
    } else {
        modalBody.innerHTML = sources.map((source, index) => `
            <div class="source-item">
                <div class="source-header">
                    <span class="source-scheme">${source.scheme_name || `Source ${index + 1}`}</span>
                    <span class="source-confidence">${(source.confidence * 100).toFixed(0)}% match</span>
                </div>
                <p class="source-text">${source.text}</p>
            </div>
        `).join('');
    }
    sourcesModal.classList.add('active');
};
