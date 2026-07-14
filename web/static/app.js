/* ================================================================
   AI Story Chat — Frontend Application Logic
   ================================================================ */

(function () {
    "use strict";

    // ---------------------------------------------------------------
    // DOM Elements
    // ---------------------------------------------------------------
    const sidebar          = document.getElementById("sidebar");
    const btnSidebarToggle = document.getElementById("btn-sidebar-toggle");
    const btnNewChat       = document.getElementById("btn-new-chat");
    const btnThemeToggle   = document.getElementById("btn-theme-toggle");
    const btnSend          = document.getElementById("btn-send");
    const messageInput     = document.getElementById("message-input");
    const chatMessages     = document.getElementById("chat-messages");
    const chatTitle        = document.getElementById("chat-title");
    const conversationList = document.getElementById("conversation-list");
    const welcomeScreen    = document.getElementById("welcome-screen");
    const providerInfo     = document.getElementById("provider-info");
    const headerBadge      = document.getElementById("header-badge");
    const searchInput      = document.getElementById("search-input");

    const selectProvider   = document.getElementById("select-provider");
    const selectModel      = document.getElementById("select-model");
    const btnGenerateChapter = document.getElementById("btn-generate-chapter");

    // Story-related DOM Elements
    const selectStory      = document.getElementById("select-story");
    const btnCreateStory   = document.getElementById("btn-create-story");
    const btnDeleteStory   = document.getElementById("btn-delete-story");
    const createStoryModal = document.getElementById("create-story-modal");
    const btnModalClose    = document.getElementById("btn-modal-close");
    const btnModalCancel   = document.getElementById("btn-modal-cancel");
    const btnModalCreate   = document.getElementById("btn-modal-create");
    const inputStoryTitle  = document.getElementById("input-story-title");
    const inputStoryDesc   = document.getElementById("input-story-desc");
    const inputStoryGenre  = document.getElementById("input-story-genre");
    const welcomeSubtitle  = document.getElementById("welcome-subtitle");
    const storyCards       = document.getElementById("story-cards");

    // ---------------------------------------------------------------
    // State
    // ---------------------------------------------------------------
    let currentConversationId = null;
    let currentStoryId = null;
    let isLoading = false;
    let conversations = [];
    let stories = [];
    let providersConfig = {};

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
            providersConfig = await apiGet("/api/providers");

            selectProvider.innerHTML = Object.entries(providersConfig).map(([id, conf]) => {
                const configLabel = conf.configured ? "" : " (Chưa cấu hình)";
                const displayName = id === "google" ? "Google Gemini API" : "Vilao Gateway";
                return `<option value="${id}">${displayName}${configLabel}</option>`;
            }).join("");

            const savedProvider = localStorage.getItem("selected_provider");
            if (savedProvider && providersConfig[savedProvider]) {
                selectProvider.value = savedProvider;
            }

            updateModelDropdown();

            const savedModel = localStorage.getItem("selected_model");
            if (savedModel && selectModel.querySelector(`option[value="${savedModel}"]`)) {
                selectModel.value = savedModel;
            }

            updateStatusBadge();
        } catch (err) {
            providerInfo.querySelector(".provider-label").textContent = "Offline";
        }
    }

    function updateModelDropdown() {
        const providerId = selectProvider.value;
        const providerData = providersConfig[providerId];
        if (!providerData) return;

        selectModel.innerHTML = providerData.models.map(m => {
            return `<option value="${m}">${m}</option>`;
        }).join("");

        localStorage.setItem("selected_provider", providerId);
        localStorage.setItem("selected_model", selectModel.value);
        updateStatusBadge();
    }

    function updateStatusBadge() {
        const provider = selectProvider.value;
        const model = selectModel.value;
        const conf = providersConfig[provider];

        let label = `${provider === "google" ? "Google" : "Vilao"} · ${model}`;
        if (conf && !conf.configured) {
            label += " (⚠️ Chưa có Key)";
        }

        providerInfo.querySelector(".provider-label").textContent = label;
        headerBadge.querySelector(".badge-text").textContent = label;
    }

    // ---------------------------------------------------------------
    // Stories management
    // ---------------------------------------------------------------
    async function loadStories() {
        try {
            stories = await apiGet("/api/stories");
            renderStoryDropdown();
            renderStoryCards();

            // Restore last selected story
            const savedStory = localStorage.getItem("selected_story_id");
            if (savedStory && stories.some(s => s.story_id === savedStory)) {
                selectStory.value = savedStory;
                currentStoryId = savedStory;
            } else if (stories.length > 0) {
                // Fallback to first story
                selectStory.value = stories[0].story_id;
                currentStoryId = stories[0].story_id;
                localStorage.setItem("selected_story_id", currentStoryId);
            } else {
                selectStory.value = "";
                currentStoryId = null;
            }
        } catch (err) {
            showError("Không thể tải danh sách truyện: " + err.message);
        }
    }

    function renderStoryDropdown() {
        if (stories.length === 0) {
            selectStory.innerHTML = `<option value="">-- Chưa có truyện --</option>`;
            return;
        }
        selectStory.innerHTML = stories.map(s => {
            return `<option value="${s.story_id}">${escapeHtml(s.title)} (${s.story_id})</option>`;
        }).join("");
    }

    function renderStoryCards() {
        if (stories.length === 0) {
            storyCards.innerHTML = "";
            welcomeSubtitle.textContent = "Chưa có tác phẩm nào. Hãy bấm nút '+' bên trái hoặc tạo truyện mới dưới đây để bắt đầu.";
            return;
        }

        welcomeSubtitle.textContent = "Hãy chọn một tác phẩm dưới đây để tiếp tục hành trình viết truyện hoặc bắt đầu cuộc hội thoại mới.";
        
        storyCards.innerHTML = stories.map(s => {
            const isActive = s.story_id === currentStoryId;
            return `
                <div class="story-card ${isActive ? "active" : ""}" data-id="${s.story_id}" style="position: relative;">
                    <button class="story-delete-btn" data-id="${s.story_id}" title="Xóa tác phẩm" style="position: absolute; top: 12px; right: 12px; width: 26px; height: 26px; border-radius: var(--radius-sm); color: var(--text-muted); display: flex; align-items: center; justify-content: center; transition: all var(--transition-fast); z-index: 10;">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                            <polyline points="3 6 5 6 21 6"/>
                            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
                        </svg>
                    </button>
                    <div class="story-card-title" style="padding-right: 28px;">${escapeHtml(s.title)}</div>
                    <div class="story-card-desc">${escapeHtml(s.description || "Chưa có mô tả bối cảnh.")}</div>
                    <div class="story-card-meta">
                        <span>🏷️ ${escapeHtml(s.genre || "Chưa phân loại")}</span>
                        <span>📖 Chương ${s.current_chapter}</span>
                    </div>
                </div>
            `;
        }).join("");

        // Click handlers for cards
        storyCards.querySelectorAll(".story-card").forEach(card => {
            card.addEventListener("click", (e) => {
                if (e.target.closest(".story-delete-btn")) return;
                selectStory.value = card.dataset.id;
                handleStoryChange(card.dataset.id);
            });
        });

        // Click handlers for card delete buttons
        storyCards.querySelectorAll(".story-delete-btn").forEach(btn => {
            btn.addEventListener("click", (e) => {
                e.stopPropagation();
                deleteStory(btn.dataset.id);
            });
        });
    }

    function handleStoryChange(storyId) {
        currentStoryId = storyId || null;
        if (currentStoryId) {
            localStorage.setItem("selected_story_id", currentStoryId);
            btnDeleteStory.disabled = false;
            btnDeleteStory.style.opacity = "1";
            btnDeleteStory.style.pointerEvents = "auto";
        } else {
            localStorage.removeItem("selected_story_id");
            btnDeleteStory.disabled = true;
            btnDeleteStory.style.opacity = "0.5";
            btnDeleteStory.style.pointerEvents = "none";
        }
        
        // Restart chat on story change to align context
        startNewChat();
        
        // Re-render list
        renderStoryCards();
        loadConversations();
    }

    async function deleteStory(storyId) {
        if (!storyId) return;
        const story = stories.find(s => s.story_id === storyId);
        const title = story ? story.title : storyId;
        const confirmDelete = confirm(`Bạn có chắc chắn muốn xóa vĩnh viễn tác phẩm "${title}" cùng toàn bộ các chương truyện và hội thoại liên quan không? Hành động này không thể hoàn tác.`);
        if (!confirmDelete) return;

        try {
            await apiDelete(`/api/stories/${storyId}`);
            
            // If the deleted story was the active one, clear selection
            if (currentStoryId === storyId) {
                currentStoryId = null;
                localStorage.removeItem("selected_story_id");
            }
            
            await loadStories();
            handleStoryChange(currentStoryId);
        } catch (err) {
            alert("Lỗi khi xóa tác phẩm: " + err.message);
        }
    }

    async function handleCreateStory() {
        const title = inputStoryTitle.value.trim();
        const desc = inputStoryDesc.value.trim();
        const genre = inputStoryGenre.value.trim();

        if (!title) {
            alert("Vui lòng nhập tên truyện!");
            return;
        }

        try {
            const newStory = await apiPost("/api/stories", {
                title: title,
                description: desc,
                genre: genre
            });

            // Close modal & reset fields
            closeModal();
            
            // Reload stories
            await loadStories();

            // Select the newly created story
            selectStory.value = newStory.story_id;
            handleStoryChange(newStory.story_id);
        } catch (err) {
            alert("Lỗi tạo truyện: " + err.message);
        }
    }

    function openModal() {
        inputStoryTitle.value = "";
        inputStoryDesc.value = "";
        inputStoryGenre.value = "";
        createStoryModal.style.display = "flex";
        inputStoryTitle.focus();
    }

    function closeModal() {
        createStoryModal.style.display = "none";
    }

    // ---------------------------------------------------------------
    // Conversations sidebar
    // ---------------------------------------------------------------
    async function loadConversations() {
        try {
            // Load conversations filtered by current selected story
            const url = currentStoryId 
                ? `/api/conversations?story_id=${currentStoryId}` 
                : "/api/conversations";
            conversations = await apiGet(url);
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

        const provider = selectProvider.value;
        const model = selectModel.value;

        try {
            const data = await apiPost("/api/chat", {
                message: text,
                conversation_id: currentConversationId,
                provider: provider,
                model: model,
                story_id: currentStoryId
            });

            removeTypingIndicator();
            appendMessage("assistant", data.reply);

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
    // Generate chapter E2E orchestrator
    // ---------------------------------------------------------------
    async function generateChapter() {
        if (isLoading) return;

        if (!currentStoryId) {
            alert("Vui lòng chọn hoặc tạo một tác phẩm trước khi sinh chương mới!");
            return;
        }

        const instruction = messageInput.value.trim();
        isLoading = true;
        btnGenerateChapter.disabled = true;
        btnSend.disabled = true;
        messageInput.value = "";
        autoResizeInput();

        welcomeScreen.style.display = "none";
        
        if (instruction) {
            appendMessage("user", `[Chỉ thị viết chương mới] ${instruction}`);
        } else {
            appendMessage("user", `[Yêu cầu viết chương mới không kèm chỉ thị]`);
        }

        showTypingIndicator();

        const provider = selectProvider.value;
        const model = selectModel.value;

        const statusDiv = document.createElement("div");
        statusDiv.className = "message assistant";
        statusDiv.innerHTML = `
            <div class="message-avatar">⚙️</div>
            <div class="message-content">
                <div class="message-bubble" style="background: var(--bg-secondary); border: 1px dashed var(--border-strong); padding: 15px;">
                    🚀 <strong>Khởi động AI Story Engine:</strong><br>
                    • Đang đúc kết ý tưởng từ cuộc thảo luận gần đây...<br>
                    • Đang lên kế hoạch chi tiết cho chương mới...<br>
                    • Đang truy xuất ngữ cảnh lịch sử từ Vector Database...<br>
                    • Đang kết nối LLM viết chương bản nháp (Draft)...<br>
                    • Quá trình có thể mất 30-60 giây. Vui lòng đợi.
                </div>
            </div>
        `;
        chatMessages.appendChild(statusDiv);
        scrollToBottom();

        try {
            const data = await apiPost("/api/generate-chapter", {
                user_instruction: instruction,
                provider: provider,
                model: model,
                story_id: currentStoryId
            });

            removeTypingIndicator();
            statusDiv.remove();

            const resultDiv = document.createElement("div");
            resultDiv.className = "message assistant";
            
            let eventBadgeHtml = "";
            if (data.new_event_added) {
                eventBadgeHtml = `
                    <div style="margin-bottom: 12px; padding: 10px; background: rgba(52, 211, 153, 0.12); border: 1px solid var(--success); border-radius: var(--radius-sm); color: var(--success); font-size: 0.85rem;">
                        ✨ <strong>AI Cốt truyện đã tự động thêm Sự kiện mới:</strong> ${escapeHtml(data.new_event_name)}
                    </div>
                `;
            }

            let discussionBadgeHtml = "";
            if (data.discussion_used) {
                discussionBadgeHtml = `
                    <div style="margin-bottom: 12px; padding: 10px; background: rgba(124, 106, 239, 0.12); border: 1px solid var(--accent); border-radius: var(--radius-sm); color: var(--accent); font-size: 0.85rem;">
                        💡 <strong>AI đã tích hợp thành công ý tưởng từ cuộc thảo luận của bạn!</strong>
                    </div>
                `;
            }

            resultDiv.innerHTML = `
                <div class="message-avatar">📖</div>
                <div class="message-content" style="max-width: 85%;">
                    ${eventBadgeHtml}
                    ${discussionBadgeHtml}
                    <div class="message-bubble" style="background: var(--bg-secondary); border: 1px solid var(--border-strong); padding: 20px;">
                        <h3 style="margin-bottom: 15px; color: var(--accent); border-bottom: 2px solid var(--accent-soft); padding-bottom: 8px;">
                            ${escapeHtml(data.chapter_title)}
                        </h3>
                        <div style="font-size: 0.95rem; line-height: 1.7; white-space: pre-wrap; margin-bottom: 20px;">${escapeHtml(data.chapter_text)}</div>
                        <div style="margin-top: 15px; padding-top: 15px; border-top: 1px solid var(--border); font-size: 0.8rem; color: var(--text-secondary); display: flex; flex-wrap: wrap; gap: 15px;">
                            <div>🎯 <strong>Mục tiêu:</strong> ${escapeHtml(data.goal)}</div>
                            <div>🎭 <strong>Tone:</strong> ${escapeHtml(data.tone)}</div>
                            <div>🔚 <strong>Kết thúc:</strong> ${escapeHtml(data.ending)}</div>
                        </div>
                    </div>
                    <div style="margin-top: 8px; font-size: 0.8rem; color: var(--success); display: flex; align-items: center; gap: 6px;">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>
                        Đã lưu file Markdown và cập nhật trạng thái truyện thành công!
                    </div>
                </div>
            `;
            chatMessages.appendChild(resultDiv);
            scrollToBottom();

            if (!currentConversationId) {
                chatTitle.textContent = `Viết chương ${data.chapter_number}`;
            }
            
            // Reload stories and conversations to update program stats
            await loadStories();
            await loadConversations();
        } catch (err) {
            removeTypingIndicator();
            statusDiv.remove();
            showError("Sinh chương thất bại: " + err.message);
        } finally {
            isLoading = false;
            btnGenerateChapter.disabled = false;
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
        renderStoryCards();
        renderConversationList();
        messageInput.focus();
    }

    // ---------------------------------------------------------------
    // Utilities
    // ---------------------------------------------------------------
    function escapeHtml(str) {
        if (!str) return "";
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
    btnGenerateChapter.addEventListener("click", generateChapter);

    selectProvider.addEventListener("change", () => {
        updateModelDropdown();
    });

    selectModel.addEventListener("change", () => {
        localStorage.setItem("selected_model", selectModel.value);
        updateStatusBadge();
    });

    // Story Event Listeners
    selectStory.addEventListener("change", () => {
        handleStoryChange(selectStory.value);
    });

    btnDeleteStory.addEventListener("click", () => {
        deleteStory(currentStoryId);
    });

    btnCreateStory.addEventListener("click", openModal);
    btnModalClose.addEventListener("click", closeModal);
    btnModalCancel.addEventListener("click", closeModal);
    btnModalCreate.addEventListener("click", handleCreateStory);

    // Close modal on escape or overlay click
    createStoryModal.addEventListener("click", (e) => {
        if (e.target === createStoryModal) closeModal();
    });

    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && createStoryModal.style.display === "flex") {
            closeModal();
        }
    });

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
    loadStories().then(() => {
        loadConversations();
    });
    messageInput.focus();

})();
