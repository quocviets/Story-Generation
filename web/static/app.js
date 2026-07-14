/* ================================================================
   AI Story Chat — Frontend Application Logic
   ================================================================ */

(function () {
    "use strict";

    // ---------------------------------------------------------------
    // DOM Elements
    // ---------------------------------------------------------------
    const sidebar         = document.getElementById("sidebar");
    const btnSidebarToggle = document.getElementById("btn-sidebar-toggle");
    const btnNewChat      = document.getElementById("btn-new-chat");
    const btnThemeToggle  = document.getElementById("btn-theme-toggle");
    const btnSend         = document.getElementById("btn-send");
    const messageInput    = document.getElementById("message-input");
    const chatMessages    = document.getElementById("chat-messages");
    const chatTitle       = document.getElementById("chat-title");
    const conversationList = document.getElementById("conversation-list");
    const welcomeScreen   = document.getElementById("welcome-screen");
    const providerInfo    = document.getElementById("provider-info");
    const headerBadge     = document.getElementById("header-badge");
    const searchInput     = document.getElementById("search-input");

    // ---------------------------------------------------------------
    // State
    // ---------------------------------------------------------------
    let currentConversationId = null;
    let isLoading = false;
    let conversations = [];

    // ---------------------------------------------------------------
    // Theme
    // ---------------------------------------------------------------
    function initTheme() {
        const saved = localStorage.getItem("theme") || "dark";
        document.documentElement.setAttribute("data-theme", saved);
    }

    function toggleTheme() {
        const current = document.documentElement.getAttribute("data-theme");
        const next = current === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", next);
        localStorage.setItem("theme", next);
    }

    // ---------------------------------------------------------------
    // API helpers
    // ---------------------------------------------------------------
    async function apiGet(url) {
        const res = await fetch(url);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
    }

    async function apiPost(url, body) {
        const res = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
        });
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || `HTTP ${res.status}`);
        }
        return res.json();
    }

    async function apiDelete(url) {
        const res = await fetch(url, { method: "DELETE" });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
    }

    // ---------------------------------------------------------------
    // Settings / provider
    // ---------------------------------------------------------------
    async function loadSettings() {
        try {
            const settings = await apiGet("/api/settings");
            const label = settings.provider === "google"
                ? `Google · ${settings.model}`
                : `Vilao · ${settings.model}`;
            providerInfo.querySelector(".provider-label").textContent = label;
            headerBadge.querySelector(".badge-text").textContent = label;
        } catch {
            providerInfo.querySelector(".provider-label").textContent = "Offline";
        }
    }

    // ---------------------------------------------------------------
    // Conversations sidebar
    // ---------------------------------------------------------------
    async function loadConversations() {
        try {
            conversations = await apiGet("/api/conversations");
        } catch {
            conversations = [];
        }
        renderConversationList();
    }

    function renderConversationList(filter = "") {
        const filtered = filter
            ? conversations.filter(c => c.title.toLowerCase().includes(filter.toLowerCase()))
            : conversations;

        if (filtered.length === 0) {
            conversationList.innerHTML = `<div class="empty-state">${filter ? "Không tìm thấy" : "Chưa có hội thoại nào"}</div>`;
            return;
        }

        conversationList.innerHTML = filtered.map(c => {
            const isActive = c.id === currentConversationId;
            const date = c.created_at ? new Date(c.created_at).toLocaleDateString("vi-VN") : "";
            return `
                <div class="conv-item ${isActive ? "active" : ""}" data-id="${c.id}">
                    <div class="conv-icon">💬</div>
                    <div class="conv-info">
                        <div class="conv-title">${escapeHtml(c.title)}</div>
                        <div class="conv-meta">${date} · ${c.message_count || 0} tin nhắn</div>
                    </div>
                    <button class="conv-delete" data-id="${c.id}" title="Xóa">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                            <polyline points="3 6 5 6 21 6"/>
                            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
                        </svg>
                    </button>
                </div>
            `;
        }).join("");

        // Click handlers
        conversationList.querySelectorAll(".conv-item").forEach(el => {
            el.addEventListener("click", (e) => {
                if (e.target.closest(".conv-delete")) return;
                loadConversation(el.dataset.id);
            });
        });

        conversationList.querySelectorAll(".conv-delete").forEach(btn => {
            btn.addEventListener("click", (e) => {
                e.stopPropagation();
                deleteConversation(btn.dataset.id);
            });
        });
    }

    async function loadConversation(convId) {
        try {
            const data = await apiGet(`/api/conversations/${convId}`);
            currentConversationId = convId;
            chatTitle.textContent = data.title || "Chat";
            renderMessages(data.messages || []);
            renderConversationList();
        } catch (err) {
            showError("Không thể tải hội thoại: " + err.message);
        }
    }

    async function deleteConversation(convId) {
        try {
            await apiDelete(`/api/conversations/${convId}`);
            if (currentConversationId === convId) {
                startNewChat();
            }
            await loadConversations();
        } catch (err) {
            showError("Không thể xóa: " + err.message);
        }
    }

    // ---------------------------------------------------------------
    // Messages rendering
    // ---------------------------------------------------------------
    function renderMessages(messages) {
        welcomeScreen.style.display = "none";
        chatMessages.innerHTML = "";
        messages.forEach(msg => appendMessage(msg.role, msg.content, msg.timestamp, false));
        scrollToBottom();
    }

    function appendMessage(role, content, timestamp, animate = true) {
        welcomeScreen.style.display = "none";

        const div = document.createElement("div");
        div.className = `message ${role}`;
        if (!animate) div.style.animation = "none";

        const avatarText = role === "user" ? "You" : "AI";
        const timeStr = timestamp ? formatTime(timestamp) : formatTime(new Date().toISOString());

        div.innerHTML = `
            <div class="message-avatar">${avatarText}</div>
            <div class="message-content">
                <div class="message-bubble">${escapeHtml(content)}</div>
                <div class="message-time">${timeStr}</div>
            </div>
        `;

        chatMessages.appendChild(div);
        scrollToBottom();
    }

    function showTypingIndicator() {
        const div = document.createElement("div");
        div.className = "message assistant";
        div.id = "typing-indicator";
        div.innerHTML = `
            <div class="message-avatar">AI</div>
            <div class="message-content">
                <div class="message-bubble">
                    <div class="typing-indicator">
                        <span></span><span></span><span></span>
                    </div>
                </div>
            </div>
        `;
        chatMessages.appendChild(div);
        scrollToBottom();
    }

    function removeTypingIndicator() {
        const el = document.getElementById("typing-indicator");
        if (el) el.remove();
    }

    function showError(msg) {
        const div = document.createElement("div");
        div.className = "message assistant";
        div.innerHTML = `
            <div class="message-avatar">⚠️</div>
            <div class="message-content">
                <div class="message-bubble" style="border-color: var(--danger); color: var(--danger);">${escapeHtml(msg)}</div>
            </div>
        `;
        chatMessages.appendChild(div);
        scrollToBottom();
    }

    // ---------------------------------------------------------------
    // Send message
    // ---------------------------------------------------------------
    async function sendMessage() {
        const text = messageInput.value.trim();
        if (!text || isLoading) return;

        isLoading = true;
        btnSend.disabled = true;
        messageInput.value = "";
        autoResizeInput();

        appendMessage("user", text);
        showTypingIndicator();

        try {
            const data = await apiPost("/api/chat", {
                message: text,
                conversation_id: currentConversationId,
            });

            removeTypingIndicator();
            appendMessage("assistant", data.reply);

            // Update conversation tracking
            if (!currentConversationId) {
                currentConversationId = data.conversation_id;
                chatTitle.textContent = text.substring(0, 60);
            }

            await loadConversations();
        } catch (err) {
            removeTypingIndicator();
            showError("Lỗi: " + err.message);
        } finally {
            isLoading = false;
            updateSendButton();
        }
    }

    // ---------------------------------------------------------------
    // New chat
    // ---------------------------------------------------------------
    function startNewChat() {
        currentConversationId = null;
        chatTitle.textContent = "New Chat";
        chatMessages.innerHTML = "";
        welcomeScreen.style.display = "flex";
        chatMessages.appendChild(welcomeScreen);
        renderConversationList();
        messageInput.focus();
    }

    // ---------------------------------------------------------------
    // Utilities
    // ---------------------------------------------------------------
    function escapeHtml(str) {
        const div = document.createElement("div");
        div.textContent = str;
        return div.innerHTML;
    }

    function formatTime(isoStr) {
        try {
            const d = new Date(isoStr);
            return d.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
        } catch {
            return "";
        }
    }

    function scrollToBottom() {
        requestAnimationFrame(() => {
            chatMessages.scrollTop = chatMessages.scrollHeight;
        });
    }

    function autoResizeInput() {
        messageInput.style.height = "auto";
        messageInput.style.height = Math.min(messageInput.scrollHeight, 160) + "px";
    }

    function updateSendButton() {
        btnSend.disabled = !messageInput.value.trim() || isLoading;
    }

    // ---------------------------------------------------------------
    // Event listeners
    // ---------------------------------------------------------------
    btnThemeToggle.addEventListener("click", toggleTheme);
    btnNewChat.addEventListener("click", startNewChat);
    btnSidebarToggle.addEventListener("click", () => sidebar.classList.toggle("collapsed"));

    btnSend.addEventListener("click", sendMessage);

    messageInput.addEventListener("input", () => {
        autoResizeInput();
        updateSendButton();
    });

    messageInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    searchInput.addEventListener("input", () => {
        renderConversationList(searchInput.value);
    });

    // Suggestion chips
    document.querySelectorAll(".suggestion-chip").forEach(chip => {
        chip.addEventListener("click", () => {
            messageInput.value = chip.dataset.prompt;
            autoResizeInput();
            updateSendButton();
            sendMessage();
        });
    });

    // ---------------------------------------------------------------
    // Init
    // ---------------------------------------------------------------
    initTheme();
    loadSettings();
    loadConversations();
    messageInput.focus();

})();
