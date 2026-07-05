/**
 * chatbot.js
 * ----------
 * Powers the chatbot UI: sending/receiving messages, PDF uploads with
 * progress, sidebar document + history lists, knowledge-base search,
 * markdown rendering, copy-to-clipboard, toasts, dark/light mode, and
 * clear/export actions.
 */

const els = {
  sidebar: document.getElementById("sidebar"),
  sidebarOverlay: document.getElementById("sidebarOverlay"),
  menuToggle: document.getElementById("menuToggle"),
  sidebarClose: document.getElementById("sidebarClose"),

  uploadZone: document.getElementById("uploadZone"),
  pdfInput: document.getElementById("pdfInput"),
  uploadProgress: document.getElementById("uploadProgress"),
  uploadProgressBar: document.getElementById("uploadProgressBar"),
  docList: document.getElementById("docList"),
  docEmpty: document.getElementById("docEmpty"),

  kbSearchInput: document.getElementById("kbSearchInput"),
  kbResults: document.getElementById("kbResults"),

  historyList: document.getElementById("historyList"),

  chatWindow: document.getElementById("chatWindow"),
  chatEmpty: document.getElementById("chatEmpty"),
  chatTextarea: document.getElementById("chatTextarea"),
  sendBtn: document.getElementById("sendBtn"),
  attachBtn: document.getElementById("attachBtn"),

  darkModeToggle: document.getElementById("darkModeToggle"),
  downloadChatBtn: document.getElementById("downloadChatBtn"),
  clearChatBtn: document.getElementById("clearChatBtn"),

  toastStack: document.getElementById("toastStack"),
  msgTemplate: document.getElementById("msgTemplate"),
};

let isGenerating = false;

document.addEventListener("DOMContentLoaded", () => {
  initSidebarToggle();
  initUpload();
  initComposer();
  initKbSearch();
  initSettingsActions();
  loadDocuments();
  loadHistory();
});

/* ======================================================================
   Sidebar (mobile)
   ====================================================================== */
function initSidebarToggle() {
  const open = () => {
    els.sidebar.classList.add("open");
    els.sidebarOverlay.classList.add("active");
  };
  const close = () => {
    els.sidebar.classList.remove("open");
    els.sidebarOverlay.classList.remove("active");
  };
  els.menuToggle?.addEventListener("click", open);
  els.sidebarClose?.addEventListener("click", close);
  els.sidebarOverlay?.addEventListener("click", close);
}

/* ======================================================================
   Toast notifications
   ====================================================================== */
function showToast(message, type = "info") {
  const icons = { success: "fa-circle-check", error: "fa-circle-exclamation", info: "fa-circle-info" };
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.innerHTML = `<i class="fa-solid ${icons[type]}"></i><span>${escapeHtml(message)}</span>`;
  els.toastStack.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(20px)";
    toast.style.transition = "opacity 0.3s, transform 0.3s";
    setTimeout(() => toast.remove(), 300);
  }, 3800);
}

/* ======================================================================
   PDF Upload (click + drag & drop) with progress bar
   ====================================================================== */
function initUpload() {
  els.uploadZone.addEventListener("click", (e) => {
    // label already triggers the input via `for`, prevent double-trigger on drag events only
  });

  els.pdfInput.addEventListener("change", () => {
    if (els.pdfInput.files.length) {
      uploadFile(els.pdfInput.files[0]);
      els.pdfInput.value = "";
    }
  });

  els.attachBtn.addEventListener("click", () => els.pdfInput.click());

  ["dragenter", "dragover"].forEach((evt) =>
    els.uploadZone.addEventListener(evt, (e) => {
      e.preventDefault();
      els.uploadZone.classList.add("dragover");
    })
  );
  ["dragleave", "drop"].forEach((evt) =>
    els.uploadZone.addEventListener(evt, (e) => {
      e.preventDefault();
      els.uploadZone.classList.remove("dragover");
    })
  );
  els.uploadZone.addEventListener("drop", (e) => {
    const file = e.dataTransfer.files[0];
    if (file) uploadFile(file);
  });
}

function uploadFile(file) {
  if (file.type !== "application/pdf") {
    showToast("Only PDF files are supported.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("file", file);

  els.uploadProgress.classList.add("active");
  els.uploadProgressBar.style.width = "8%";

  const xhr = new XMLHttpRequest();
  xhr.open("POST", "/api/upload");

  xhr.upload.onprogress = (e) => {
    if (e.lengthComputable) {
      const pct = Math.max(10, Math.round((e.loaded / e.total) * 90));
      els.uploadProgressBar.style.width = `${pct}%`;
    }
  };

  xhr.onload = () => {
    els.uploadProgressBar.style.width = "100%";
    setTimeout(() => {
      els.uploadProgress.classList.remove("active");
      els.uploadProgressBar.style.width = "0%";
    }, 500);

    try {
      const data = JSON.parse(xhr.responseText);
      if (data.success) {
        showToast(`${file.name} indexed successfully.`, "success");
        renderDocList(data.sources);
      } else {
        showToast(data.error || "Upload failed.", "error");
      }
    } catch {
      showToast("Unexpected server response during upload.", "error");
    }
  };

  xhr.onerror = () => {
    els.uploadProgress.classList.remove("active");
    showToast("Network error during upload.", "error");
  };

  xhr.send(formData);
}

async function loadDocuments() {
  try {
    const res = await fetch("/api/documents");
    const data = await res.json();
    if (data.success) renderDocList(data.sources);
  } catch {
    /* silent — sidebar just stays empty */
  }
}

function renderDocList(sources) {
  els.docList.innerHTML = "";
  if (!sources || sources.length === 0) {
    els.docList.innerHTML = `<div class="doc-empty">No documents uploaded yet</div>`;
    return;
  }
  sources.forEach((name) => {
    const chip = document.createElement("div");
    chip.className = "doc-chip";
    chip.innerHTML = `<i class="fa-solid fa-file-pdf"></i><span title="${escapeHtml(name)}">${escapeHtml(name)}</span>`;
    els.docList.appendChild(chip);
  });
}

/* ======================================================================
   Knowledge base search (fast, no LLM)
   ====================================================================== */
function initKbSearch() {
  let debounceTimer;
  els.kbSearchInput.addEventListener("input", () => {
    clearTimeout(debounceTimer);
    const query = els.kbSearchInput.value.trim();
    if (!query) {
      els.kbResults.innerHTML = "";
      return;
    }
    debounceTimer = setTimeout(() => runKbSearch(query), 350);
  });
}

async function runKbSearch(query) {
  try {
    const res = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    });
    const data = await res.json();
    els.kbResults.innerHTML = "";

    if (!data.success || data.matches.length === 0) {
      els.kbResults.innerHTML = `<div class="doc-empty">No matches found</div>`;
      return;
    }

    data.matches.forEach((match) => {
      const card = document.createElement("div");
      card.className = "kb-result";
      card.innerHTML = `<strong>${escapeHtml(match.source)} · ${match.score}</strong>${escapeHtml(truncate(match.text, 140))}`;
      els.kbResults.appendChild(card);
    });
  } catch {
    showToast("Search failed. Please try again.", "error");
  }
}

/* ======================================================================
   Chat composer (textarea autosize + send)
   ====================================================================== */
function initComposer() {
  els.chatTextarea.addEventListener("input", () => {
    els.chatTextarea.style.height = "auto";
    els.chatTextarea.style.height = `${Math.min(els.chatTextarea.scrollHeight, 160)}px`;
    els.sendBtn.disabled = els.chatTextarea.value.trim().length === 0 || isGenerating;
  });

  els.chatTextarea.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  els.sendBtn.addEventListener("click", sendMessage);

  document.querySelectorAll(".suggested-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      els.chatTextarea.value = chip.dataset.prompt;
      els.chatTextarea.dispatchEvent(new Event("input"));
      sendMessage();
    });
  });
}

async function sendMessage() {
  const text = els.chatTextarea.value.trim();
  if (!text || isGenerating) return;

  hideEmptyState();
  appendMessage("user", text, [], nowLabel());
  addHistoryPreview(text);

  els.chatTextarea.value = "";
  els.chatTextarea.style.height = "auto";
  els.sendBtn.disabled = true;
  isGenerating = true;

  const typingId = appendTypingIndicator();

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });
    const data = await res.json();
    removeTypingIndicator(typingId);

    if (data.success) {
      appendMessage("assistant", data.answer, data.sources || [], data.timestamp);
    } else {
      appendMessage("assistant", `⚠️ ${data.error || "Something went wrong."}`, [], nowLabel());
      showToast(data.error || "Something went wrong.", "error");
    }
  } catch (err) {
    removeTypingIndicator(typingId);
    appendMessage("assistant", "⚠️ Network error — please check your connection and try again.", [], nowLabel());
    showToast("Network error while contacting the server.", "error");
  } finally {
    isGenerating = false;
    els.sendBtn.disabled = els.chatTextarea.value.trim().length === 0;
  }
}

/* ======================================================================
   Message rendering
   ====================================================================== */
function appendMessage(role, content, sources, timestamp) {
  const node = els.msgTemplate.content.cloneNode(true);
  const row = node.querySelector(".msg-row");
  row.classList.add(role);

  const avatar = node.querySelector(".msg-avatar");
  avatar.innerHTML = role === "user" ? `<i class="fa-solid fa-user"></i>` : `<i class="fa-solid fa-robot"></i>`;

  const bubble = node.querySelector(".msg-bubble");
  bubble.innerHTML = role === "assistant" && window.marked
    ? marked.parse(content)
    : escapeHtml(content);

  const sourcesEl = node.querySelector(".msg-sources");
  if (sources && sources.length) {
    sources.forEach((s) => {
      const tag = document.createElement("span");
      tag.className = "msg-source-tag";
      tag.innerHTML = `<i class="fa-solid fa-file-lines"></i> ${escapeHtml(s)}`;
      sourcesEl.appendChild(tag);
    });
  }

  node.querySelector(".msg-time").textContent = timestamp;

  const copyBtn = node.querySelector(".copy-btn");
  copyBtn.addEventListener("click", () => {
    navigator.clipboard.writeText(content).then(() => {
      copyBtn.innerHTML = `<i class="fa-solid fa-check"></i> Copied`;
      setTimeout(() => (copyBtn.innerHTML = `<i class="fa-regular fa-copy"></i> Copy`), 1500);
    });
  });

  els.chatWindow.appendChild(node);
  scrollToBottom();
}

function appendTypingIndicator() {
  const id = `typing-${Date.now()}`;
  const row = document.createElement("div");
  row.className = "msg-row assistant typing";
  row.id = id;
  row.innerHTML = `
    <div class="msg-avatar"><i class="fa-solid fa-robot"></i></div>
    <div class="msg-content">
      <div class="msg-bubble">
        <span class="typing-dots"><span></span><span></span><span></span></span>
      </div>
    </div>`;
  els.chatWindow.appendChild(row);
  scrollToBottom();
  return id;
}

function removeTypingIndicator(id) {
  document.getElementById(id)?.remove();
}

function hideEmptyState() {
  if (els.chatEmpty) els.chatEmpty.style.display = "none";
}

function scrollToBottom() {
  els.chatWindow.scrollTop = els.chatWindow.scrollHeight;
}

/* ======================================================================
   Chat history (sidebar preview list) + persisted history load
   ====================================================================== */
function addHistoryPreview(text) {
  if (els.historyList.querySelector(".doc-empty")) els.historyList.innerHTML = "";
  const item = document.createElement("div");
  item.className = "history-item";
  item.title = text;
  item.textContent = text;
  els.historyList.prepend(item);
}

async function loadHistory() {
  try {
    const res = await fetch("/api/history");
    const data = await res.json();
    if (!data.success || !data.history.length) return;

    hideEmptyState();
    data.history.forEach((msg) => {
      appendMessage(msg.role, msg.content, msg.sources || [], msg.timestamp);
      if (msg.role === "user") addHistoryPreview(msg.content);
    });
  } catch {
    /* silent */
  }
}

/* ======================================================================
   Settings: dark/light mode, export, clear
   ====================================================================== */
function initSettingsActions() {
  els.darkModeToggle.addEventListener("change", () => {
    document.documentElement.classList.toggle("light-mode", !els.darkModeToggle.checked);
    showToast(els.darkModeToggle.checked ? "Dark mode enabled" : "Light mode enabled", "info");
  });

  els.downloadChatBtn.addEventListener("click", () => {
    window.location.href = "/api/history/download";
  });

  els.clearChatBtn.addEventListener("click", async () => {
    if (!confirm("Clear the current chat conversation? This cannot be undone.")) return;
    try {
      const res = await fetch("/api/history/clear", { method: "POST" });
      const data = await res.json();
      if (data.success) {
        els.chatWindow.innerHTML = "";
        els.chatWindow.appendChild(els.chatEmpty);
        els.chatEmpty.style.display = "block";
        els.historyList.innerHTML = `<div class="doc-empty">No messages yet</div>`;
        showToast("Chat history cleared.", "success");
      }
    } catch {
      showToast("Failed to clear chat history.", "error");
    }
  });
}

/* ======================================================================
   Helpers
   ====================================================================== */
function nowLabel() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function truncate(str, len) {
  return str.length > len ? `${str.slice(0, len)}…` : str;
}
