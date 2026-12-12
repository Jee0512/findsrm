(function () {
  const EXAMPLES = [
    {
      label: "Attendance",
      topic: "Academics",
      question: "What is the minimum attendance required to write the end semester exam, and what is the maximum condonation percentage allowed?",
    },
    {
      label: "Internship",
      topic: "Academics",
      question: "What is the summer internship duration requirement in SRMIST MCA Academic Regulations 2020?",
    },
    {
      label: "Calendar",
      topic: "Academics",
      question: "When do Semester 1 classes and University Theory Exams commence in the FSH Academic Calendar 2025-2026?",
    },
    {
      label: "Revaluation",
      topic: "Exams",
      question: "Within how many days can students apply for Review, Revaluation, and Retotaling after exam results?",
    },
    {
      label: "Grace Marks",
      topic: "Exams",
      question: "What is the maximum number of grace marks a candidate can be awarded in examinations?",
    },
    {
      label: "Hall Ticket",
      topic: "Exams",
      question: "What should a student do if they lost their examination hall ticket?",
    },
  ];

  const DEFAULT_TOPICS = ["All", "Academics", "Exams"];

  let selectedTopic = "All";
  let isBusy = false;
  let activeTab = "chat";
  let evalLoaded = false;
  let designLoaded = false;

  const landingEl = document.getElementById("landing");
  const chatLogEl = document.getElementById("chat-log");
  const examplesGridEl = document.getElementById("examples-grid");
  const topicBarEl = document.getElementById("topic-bar");
  const topicBarWrapEl = document.getElementById("topic-bar-wrap");
  const formEl = document.getElementById("ask-form");
  const inputEl = document.getElementById("question-input");
  const sendBtnEl = document.getElementById("send-btn");
  const newChatBtnEl = document.getElementById("new-chat-btn");
  const themeToggleEl = document.getElementById("theme-toggle");
  const tabBtns = Array.from(document.querySelectorAll(".tab-btn"));
  const panels = {
    chat: document.getElementById("panel-chat"),
    eval: document.getElementById("panel-eval"),
    design: document.getElementById("panel-design"),
  };

  function switchTab(name) {
    if (!panels[name]) return;
    activeTab = name;
    Object.entries(panels).forEach(([k, el]) => {
      el.classList.toggle("hidden", k !== name);
    });
    tabBtns.forEach((btn) => {
      const active = btn.dataset.tab === name;
      btn.setAttribute("aria-selected", String(active));
      btn.className = active
        ? "tab-btn px-2.5 sm:px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-semibold bg-white dark:bg-slate-900 text-indigo-700 dark:text-indigo-300 shadow-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition"
        : "tab-btn px-2.5 sm:px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-medium text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition";
    });
    topicBarWrapEl.classList.toggle("hidden", name !== "chat");
    formEl.classList.toggle("hidden", name !== "chat");
    if (name === "eval" && !evalLoaded) {
      loadEvaluationTab();
    }
    if (name === "design" && !designLoaded) {
      renderSystemDesignTab();
    }
  }

  function renderTopics(topics) {
    topicBarEl.innerHTML = "";
    topics.forEach((topic) => {
      const btn = document.createElement("button");
      btn.type = "button";
      const active = topic === selectedTopic;
      btn.textContent = topic;
      btn.setAttribute("aria-pressed", String(active));
      btn.className = active
        ? "shrink-0 px-3 py-1 rounded-full text-xs font-semibold bg-indigo-600 text-white shadow-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition"
        : "shrink-0 px-3 py-1 rounded-full text-xs font-medium bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition";
      btn.addEventListener("click", () => {
        selectedTopic = topic;
        renderTopics(topics);
      });
      topicBarEl.appendChild(btn);
    });
  }

  function renderExamples() {
    examplesGridEl.innerHTML = "";
    EXAMPLES.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        "text-left p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 hover:border-indigo-400 dark:hover:border-indigo-500 hover:shadow-md shadow-sm transition focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 group";
      btn.innerHTML = `
        <div class="flex items-center justify-between mb-1.5">
          <span class="text-[11px] font-semibold uppercase tracking-wide text-indigo-700 dark:text-indigo-300 bg-indigo-50 dark:bg-indigo-950/80 px-2 py-0.5 rounded-md">${escapeHtml(item.label)}</span>
          <span class="text-slate-400 group-hover:text-indigo-500 transition text-xs" aria-hidden="true">&rarr;</span>
        </div>
        <p class="text-xs sm:text-sm text-slate-700 dark:text-slate-200 leading-snug">${escapeHtml(item.question)}</p>
      `;
      btn.addEventListener("click", () => {
        if (isBusy) return;
        inputEl.value = item.question;
        submitQuestion(item.question);
      });
      examplesGridEl.appendChild(btn);
    });
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showChatMode() {
    landingEl.classList.add("hidden");
    chatLogEl.classList.remove("hidden");
    newChatBtnEl.classList.remove("hidden");
  }

  function resetChat() {
    chatLogEl.innerHTML = "";
    chatLogEl.classList.add("hidden");
    landingEl.classList.remove("hidden");
    newChatBtnEl.classList.add("hidden");
    inputEl.value = "";
    inputEl.focus();
  }

  function scrollToBottom() {
    window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
  }

  function appendUserBubble(question) {
    const wrap = document.createElement("div");
    wrap.className = "flex justify-end";
    const metaTopic =
      selectedTopic !== "All"
        ? `<div class="text-[10px] font-medium text-indigo-200 mb-0.5">Topic: ${escapeHtml(selectedTopic)}</div>`
        : "";
    wrap.innerHTML = `
      <div class="max-w-[85%] sm:max-w-[75%] rounded-2xl rounded-br-sm bg-indigo-600 text-white px-4 py-2.5 shadow-sm">
        ${metaTopic}
        <p class="text-sm sm:text-[15px] leading-relaxed">${escapeHtml(question)}</p>
      </div>
    `;
    chatLogEl.appendChild(wrap);
    scrollToBottom();
  }

  function appendTypingIndicator() {
    const wrap = document.createElement("div");
    wrap.className = "flex justify-start";
    wrap.innerHTML = `
      <div class="rounded-2xl rounded-bl-sm border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-4 py-3 shadow-sm flex items-center gap-2.5">
        <div class="flex items-center gap-1" aria-hidden="true">
          <span class="w-2 h-2 rounded-full bg-indigo-500 dot-1"></span>
          <span class="w-2 h-2 rounded-full bg-indigo-500 dot-2"></span>
          <span class="w-2 h-2 rounded-full bg-indigo-500 dot-3"></span>
        </div>
        <span class="text-xs text-slate-500 dark:text-slate-400">Searching public documents...</span>
      </div>
    `;
    chatLogEl.appendChild(wrap);
    scrollToBottom();
    return wrap;
  }

  function streamReveal(targetEl, fullText) {
    return new Promise((resolve) => {
      const words = fullText.split(/(\s+)/);
      let idx = 0;
      const step = Math.max(1, Math.ceil(words.length / 45));
      targetEl.textContent = "";

      const timer = setInterval(() => {
        const chunk = words.slice(idx, idx + step).join("");
        targetEl.textContent += chunk;
        idx += step;
        if (idx >= words.length) {
          clearInterval(timer);
          targetEl.textContent = fullText;
          resolve();
        }
      }, 22);
    });
  }

  async function sendFeedback(requestId, rating, comment, statusEl) {
    try {
      const res = await fetch("/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ request_id: requestId, rating, comment: comment || null }),
      });
      if (!res.ok) throw new Error("Feedback failed");
      statusEl.textContent = rating === "up" ? "Thanks for the feedback!" : "Feedback recorded. Thank you!";
      statusEl.className = "text-xs text-emerald-700 dark:text-emerald-400 font-medium";
    } catch {
      statusEl.textContent = "Could not save feedback right now.";
      statusEl.className = "text-xs text-rose-600 dark:text-rose-400";
    }
  }

  async function appendAssistantCard(data) {
    const wrap = document.createElement("div");
    wrap.className = "flex justify-start";

    const card = document.createElement("article");
    card.className =
      "w-full sm:max-w-[90%] rounded-2xl rounded-bl-sm border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3";

    if (data.abstained) {
      const badge = document.createElement("div");
      badge.className =
        "inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full bg-amber-50 text-amber-900 dark:bg-amber-950/70 dark:text-amber-200 border border-amber-200 dark:border-amber-800/70";
      badge.textContent = "Not covered in indexed public docs";
      card.appendChild(badge);
    }

    const answerP = document.createElement("p");
    answerP.className = "text-sm sm:text-[15px] leading-relaxed text-slate-800 dark:text-slate-100 whitespace-pre-line";
    card.appendChild(answerP);

    const detailsWrap = document.createElement("div");
    detailsWrap.className = "pt-2 border-t border-slate-100 dark:border-slate-800 space-y-2.5 opacity-0 transition-opacity duration-300";

    // Source chips + Last updated
    if (data.sources && data.sources.length > 0) {
      const srcRow = document.createElement("div");
      srcRow.className = "flex flex-wrap items-center gap-1.5";
      data.sources.forEach((s) => {
        const chip = document.createElement(s.url ? "a" : "span");
        chip.className =
          "inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 border border-slate-200 dark:border-slate-700 hover:border-indigo-400 dark:hover:border-indigo-500 transition";
        if (s.url) {
          chip.href = s.url;
          chip.target = "_blank";
          chip.rel = "noopener noreferrer";
        }
        const pageLabel = s.page ? `, p.${s.page}` : "";
        const idLabel = s.id ? ` (${s.id}${pageLabel})` : pageLabel;
        chip.innerHTML = `
          <span>${escapeHtml(s.title)}${escapeHtml(idLabel)}</span>
          ${s.url ? '<svg class="w-3 h-3 opacity-70" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>' : ""}
        `;
        srcRow.appendChild(chip);
      });
      detailsWrap.appendChild(srcRow);

      const dates = data.sources.map((s) => s.updated).filter(Boolean).sort();
      const latestDate = dates.length ? dates[dates.length - 1] : null;
      const metaRow = document.createElement("div");
      metaRow.className = "flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500 dark:text-slate-400";
      if (latestDate) {
        const dateSpan = document.createElement("span");
        dateSpan.textContent = `Last updated: ${latestDate}`;
        metaRow.appendChild(dateSpan);
      }
      const latencySpan = document.createElement("span");
      latencySpan.textContent = `${data.latency_ms} ms`;
      metaRow.appendChild(latencySpan);
      detailsWrap.appendChild(metaRow);
    }

    // Verify note
    const verifyNote = document.createElement("p");
    verifyNote.className = "text-xs text-amber-800 dark:text-amber-300 bg-amber-50/70 dark:bg-amber-950/40 border border-amber-200/70 dark:border-amber-900/60 rounded-lg px-3 py-1.5";
    verifyNote.textContent = "Note: Verify with the official office (Academic / CoE / Admissions / Hostel office) before acting on regulations.";
    detailsWrap.appendChild(verifyNote);

    // Expandable retrieved context
    if (data.context && data.context.length > 0) {
      const ctxDetails = document.createElement("details");
      ctxDetails.className = "group rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60";
      const summary = document.createElement("summary");
      summary.className = "cursor-pointer select-none px-3 py-2 text-xs font-medium text-slate-600 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-indigo-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 rounded-lg";
      summary.textContent = `See retrieved context (${data.context.length} chunk${data.context.length > 1 ? "s" : ""})`;
      ctxDetails.appendChild(summary);

      const ctxList = document.createElement("div");
      ctxList.className = "px-3 pb-3 space-y-2 border-t border-slate-200 dark:border-slate-800 pt-2";
      data.context.forEach((c) => {
        const item = document.createElement("div");
        item.className = "text-xs text-slate-600 dark:text-slate-300 leading-relaxed bg-white dark:bg-slate-900 p-2.5 rounded-md border border-slate-200/70 dark:border-slate-800";
        item.innerHTML = `
          <div class="font-semibold text-slate-800 dark:text-slate-200 mb-1">${escapeHtml(c.id)} &middot; ${escapeHtml(c.title || "")}</div>
          <p>${escapeHtml(c.text)}</p>
        `;
        ctxList.appendChild(item);
      });
      ctxDetails.appendChild(ctxList);
      detailsWrap.appendChild(ctxDetails);
    }

    // Feedback row (thumbs up/down + inline "what was wrong?")
    const fbBar = document.createElement("div");
    fbBar.className = "pt-1 flex flex-col gap-2";
    const fbActions = document.createElement("div");
    fbActions.className = "flex items-center gap-2";

    const upBtn = document.createElement("button");
    upBtn.type = "button";
    upBtn.setAttribute("aria-label", "Thumbs up");
    upBtn.className =
      "inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-medium border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-emerald-50 hover:border-emerald-300 hover:text-emerald-700 dark:hover:bg-emerald-950/60 dark:hover:text-emerald-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition";
    upBtn.innerHTML = `
      <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"/></svg>
      <span>Helpful</span>
    `;

    const downBtn = document.createElement("button");
    downBtn.type = "button";
    downBtn.setAttribute("aria-label", "Thumbs down");
    downBtn.className =
      "inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-medium border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-rose-50 hover:border-rose-300 hover:text-rose-700 dark:hover:bg-rose-950/60 dark:hover:text-rose-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition";
    downBtn.innerHTML = `
      <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3zm7-13h2.67A2.31 2.31 0 0 1 22 4v7a2.31 2.31 0 0 1-2.33 2H17"/></svg>
      <span>Not helpful</span>
    `;

    const fbStatus = document.createElement("span");
    fbStatus.className = "text-xs text-slate-400";

    const downBox = document.createElement("form");
    downBox.className = "hidden flex flex-col sm:flex-row gap-2 mt-1";
    const downInput = document.createElement("input");
    downInput.type = "text";
    downInput.placeholder = "What was wrong? (optional)";
    downInput.maxLength = 500;
    downInput.className =
      "flex-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-1.5 text-xs text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500";
    const downSubmit = document.createElement("button");
    downSubmit.type = "submit";
    downSubmit.textContent = "Submit feedback";
    downSubmit.className =
      "px-3 py-1.5 rounded-lg bg-slate-900 dark:bg-indigo-600 text-white text-xs font-medium hover:opacity-90 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500";

    downBox.appendChild(downInput);
    downBox.appendChild(downSubmit);

    upBtn.addEventListener("click", () => {
      upBtn.disabled = true;
      downBtn.disabled = true;
      downBox.classList.add("hidden");
      sendFeedback(data.request_id, "up", null, fbStatus);
    });

    downBtn.addEventListener("click", () => {
      downBox.classList.remove("hidden");
      downInput.focus();
    });

    downBox.addEventListener("submit", (e) => {
      e.preventDefault();
      upBtn.disabled = true;
      downBtn.disabled = true;
      downSubmit.disabled = true;
      downBox.classList.add("hidden");
      sendFeedback(data.request_id, "down", downInput.value.trim(), fbStatus);
    });

    fbActions.appendChild(upBtn);
    fbActions.appendChild(downBtn);
    fbActions.appendChild(fbStatus);
    fbBar.appendChild(fbActions);
    fbBar.appendChild(downBox);
    detailsWrap.appendChild(fbBar);

    card.appendChild(detailsWrap);
    wrap.appendChild(card);
    chatLogEl.appendChild(wrap);
    scrollToBottom();

    await streamReveal(answerP, data.answer);
    detailsWrap.classList.remove("opacity-0");
    scrollToBottom();
  }

  function appendErrorCard(message) {
    const wrap = document.createElement("div");
    wrap.className = "flex justify-start";
    wrap.innerHTML = `
      <div class="rounded-2xl rounded-bl-sm border border-rose-200 dark:border-rose-900 bg-rose-50 dark:bg-rose-950/60 px-4 py-3 text-sm text-rose-800 dark:text-rose-200">
        ${escapeHtml(message)}
      </div>
    `;
    chatLogEl.appendChild(wrap);
    scrollToBottom();
  }

  async function submitQuestion(rawQuestion) {
    const question = rawQuestion.trim();
    if (!question || isBusy) return;

    isBusy = true;
    sendBtnEl.disabled = true;
    inputEl.value = "";
    showChatMode();
    appendUserBubble(question);
    const typingEl = appendTypingIndicator();

    try {
      const payload = { question };
      if (selectedTopic && selectedTopic !== "All") {
        payload.topic = selectedTopic;
      }
      const res = await fetch("/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await res.json();
      typingEl.remove();
      if (!res.ok) {
        appendErrorCard(body.detail || "Something went wrong while fetching the answer.");
      } else {
        await appendAssistantCard(body);
      }
    } catch {
      typingEl.remove();
      appendErrorCard("Network error. Please make sure the FindSRM server is running.");
    } finally {
      isBusy = false;
      sendBtnEl.disabled = false;
      inputEl.focus();
    }
  }

  // Event listeners
  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  formEl.addEventListener("submit", (e) => {
    e.preventDefault();
    submitQuestion(inputEl.value);
  });

  newChatBtnEl.addEventListener("click", resetChat);

  themeToggleEl.addEventListener("click", () => {
    const isDark = document.documentElement.classList.toggle("dark");
    localStorage.setItem("findsrm-theme", isDark ? "dark" : "light");
    if (designLoaded) {
      designLoaded = false;
      renderSystemDesignTab();
    }
  });

  // Keyboard shortcut: "/" focuses input when not typing in an input
  document.addEventListener("keydown", (e) => {
    if (
      activeTab === "chat" &&
      e.key === "/" &&
      document.activeElement.tagName !== "INPUT" &&
      document.activeElement.tagName !== "TEXTAREA"
    ) {
      e.preventDefault();
      inputEl.focus();
    }
  });

  async function loadEvaluationTab() {
    evalLoaded = true;
    const el = document.getElementById("eval-content");
    el.innerHTML = '<div class="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 text-sm text-slate-500">Loading evaluation metrics...</div>';
  }

  function renderSystemDesignTab() {
    designLoaded = true;
    const el = document.getElementById("design-content");
    el.innerHTML = '<div class="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 text-sm text-slate-500">System architecture panel ready.</div>';
  }

  // Initialize UI
  renderTopics(DEFAULT_TOPICS);
  renderExamples();
  fetch("/topics")
    .then((r) => (r.ok ? r.json() : null))
    .then((data) => {
      if (data && Array.isArray(data.topics) && data.topics.length) {
        renderTopics(data.topics);
      }
    })
    .catch(() => {});
})();
