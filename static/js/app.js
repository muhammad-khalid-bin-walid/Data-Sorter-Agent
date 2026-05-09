const API = "/api";
let sessionId = null;
let dataLoaded = false;
let clarificationsDone = false;
let clarificationStep = 0;
let isRecording = false;

let elements = {};

function initElements() {
    elements = {
        sidebar: document.getElementById("sidebar"),
        menuToggle: document.getElementById("menu-toggle"),
        uploadZone: document.getElementById("upload-zone"),
        fileInput: document.getElementById("file-input"),
        fileInfo: document.getElementById("file-info"),
        loadedFilename: document.getElementById("loaded-filename"),
        rowCount: document.getElementById("row-count"),
        colCount: document.getElementById("col-count"),
        operations: document.getElementById("operations"),
        statusIndicator: document.getElementById("status-indicator"),
        welcomeScreen: document.getElementById("welcome-screen"),
        messages: document.getElementById("messages"),
        chatArea: document.getElementById("chat-area"),
        chatInputArea: document.getElementById("chat-input-area"),
        chatInput: document.getElementById("chat-input"),
        sendBtn: document.getElementById("send-btn"),
        voiceBtn: document.getElementById("voice-btn"),
        voiceHint: document.getElementById("voice-hint"),
        resetBtn: document.getElementById("reset-btn"),
        modalOverlay: document.getElementById("modal-overlay"),
        modalTitle: document.getElementById("modal-title"),
        modalBody: document.getElementById("modal-body"),
        modalFooter: document.getElementById("modal-footer"),
        modalClose: document.getElementById("modal-close"),
        exportBtn: document.getElementById("export-btn"),
        opBtns: document.querySelectorAll(".op-btn"),
    };
}

function escapeHtml(text) {
    if (text === null || text === undefined) return "";
    const str = String(text);
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

async function init() {
    initElements();
    const res = await fetch(`${API}/session/new`, { method: "POST" });
    const data = await res.json();
    sessionId = data.session_id;

    elements.menuToggle.addEventListener("click", () => {
        elements.sidebar.classList.toggle("open");
    });

    elements.uploadZone.addEventListener("click", () => {
        elements.fileInput.click();
    });

    elements.uploadZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        elements.uploadZone.classList.add("dragover");
    });

    elements.uploadZone.addEventListener("dragleave", () => {
        elements.uploadZone.classList.remove("dragover");
    });

    elements.uploadZone.addEventListener("drop", (e) => {
        e.preventDefault();
        elements.uploadZone.classList.remove("dragover");
        if (e.dataTransfer.files.length) {
            handleFileUpload(e.dataTransfer.files[0]);
        }
    });

    elements.fileInput.addEventListener("change", () => {
        if (elements.fileInput.files.length) {
            handleFileUpload(elements.fileInput.files[0]);
        }
    });

    elements.sendBtn.addEventListener("click", sendMessage);
    elements.chatInput.addEventListener("keypress", (e) => {
        if (e.key === "Enter") sendMessage();
    });

    elements.voiceBtn.addEventListener("click", toggleVoice);

    elements.modalClose.addEventListener("click", closeModal);
    elements.modalOverlay.addEventListener("click", (e) => {
        if (e.target === elements.modalOverlay) closeModal();
    });

    elements.resetBtn.addEventListener("click", resetSession);

    elements.opBtns.forEach((btn) => {
        btn.addEventListener("click", () => {
            const op = btn.dataset.op;
            if (btn.disabled) return;
            handleOperation(op);
        });
    });

    setupVoiceRecognition();
}

async function handleFileUpload(file) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("session_id", sessionId);

    addMessage("system", `Uploading ${file.name}...`);

    try {
        const res = await fetch(`${API}/upload`, { method: "POST", body: formData });
        const data = await res.json();

        if (data.error) {
            addMessage("system", data.error);
            return;
        }

        elements.loadedFilename.textContent = data.filename;
        elements.rowCount.textContent = data.rows;
        elements.colCount.textContent = data.columns;
        elements.fileInfo.style.display = "block";
        elements.operations.style.display = "block";
        elements.chatInputArea.style.display = "block";
        elements.welcomeScreen.style.display = "none";
        elements.statusIndicator.classList.add("ready");
        elements.statusIndicator.querySelector(".status-text").textContent = "Ready";

        dataLoaded = true;
        clarificationsDone = false;
        clarificationStep = 0;

        addMessage("assistant", `File loaded: **${data.filename}**\nRows: ${data.rows} | Columns: ${data.columns}`);
        addMessage("assistant", "Before we proceed, I need to ask three clarifying questions.");
        showClarificationQuestion();
    } catch (err) {
        addMessage("system", "Upload failed. Please try again.");
    }
}

function showClarificationQuestion() {
    const questions = [
        { label: "Output Format & Timeframe", placeholder: "e.g., PDF report by end of day, XLSX file within 2 hours" },
        { label: "Business Purpose", placeholder: "e.g., Identify top-performing products for quarterly review" },
        { label: "Sorting Rules", placeholder: "e.g., Sort by Revenue (descending), then by Date (ascending)" },
    ];

    const q = questions[clarificationStep];
    addMessage("assistant", `**Question ${clarificationStep + 1} of 3:** ${q.label}\n\nPlease provide your answer:`);

    const msg = elements.messages.lastElementChild;
    const inputWrap = document.createElement("div");
    inputWrap.className = "clarification-input";
    inputWrap.innerHTML = `
        <input type="text" placeholder="${q.placeholder}" class="clarify-field">
        <button class="btn btn-primary btn-sm" style="margin-top: 8px;">Submit Answer</button>
    `;
    msg.querySelector(".message-content").after(inputWrap);

    const input = inputWrap.querySelector(".clarify-field");
    const submitBtn = inputWrap.querySelector("button");

    input.focus();
    submitBtn.addEventListener("click", async () => {
        const answer = input.value.trim();
        if (!answer) return;

        try {
            const res = await fetch(`${API}/clarify`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ session_id: sessionId, answer }),
            });
            const data = await res.json();

            if (data.error) {
                addMessage("system", data.error);
                return;
            }

            clarificationStep = data.step;
            clarificationsDone = data.done;
            inputWrap.remove();

            addMessage("user", answer);

            if (clarificationsDone) {
                addMessage("assistant", "All clarifications received. You can now use the sidebar buttons or type your request below.");
                enableOperations();
            } else {
                showClarificationQuestion();
            }
        } catch (err) {
            addMessage("system", "Failed to submit answer. Please try again.");
        }
    });
}

function enableOperations() {
    elements.exportBtn.disabled = false;
}

async function handleOperation(op) {
    if (!dataLoaded) return;

    switch (op) {
        case "sort": openSortModal(); break;
        case "search": openSearchModal(); break;
        case "filter": openFilterModal(); break;
        case "schema": fetchSchema(); break;
        case "sample": fetchSample(); break;
        case "export": exportData(); break;
    }
}

async function sendMessage() {
    const text = elements.chatInput.value.trim();
    if (!text) return;

    elements.chatInput.value = "";
    addMessage("user", text);

    if (!dataLoaded) {
        addMessage("system", "Please upload a file first using the sidebar.");
        return;
    }

    if (!clarificationsDone) {
        addMessage("system", "Please answer the clarifying questions before proceeding.");
        return;
    }

    addMessage("loading", "");

    try {
        const res = await fetch(`${API}/chat`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                session_id: sessionId,
                message: text,
                clarifications_done: clarificationsDone,
            }),
        });
        const data = await res.json();

        removeLoading();

        if (data.error) {
            addMessage("system", data.error);
            return;
        }

        if (data.response) {
            addMessage("assistant", data.response);
        }

        if (data.type === "invalid") {
            return;
        }

        if (data.data) {
            renderTable({ data: data.data, columns: data.columns, count: data.count });
            elements.exportBtn.disabled = false;
        }

        if (data.type === "schema") {
            let schemaText = `**Schema:** ${data.row_count} rows, ${data.columns.length} columns\n\n`;
            for (const [col, info] of Object.entries(data.schema)) {
                schemaText += `• **${col}** - ${info.dtype} | ${info.non_null} values | ${info.unique_count} unique\n`;
            }
            addMessage("assistant", schemaText);
        }

        if (data.type === "export") {
            exportData();
        }
    } catch (err) {
        removeLoading();
        addMessage("system", "Failed to process request. Please try again.");
    }
}

async function openSortModal() {
    const res = await fetch(`${API}/schema`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId }),
    });
    const schema = await res.json();

    openModal("Sort Data", `
        <div class="form-group">
            <label>Columns to sort by (select multiple)</label>
            <select id="sort-columns" multiple style="height: 120px;">
                ${schema.columns.map((c) => `<option value="${c}">${c}</option>`).join("")}
            </select>
        </div>
        <div class="form-group">
            <label>Order</label>
            <select id="sort-order">
                <option value="asc">Ascending</option>
                <option value="desc">Descending</option>
            </select>
        </div>
    `, `
        <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
        <button class="btn btn-primary" id="sort-submit">Sort</button>
    `);

    document.getElementById("sort-submit").addEventListener("click", async () => {
        const cols = Array.from(document.getElementById("sort-columns").selectedOptions).map((o) => o.value);
        const asc = document.getElementById("sort-order").value === "asc";

        if (!cols.length) {
            alert("Select at least one column");
            return;
        }

        closeModal();
        addMessage("user", `Sort by: ${cols.join(", ")} (${asc ? "ASC" : "DESC"})`);
        addMessage("loading", "");

        const res = await fetch(`${API}/sort`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: sessionId, columns: cols, ascending: asc }),
        });
        const data = await res.json();

        removeLoading();
        if (data.error) {
            addMessage("system", data.error);
        } else {
            addMessage("assistant", `Sorted **${data.count}** rows by ${cols.join(", ")} (${asc ? "ASC" : "DESC"})`);
            renderTable(data);
            elements.exportBtn.disabled = false;
        }
    });
}

async function openSearchModal() {
    const res = await fetch(`${API}/schema`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId }),
    });
    const schema = await res.json();

    openModal("Search Data", `
        <div class="form-row">
            <div class="form-group">
                <label>Column</label>
                <select id="search-column">${schema.columns.map((c) => `<option value="${c}">${c}</option>`).join("")}</select>
            </div>
            <div class="form-group">
                <label>Search Type</label>
                <select id="search-type">
                    <option value="contains">Contains</option>
                    <option value="exact">Exact Match</option>
                    <option value="regex">Regex</option>
                    <option value="range">Range</option>
                </select>
            </div>
        </div>
        <div class="form-group" id="search-value-group">
            <label>Search Value</label>
            <input type="text" id="search-value" placeholder="Enter search term">
        </div>
        <div class="form-row" id="search-range-group" style="display: none;">
            <div class="form-group">
                <label>Min Value</label>
                <input type="number" id="search-min" placeholder="Min">
            </div>
            <div class="form-group">
                <label>Max Value</label>
                <input type="number" id="search-max" placeholder="Max">
            </div>
        </div>
    `, `
        <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
        <button class="btn btn-primary" id="search-submit">Search</button>
    `);

    document.getElementById("search-type").addEventListener("change", (e) => {
        document.getElementById("search-value-group").style.display = e.target.value === "range" ? "none" : "block";
        document.getElementById("search-range-group").style.display = e.target.value === "range" ? "flex" : "none";
    });

    document.getElementById("search-submit").addEventListener("click", async () => {
        const column = document.getElementById("search-column").value;
        const type = document.getElementById("search-type").value;
        const value = document.getElementById("search-value").value;
        const minVal = document.getElementById("search-min").value;
        const maxVal = document.getElementById("search-max").value;

        closeModal();
        addMessage("user", `Search ${column} (${type})`);
        addMessage("loading", "");

        const res = await fetch(`${API}/search`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: sessionId, column, type, value, min_val: minVal, max_val: maxVal }),
        });
        const data = await res.json();

        removeLoading();
        if (data.error) {
            addMessage("system", data.error);
        } else {
            addMessage("assistant", `Found **${data.count}** matching records`);
            renderTable(data);
            elements.exportBtn.disabled = false;
        }
    });
}

async function openFilterModal() {
    const res = await fetch(`${API}/schema`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId }),
    });
    const schema = await res.json();

    openModal("Filter Data", `
        <div class="form-row">
            <div class="form-group">
                <label>Column</label>
                <select id="filter-column">${schema.columns.map((c) => `<option value="${c}">${c}</option>`).join("")}</select>
            </div>
            <div class="form-group">
                <label>Operator</label>
                <select id="filter-op">
                    <option value="==">Equals</option>
                    <option value="!=">Not Equals</option>
                    <option value=">">Greater Than</option>
                    <option value="<">Less Than</option>
                    <option value=">=">Greater or Equal</option>
                    <option value="<=">Less or Equal</option>
                    <option value="contains">Contains</option>
                </select>
            </div>
            <div class="form-group">
                <label>Value</label>
                <input type="text" id="filter-val" placeholder="Value">
            </div>
        </div>
        <button class="btn btn-secondary btn-sm" id="add-condition">+ Add Condition</button>
        <div class="conditions-list" id="conditions-list"></div>
    `, `
        <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
        <button class="btn btn-primary" id="filter-submit">Apply Filter</button>
    `);

    let conditions = [];

    document.getElementById("add-condition").addEventListener("click", () => {
        const col = document.getElementById("filter-column").value;
        const op = document.getElementById("filter-op").value;
        const val = document.getElementById("filter-val").value;

        if (!val) return;

        let parsedVal = val;
        if (!isNaN(val) && val.trim() !== "" && !isNaN(parseFloat(val))) {
            parsedVal = parseFloat(val);
        }

        conditions.push({ column: col, operator: op, value: parsedVal });
        renderConditions(conditions);
        document.getElementById("filter-val").value = "";
    });

    function renderConditions(conds) {
        const list = document.getElementById("conditions-list");
        list.innerHTML = conds.map((c, i) => `
            <div class="condition-item">
                <span><code>${c.column}</code> ${c.operator} <code>${JSON.stringify(c.value)}</code></span>
                <button class="remove-btn" data-idx="${i}">Remove</button>
            </div>
        `).join("");

        list.querySelectorAll(".remove-btn").forEach((btn) => {
            btn.addEventListener("click", () => {
                conditions.splice(parseInt(btn.dataset.idx), 1);
                renderConditions(conditions);
            });
        });
    }

    document.getElementById("filter-submit").addEventListener("click", async () => {
        if (!conditions.length) {
            alert("Add at least one condition");
            return;
        }

        closeModal();
        addMessage("user", `Filter with ${conditions.length} condition(s)`);
        addMessage("loading", "");

        const res = await fetch(`${API}/filter`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: sessionId, conditions }),
        });
        const data = await res.json();

        removeLoading();
        if (data.error) {
            addMessage("system", data.error);
        } else {
            addMessage("assistant", `Filter applied. Results: **${data.count}** rows`);
            renderTable(data);
            elements.exportBtn.disabled = false;
        }
    });
}

async function fetchSchema() {
    const res = await fetch(`${API}/schema`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId }),
    });
    const data = await res.json();

    if (data.error) {
        addMessage("system", data.error);
        return;
    }

    addMessage("user", "Show data schema");
    let schemaText = `**Schema:** ${data.row_count} rows, ${data.columns.length} columns\n\n`;
    for (const [col, info] of Object.entries(data.schema)) {
        schemaText += `• **${col}** - ${info.dtype} | ${info.non_null} values | ${info.unique_count} unique\n`;
    }
    addMessage("assistant", schemaText);
}

async function fetchSample() {
    const res = await fetch(`${API}/sample`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, n: 10 }),
    });
    const data = await res.json();

    if (data.error) {
        addMessage("system", data.error);
        return;
    }

    addMessage("user", "Show sample (10 rows)");
    addMessage("assistant", `First 10 rows of **${data.count}** total rows:`);
    renderTable(data);
}

async function exportData() {
    let selectedFormat = "csv";

    openModal("Export Results", `
        <p style="color: #94A3B8; margin-bottom: 16px;">Choose a format to download the current results:</p>
        <div class="export-options">
            <label class="export-option selected" data-format="csv">
                <input type="radio" name="export-fmt" value="csv" checked hidden>
                <span class="export-icon">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/></svg>
                </span>
                <span class="export-label">CSV</span>
                <span class="export-desc">Comma-separated values</span>
            </label>
            <label class="export-option" data-format="xlsx">
                <input type="radio" name="export-fmt" value="xlsx" hidden>
                <span class="export-icon">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="2" y="2" width="20" height="20" rx="3"/><path d="M8 7l4 5-4 5M16 7l-4 5 4 5"/></svg>
                </span>
                <span class="export-label">Excel (XLSX)</span>
                <span class="export-desc">Microsoft Excel workbook</span>
            </label>
            <label class="export-option" data-format="json">
                <input type="radio" name="export-fmt" value="json" hidden>
                <span class="export-icon">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6M16 13H8M16 17H8"/><path d="M10 9H8"/></svg>
                </span>
                <span class="export-label">JSON</span>
                <span class="export-desc">JavaScript Object Notation</span>
            </label>
        </div>
    `, `
        <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
        <button class="btn btn-primary" id="export-confirm-btn">Download</button>
    `);

    document.querySelectorAll(".export-option").forEach(el => {
        el.addEventListener("click", () => {
            document.querySelectorAll(".export-option").forEach(o => o.classList.remove("selected"));
            el.classList.add("selected");
            selectedFormat = el.dataset.format;
        });
    });

    document.getElementById("export-confirm-btn").addEventListener("click", async () => {
        closeModal();
        addMessage("user", `Export results as ${selectedFormat.toUpperCase()}`);
        addMessage("loading", "");

        try {
            const res = await fetch(`${API}/export`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ session_id: sessionId, format: selectedFormat }),
            });

            removeLoading();

            if (!res.ok) {
                let errMsg = "Export failed";
                try { const d = await res.json(); errMsg = d.error || errMsg; } catch {}
                addMessage("system", errMsg);
                return;
            }

            const blob = await res.blob();
            const url = URL.createObjectURL(blob);
            const a = document.createElement("a");
            const cd = res.headers.get("content-disposition");
            a.download = cd ? cd.split("filename=")[1]?.replace(/"/g, "").trim() : `datasorter_export.${selectedFormat}`;
            a.href = url;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);

            addMessage("assistant", `Exported as **${selectedFormat.toUpperCase()}** — file downloaded.`);
        } catch (err) {
            removeLoading();
            addMessage("system", "Export failed. Please try again.");
        }
    });
}

function renderTable(data) {
    const msg = document.createElement("div");
    msg.className = "message assistant";
    const rows = data.data.slice(0, 100).map((row) => `<tr>${data.columns.map((c) => `<td title="${escapeHtml(row[c])}">${escapeHtml(row[c])}</td>`).join("")}</tr>`).join("");
    msg.innerHTML = `
        <div class="data-table-container">
            <div class="data-table-header">
                <span>${data.count} records</span>
            </div>
            <div class="data-table-wrapper">
                <table class="data-table">
                    <thead><tr>${data.columns.map((c) => `<th>${escapeHtml(c)}</th>`).join("")}</tr></thead>
                    <tbody>${rows}</tbody>
                </table>
            </div>
            ${data.data.length > 100 ? `<div class="data-table-header">... ${data.data.length - 100} additional rows omitted</div>` : ""}
        </div>
    `;
    elements.messages.appendChild(msg);
    scrollToBottom();
}

function addMessage(role, content) {
    const div = document.createElement("div");
    div.className = `message ${role}`;

    const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

    if (role === "loading") {
        div.id = "loading-msg";
        div.innerHTML = `
            <div class="message-content">
                <div class="loading"><span></span><span></span><span></span></div>
            </div>
        `;
    } else {
        div.innerHTML = `
            <div class="message-content">${formatContent(content)}</div>
            <div class="message-time">${time}</div>
        `;
    }

    elements.messages.appendChild(div);
    scrollToBottom();
}

function removeLoading() {
    const el = document.getElementById("loading-msg");
    if (el) el.remove();
}

function formatContent(text) {
    return text
        .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
        .replace(/\*(.*?)\*/g, "<em>$1</em>")
        .replace(/`(.*?)`/g, "<code>$1</code>")
        .replace(/\n/g, "<br>");
}

function scrollToBottom() {
    elements.chatArea.scrollTop = elements.chatArea.scrollHeight;
}

function openModal(title, bodyHTML, footerHTML) {
    elements.modalTitle.textContent = title;
    elements.modalBody.innerHTML = bodyHTML;
    elements.modalFooter.innerHTML = footerHTML;
    elements.modalOverlay.style.display = "flex";
}

function closeModal() {
    elements.modalOverlay.style.display = "none";
}

function resetSession() {
    if (!confirm("Start a new session? All loaded data will be cleared.")) return;
    window.location.reload();
}

function setupVoiceRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        elements.voiceBtn.style.display = "none";
        elements.voiceHint.textContent = "Voice input not supported in this browser";
        return;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        elements.chatInput.value = transcript;
        stopRecording();
    };

    recognition.onerror = () => {
        stopRecording();
        addMessage("system", "Voice transcription unclear. Please restate query.");
    };

    recognition.onend = () => {
        stopRecording();
    };

    window.startRecognition = () => {
        recognition.start();
        isRecording = true;
        elements.voiceBtn.classList.add("recording");
        elements.voiceHint.textContent = "Listening... Speak now";
    };

    window.stopRecognition = () => {
        recognition.stop();
        stopRecording();
    };
}

function toggleVoice() {
    if (isRecording) {
        window.stopRecognition();
    } else {
        window.startRecognition();
    }
}

function stopRecording() {
    isRecording = false;
    elements.voiceBtn.classList.remove("recording");
    elements.voiceHint.textContent = "";
}

document.addEventListener("DOMContentLoaded", init);
