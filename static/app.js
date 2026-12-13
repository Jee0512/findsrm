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
  let selectedBatch = "";
  let lastQuestion = "";
  let isBusy = false;
  let chatHistory = [];
  let activeAbort = null;
  let stopRequested = false;
  let activeTab = "chat";
  let evalLoaded = false;
  let evalCache = null;
  let compareMode = false;
  let chartMain = null;
  let chartNeural = null;
  let chartAbstain = null;
  let chartRobustness = null;
  let designLoaded = false;

  const landingEl = document.getElementById("landing");
  const chatLogEl = document.getElementById("chat-log");
  const examplesGridEl = document.getElementById("examples-grid");
  const topicBarEl = document.getElementById("topic-bar");
  const topicBarWrapEl = document.getElementById("topic-bar-wrap");
  const batchSelectEl = document.getElementById("batch-select");
  const compareToggleEl = document.getElementById("compare-mode-toggle");
  const compareBarEl = document.getElementById("compare-config-bar");
  const compareHintEl = document.getElementById("compare-cfg-hint");
  const compareCbs = Array.from(document.querySelectorAll(".compare-cfg-cb"));
  const formEl = document.getElementById("ask-form");
  const inputEl = document.getElementById("question-input");
  const sendBtnEl = document.getElementById("send-btn");
  const stopBtnEl = document.getElementById("stop-btn");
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
        ? "tab-btn whitespace-nowrap px-3 sm:px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-semibold bg-white dark:bg-slate-900 text-indigo-700 dark:text-indigo-300 shadow-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition"
        : "tab-btn whitespace-nowrap px-3 sm:px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-medium text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition";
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

  function renderHighlightedPassage(cit) {
    const passage = String(cit.passage_text || "");
    const start = Math.max(0, Number(cit.highlight_start) || 0);
    const end = Math.max(start, Math.min(passage.length, Number(cit.highlight_end) || 0));
    if (end <= start) return escapeHtml(passage);
    return (
      escapeHtml(passage.slice(0, start)) +
      `<mark class="evidence-highlight">${escapeHtml(passage.slice(start, end))}</mark>` +
      escapeHtml(passage.slice(end))
    );
  }

  function formatAnswerWithCitationBadges(text) {
    let html = escapeHtml(text);
    // Format bold markdown and clean bullet markers when rendered in prose
    html = html.replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
    html = html.replace(/(^|\n)\*\s+/g, "$1• ");
    // Highlight concrete policy numbers, percentages, and calendar dates cleanly
    html = html.replace(
      /\b(\d{1,2}\/\d{1,2}\/\d{4}|\d+(?:\.\d+)?%|\d+\s+(?:days?|weeks?|months?|years?|semesters?|credits?|marks?|hours?|minutes?)\b)/gi,
      '<mark class="answer-highlight">$1</mark>'
    );
    return html.replace(
      /\[(\d+)\]/g,
      '<sup class="inline-flex items-center px-1.5 py-0.5 mx-0.5 rounded bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-200 text-[10px] font-bold">[$1]</sup>'
    );
  }

  function showChatMode() {
    landingEl.classList.add("hidden");
    chatLogEl.classList.remove("hidden");
    newChatBtnEl.classList.remove("hidden");
  }

  function resetChat() {
    if (activeAbort) activeAbort.abort();
    stopRequested = true;
    chatHistory = [];
    chatLogEl.innerHTML = "";
    chatLogEl.classList.add("hidden");
    landingEl.classList.remove("hidden");
    newChatBtnEl.classList.add("hidden");
    if (stopBtnEl) stopBtnEl.classList.add("hidden");
    isBusy = false;
    sendBtnEl.disabled = false;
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
      selectedTopic !== "All" || selectedBatch
        ? `<div class="text-[10px] font-medium text-indigo-200 mb-0.5">${[
            selectedTopic !== "All" ? `Topic: ${escapeHtml(selectedTopic)}` : "",
            selectedBatch ? `Batch: ${escapeHtml(selectedBatch)}` : "",
          ]
            .filter(Boolean)
            .join(" · ")}</div>`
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
      <div role="status" aria-live="polite" aria-label="Searching public documents" class="skeleton-loader w-full sm:max-w-[80%] rounded-2xl rounded-bl-sm border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm space-y-2.5 animate-pulse">
        <div class="flex items-center gap-2">
          <span class="w-2 h-2 rounded-full bg-indigo-500 dot-1"></span>
          <span class="w-2 h-2 rounded-full bg-indigo-500 dot-2"></span>
          <span class="w-2 h-2 rounded-full bg-indigo-500 dot-3"></span>
          <span class="text-xs font-medium text-slate-600 dark:text-slate-300">Searching public SRMIST documents...</span>
        </div>
        <div class="h-3 bg-slate-200 dark:bg-slate-800 rounded w-11/12"></div>
        <div class="h-3 bg-slate-200 dark:bg-slate-800 rounded w-3/4"></div>
        <div class="flex gap-2 pt-1">
          <div class="h-5 bg-slate-200 dark:bg-slate-800 rounded-md w-28"></div>
          <div class="h-5 bg-slate-200 dark:bg-slate-800 rounded-md w-24"></div>
        </div>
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
        if (stopRequested) {
          clearInterval(timer);
          if (!targetEl.textContent.trim()) {
            targetEl.textContent = fullText.slice(0, Math.min(80, fullText.length));
          }
          targetEl.textContent = `${targetEl.textContent.trim()} [stopped]`;
          resolve(true);
          return;
        }
        const chunk = words.slice(idx, idx + step).join("");
        targetEl.textContent += chunk;
        idx += step;
        if (idx >= words.length) {
          clearInterval(timer);
          targetEl.textContent = fullText;
          resolve(false);
        }
      }, 22);
    });
  }

  async function sendFeedback(requestId, rating, comment, statusEl, meta = {}) {
    try {
      const res = await fetch("/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          request_id: requestId,
          rating,
          comment: comment || null,
          question: meta.question || null,
          topic: meta.topic || null,
          batch: meta.batch || null,
          abstained: typeof meta.abstained === "boolean" ? meta.abstained : null,
        }),
      });
      if (!res.ok) throw new Error("Feedback failed");
      statusEl.textContent = rating === "up" ? "Thanks for the feedback!" : "Feedback recorded. Thank you!";
      statusEl.className = "text-xs text-emerald-700 dark:text-emerald-400 font-medium";
    } catch {
      statusEl.textContent = "Could not save feedback right now.";
      statusEl.className = "text-xs text-rose-600 dark:text-rose-400";
    }
  }

  async function appendAssistantCard(data, questionText = "", options = {}) {
    const { alreadyStreamed = false, wasStopped = false } = options;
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

    if (data.resolved_query) {
      const ctxBadge = document.createElement("div");
      ctxBadge.className =
        "text-[11px] font-medium text-indigo-700 dark:text-indigo-300 bg-indigo-50/70 dark:bg-indigo-950/50 border border-indigo-200/70 dark:border-indigo-900/60 rounded-lg px-2.5 py-1";
      ctxBadge.textContent = `Follow-up context applied: ${data.resolved_query}`;
      card.appendChild(ctxBadge);
    }

    if (data.needs_batch) {
      const badge = document.createElement("div");
      badge.className =
        "inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-900 dark:bg-indigo-950/70 dark:text-indigo-200 border border-indigo-200 dark:border-indigo-800/70";
      badge.textContent = "Choose your admission batch";
      card.appendChild(badge);
    }

    const answerP = document.createElement("p");
    answerP.className = "answer-text text-sm sm:text-[15px] leading-relaxed text-slate-800 dark:text-slate-100 whitespace-pre-line";
    card.appendChild(answerP);

    if (data.abstained && data.no_answer_help) {
      const nh = data.no_answer_help;
      const helpBox = document.createElement("div");
      helpBox.className =
        "no-answer-help rounded-xl border border-amber-200 dark:border-amber-800/80 bg-amber-50/60 dark:bg-amber-950/30 p-3 space-y-2 text-xs";
      const topicBtnsHtml = (nh.nearest_topics || [])
        .map((t) => `<button type="button" data-help-topic="${escapeHtml(t)}" class="px-2.5 py-1 rounded-full bg-white dark:bg-slate-800 border border-amber-300 dark:border-amber-700 text-slate-800 dark:text-slate-100 font-medium hover:border-indigo-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">${escapeHtml(t)}</button>`)
        .join("");
      const suggBtnsHtml = (nh.suggested_questions || [])
        .map((sq) => `<button type="button" data-help-q="${escapeHtml(sq)}" class="text-left w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:border-indigo-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">${escapeHtml(sq)}</button>`)
        .join("");
      helpBox.innerHTML = `
        <div class="font-semibold text-amber-950 dark:text-amber-200">Where to check next</div>
        <p class="text-slate-700 dark:text-slate-200"><span class="font-medium">Official office:</span> ${escapeHtml(nh.contact_office || "")}</p>
        ${topicBtnsHtml ? `<div class="flex flex-wrap items-center gap-1.5"><span class="font-medium text-slate-700 dark:text-slate-300">Nearest indexed topics:</span>${topicBtnsHtml}</div>` : ""}
        ${suggBtnsHtml ? `<div class="space-y-1"><div class="font-medium text-slate-700 dark:text-slate-300">Try a related covered question:</div><div class="grid grid-cols-1 gap-1.5">${suggBtnsHtml}</div></div>` : ""}
      `;
      helpBox.querySelectorAll("[data-help-topic]").forEach((btn) => {
        btn.addEventListener("click", () => {
          selectedTopic = btn.dataset.helpTopic;
          renderTopics(DEFAULT_TOPICS);
        });
      });
      helpBox.querySelectorAll("[data-help-q]").forEach((btn) => {
        btn.addEventListener("click", () => {
          if (!isBusy) submitQuestion(btn.dataset.helpQ);
        });
      });
      card.appendChild(helpBox);
    }

    if (data.calendar_events && data.calendar_events.length > 0) {
      const calBox = document.createElement("div");
      calBox.className = "calendar-card rounded-xl border border-indigo-200 dark:border-indigo-900/70 bg-indigo-50/40 dark:bg-slate-950/60 p-3 overflow-x-auto";
      const calRows = data.calendar_events
        .map(
          (ev) => `<tr class="border-t border-indigo-100 dark:border-slate-800">
            <td class="py-1.5 pr-2 font-medium text-slate-800 dark:text-slate-100">${escapeHtml(ev.programs || "")} (Sem ${escapeHtml(ev.sem || "")})</td>
            <td class="py-1.5 px-2 whitespace-nowrap">${escapeHtml(ev.classes_commencement || "—")}</td>
            <td class="py-1.5 px-2 whitespace-nowrap">${escapeHtml(ev.model_exam || "—")}</td>
            <td class="py-1.5 px-2 whitespace-nowrap">${escapeHtml(ev.last_working_day || "—")}</td>
            <td class="py-1.5 pl-2 whitespace-nowrap font-semibold text-indigo-700 dark:text-indigo-300">${escapeHtml(ev.univ_theory_exam || "—")}</td>
          </tr>`
        )
        .join("");
      calBox.innerHTML = `<div class="text-[11px] font-semibold uppercase tracking-wide text-indigo-800 dark:text-indigo-300 mb-1.5">Structured Calendar Schedule</div>
        <table class="w-full text-xs"><thead class="text-left text-slate-600 dark:text-slate-300"><tr><th class="pb-1 pr-2">Programme / Sem</th><th class="pb-1 px-2">Classes</th><th class="pb-1 px-2">Model Exam</th><th class="pb-1 px-2">Last Working Day</th><th class="pb-1 pl-2">Theory Exam</th></tr></thead><tbody>${calRows}</tbody></table>`;
      card.appendChild(calBox);
    }

    if (data.needs_batch) {
      const batchRow = document.createElement("div");
      batchRow.className = "flex flex-wrap gap-2 pt-1";
      const opts = ["2020", "2024", "2025"];
      opts.forEach((yr) => {
        const bBtn = document.createElement("button");
        bBtn.type = "button";
        bBtn.className =
          "batch-pick-btn px-3 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-700 text-white shadow-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition";
        bBtn.textContent = `${yr} admission`;
        bBtn.dataset.batch = yr;
        bBtn.addEventListener("click", () => {
          if (isBusy || !lastQuestion) return;
          selectedBatch = yr;
          if (batchSelectEl) batchSelectEl.value = yr;
          submitQuestion(lastQuestion);
        });
        batchRow.appendChild(bBtn);
      });
      card.appendChild(batchRow);
    }

    if (data.batch_note) {
      const noteEl = document.createElement("p");
      noteEl.className =
        "text-xs text-amber-900 dark:text-amber-200 bg-amber-50 dark:bg-amber-950/50 border border-amber-200 dark:border-amber-800/70 rounded-lg px-3 py-2";
      noteEl.textContent = data.batch_note;
      card.appendChild(noteEl);
    }

    const detailsWrap = document.createElement("div");
    detailsWrap.className = "pt-2 border-t border-slate-100 dark:border-slate-800 space-y-2.5 opacity-0 transition-opacity duration-300";

    if (data.freshness && data.freshness.is_stale && data.freshness.warning) {
      const staleBox = document.createElement("div");
      staleBox.className =
        "stale-warning rounded-lg border border-rose-200 dark:border-rose-800/80 bg-rose-50/80 dark:bg-rose-950/50 px-3 py-2 text-xs text-rose-900 dark:text-rose-200 font-medium";
      staleBox.textContent = data.freshness.warning;
      detailsWrap.appendChild(staleBox);
    }

    // Conflict comparison card when sources disagree
    if (data.conflicts && data.conflicts.length > 0) {
      const cf = data.conflicts[0];
      const conflictBox = document.createElement("div");
      conflictBox.className =
        "conflict-card rounded-xl border border-amber-300 dark:border-amber-800 bg-amber-50/70 dark:bg-amber-950/40 p-3.5 space-y-2.5";
      const cfHead = document.createElement("div");
      cfHead.className = "flex items-center justify-between gap-2 text-xs font-semibold text-amber-950 dark:text-amber-200";
      cfHead.innerHTML = '<span>Sources differ on this rule — compare both versions</span><span class="px-2 py-0.5 rounded-full bg-amber-200/80 dark:bg-amber-900 text-[10px]">Conflict detected</span>';
      conflictBox.appendChild(cfHead);

      const grid = document.createElement("div");
      grid.className = "grid grid-cols-1 sm:grid-cols-2 gap-2.5";
      (cf.versions || []).forEach((v, idx) => {
        const vCard = document.createElement("div");
        vCard.className = "rounded-lg border border-amber-200 dark:border-amber-800/70 bg-white dark:bg-slate-900 p-2.5 text-xs space-y-1";
        const vals = (v.values || []).join(", ");
        const link = v.url
          ? `<a href="${escapeHtml(v.url)}" target="_blank" rel="noopener noreferrer" class="text-indigo-700 dark:text-indigo-300 underline">PDF</a>`
          : "";
        vCard.innerHTML = `
          <div class="flex items-center justify-between gap-1 font-semibold text-slate-900 dark:text-slate-100">
            <span>Version ${idx + 1}: ${escapeHtml(v.title || v.doc)}</span>
            ${link}
          </div>
          <div class="text-[11px] text-slate-500 dark:text-slate-400">Page ${v.page || 1} &middot; Updated ${escapeHtml(v.updated || "unknown")} &middot; Values: <strong>${escapeHtml(vals)}</strong></div>
          <p class="text-slate-700 dark:text-slate-300 leading-relaxed">${escapeHtml(v.sentence || "")}</p>
        `;
        grid.appendChild(vCard);
      });
      conflictBox.appendChild(grid);
      detailsWrap.appendChild(conflictBox);
    }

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
        const regLabel = s.regulation_year && s.regulation_year !== "All" ? ` · ${s.regulation_year}` : "";
        const progLabel = s.programme && s.programme !== "All" ? ` ${s.programme}` : "";
        const idLabel = s.id ? ` (${s.id}${pageLabel}${regLabel}${progLabel})` : `${pageLabel}${regLabel}${progLabel}`;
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
      metaRow.className = "flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400";
      if (data.confidence && data.confidence.level) {
        const lvl = data.confidence.level;
        const confSpan = document.createElement("span");
        const confCls =
          lvl === "High"
            ? "bg-emerald-100 text-emerald-900 dark:bg-emerald-950/70 dark:text-emerald-200 border-emerald-200 dark:border-emerald-800"
            : lvl === "Medium"
            ? "bg-amber-100 text-amber-900 dark:bg-amber-950/70 dark:text-amber-200 border-amber-200 dark:border-amber-800"
            : "bg-rose-100 text-rose-900 dark:bg-rose-950/70 dark:text-rose-200 border-rose-200 dark:border-rose-800";
        confSpan.className = `confidence-badge inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-semibold border ${confCls}`;
        confSpan.textContent = `Confidence: ${lvl}`;
        if (data.confidence.reason) confSpan.title = data.confidence.reason;
        metaRow.appendChild(confSpan);
      }
      const fresh = data.freshness || null;
      if (fresh && fresh.latest_updated) {
        const ageSpan = document.createElement("span");
        const ageTxt = typeof fresh.max_age_days === "number" ? `${fresh.max_age_days}d old` : "";
        ageSpan.className = fresh.is_stale
          ? "inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-medium bg-rose-100 text-rose-900 dark:bg-rose-950/70 dark:text-rose-200 border border-rose-200 dark:border-rose-800"
          : "inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-medium bg-emerald-50 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-200 border border-emerald-200 dark:border-emerald-800/70";
        ageSpan.textContent = `Last updated: ${fresh.latest_updated}${ageTxt ? ` (${ageTxt})` : ""}`;
        metaRow.appendChild(ageSpan);
      } else if (latestDate) {
        const dateSpan = document.createElement("span");
        dateSpan.textContent = `Last updated: ${latestDate}`;
        metaRow.appendChild(dateSpan);
      }
      const latencySpan = document.createElement("span");
      latencySpan.textContent = `${data.latency_ms} ms`;
      metaRow.appendChild(latencySpan);
      detailsWrap.appendChild(metaRow);
    }

    // Cited evidence passages with exact supporting sentence highlighted
    if (data.citations && data.citations.length > 0) {
      const citeBox = document.createElement("div");
      citeBox.className = "space-y-2";
      const citeHeader = document.createElement("div");
      citeHeader.className = "text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400";
      citeHeader.textContent = "Cited evidence";
      citeBox.appendChild(citeHeader);

      data.citations.forEach((cit) => {
        const cardItem = document.createElement("div");
        cardItem.className =
          "rounded-xl border border-indigo-200/80 dark:border-indigo-900/70 bg-indigo-50/40 dark:bg-slate-950/70 p-3 text-xs space-y-1.5";
        const metaTag = [
          cit.page ? `p.${cit.page}` : "",
          cit.regulation_year && cit.regulation_year !== "All" ? cit.regulation_year : "",
          cit.programme && cit.programme !== "All" ? cit.programme : "",
        ]
          .filter(Boolean)
          .join(" · ");
        const linkHtml = cit.url
          ? `<a href="${escapeHtml(cit.url)}" target="_blank" rel="noopener noreferrer" class="text-indigo-700 dark:text-indigo-300 underline hover:opacity-80 shrink-0">Source PDF</a>`
          : "";
        cardItem.innerHTML = `
          <div class="flex items-center justify-between gap-2">
            <div class="font-semibold text-slate-800 dark:text-slate-100">
              <span class="inline-flex items-center px-1.5 py-0.5 rounded bg-indigo-600 text-white text-[10px] mr-1">[${cit.n}]</span>
              ${escapeHtml(cit.title || cit.doc)}${metaTag ? ` <span class="text-slate-500 dark:text-slate-400 font-normal">(${escapeHtml(metaTag)})</span>` : ""}
            </div>
            ${linkHtml}
          </div>
          <p class="text-slate-700 dark:text-slate-300 leading-relaxed">${renderHighlightedPassage(cit)}</p>
        `;
        citeBox.appendChild(cardItem);
      });
      detailsWrap.appendChild(citeBox);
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

    const whyDetails = renderWhyThisAnswerDetails(data.why_this_answer);
    if (whyDetails) {
      detailsWrap.appendChild(whyDetails);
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

    const fbMeta = {
      question: questionText || lastQuestion,
      topic: selectedTopic !== "All" ? selectedTopic : null,
      batch: selectedBatch || null,
      abstained: Boolean(data.abstained),
    };

    upBtn.addEventListener("click", () => {
      upBtn.disabled = true;
      downBtn.disabled = true;
      downBox.classList.add("hidden");
      sendFeedback(data.request_id, "up", null, fbStatus, fbMeta);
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
      sendFeedback(data.request_id, "down", downInput.value.trim(), fbStatus, fbMeta);
    });

    fbActions.appendChild(upBtn);
    fbActions.appendChild(downBtn);
    fbActions.appendChild(fbStatus);
    fbBar.appendChild(fbActions);
    fbBar.appendChild(downBox);
    detailsWrap.appendChild(fbBar);

    if (!data.abstained && data.followup_suggestions && data.followup_suggestions.length > 0) {
      const fupWrap = document.createElement("div");
      fupWrap.className = "pt-1 flex flex-wrap items-center gap-1.5";
      const lbl = document.createElement("span");
      lbl.className = "text-[11px] font-medium text-slate-600 dark:text-slate-300";
      lbl.textContent = "Follow up:";
      fupWrap.appendChild(lbl);
      data.followup_suggestions.forEach((sq) => {
        const fBtn = document.createElement("button");
        fBtn.type = "button";
        fBtn.className =
          "px-2.5 py-1 rounded-full text-xs bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 border border-slate-200 dark:border-slate-700 hover:border-indigo-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition";
        fBtn.textContent = sq;
        fBtn.addEventListener("click", () => {
          if (!isBusy) submitQuestion(sq);
        });
        fupWrap.appendChild(fBtn);
      });
      detailsWrap.appendChild(fupWrap);
    }

    card.appendChild(detailsWrap);
    wrap.appendChild(card);
    chatLogEl.appendChild(wrap);
    scrollToBottom();

    if (alreadyStreamed) {
      answerP.innerHTML = wasStopped
        ? `${formatAnswerWithCitationBadges(data.answer)} <span class="text-xs text-rose-600 dark:text-rose-400 font-medium">[stopped]</span>`
        : formatAnswerWithCitationBadges(data.answer);
    } else {
      const stoppedEarly = await streamReveal(answerP, data.answer);
      answerP.innerHTML = stoppedEarly
        ? `${escapeHtml(answerP.textContent)}`
        : formatAnswerWithCitationBadges(data.answer);
    }
    detailsWrap.classList.remove("opacity-0");
    scrollToBottom();
  }

  function appendErrorCard(message, retryQuestion = "") {
    const wrap = document.createElement("div");
    wrap.className = "flex justify-start";
    const card = document.createElement("div");
    card.className = "rounded-2xl rounded-bl-sm border border-rose-200 dark:border-rose-900 bg-rose-50 dark:bg-rose-950/60 px-4 py-3 text-sm text-rose-800 dark:text-rose-200 flex flex-wrap items-center gap-3";
    const msgSpan = document.createElement("span");
    msgSpan.textContent = message;
    card.appendChild(msgSpan);
    if (retryQuestion) {
      const retryBtn = document.createElement("button");
      retryBtn.type = "button";
      retryBtn.className =
        "px-2.5 py-1 rounded-lg bg-rose-700 hover:bg-rose-800 text-white text-xs font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-rose-500";
      retryBtn.textContent = "Retry";
      retryBtn.addEventListener("click", () => {
        if (!isBusy) submitQuestion(retryQuestion);
      });
      card.appendChild(retryBtn);
    }
    wrap.appendChild(card);
    chatLogEl.appendChild(wrap);
    scrollToBottom();
  }

  function getSelectedCompareConfigs() {
    return compareCbs.filter((cb) => cb.checked).map((cb) => cb.value);
  }

  function updateCompareUiState() {
    const selected = getSelectedCompareConfigs();
    if (compareHintEl) {
      compareHintEl.textContent = `(${selected.length} selected)`;
    }
    if (compareToggleEl) {
      compareToggleEl.setAttribute("aria-pressed", String(compareMode));
      compareToggleEl.className = compareMode
        ? "inline-flex items-center gap-1.5 rounded-lg border border-indigo-600 bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white shadow-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition"
        : "inline-flex items-center gap-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-2.5 py-1 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:border-indigo-400 hover:text-indigo-700 dark:hover:text-indigo-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition";
    }
    if (compareBarEl) {
      compareBarEl.classList.toggle("hidden", !compareMode);
    }
  }

  function renderWhyThisAnswerDetails(why) {
    if (!why) return null;
    const wrap = document.createElement("details");
    wrap.className = "why-answer-panel group rounded-lg border border-indigo-200/80 dark:border-indigo-900/70 bg-indigo-50/40 dark:bg-slate-950/60";
    const summary = document.createElement("summary");
    summary.className =
      "cursor-pointer select-none px-3 py-2 text-xs font-semibold text-indigo-800 dark:text-indigo-200 hover:text-indigo-600 dark:hover:text-indigo-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 rounded-lg";
    summary.textContent = `Why this answer (${why.abstain_decision || "answered"} · top cov ${Number(why.top_coverage || 0).toFixed(2)})`;
    wrap.appendChild(summary);

    const body = document.createElement("div");
    body.className = "px-3 pb-3 pt-2 border-t border-indigo-200/70 dark:border-indigo-900/60 space-y-2.5 text-xs text-slate-700 dark:text-slate-200";

    const tags = (why.regulation_tags || []).length ? why.regulation_tags.join(", ") : "None";
    const edits = (why.typo_corrections || []).length
      ? `<div class="text-indigo-800 dark:text-indigo-200">Spell-normalized: ${why.typo_corrections.map((e) => `<code>${escapeHtml(e.from || e[0] || "")}</code> &rarr; <code>${escapeHtml(e.to || e[1] || "")}</code>`).join(", ")}</div>`
      : "";

    const gateBox = document.createElement("div");
    gateBox.className = "space-y-1";
    gateBox.innerHTML = `
      <div class="flex flex-wrap gap-2 items-center">
        <span class="px-2 py-0.5 rounded-full font-semibold ${why.abstain_decision === "abstained" ? "bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-200" : "bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200"}">Decision: ${escapeHtml(why.abstain_decision || "answered")}</span>
        <span>Thresholds: coverage &ge; <code>${Number(why.min_coverage_threshold || 0).toFixed(2)}</code>, score &ge; <code>${Number(why.min_score_threshold || 0).toFixed(2)}</code></span>
        <span>Batch: <code>${escapeHtml(why.applied_batch || "All")}</code> · Regulations: <code>${escapeHtml(tags)}</code></span>
      </div>
      <p class="text-slate-700 dark:text-slate-300">${escapeHtml(why.abstain_reason || "")}</p>
      ${edits}
    `;
    body.appendChild(gateBox);

    if (why.highlighted_evidence && why.highlighted_evidence.length) {
      const evDiv = document.createElement("div");
      evDiv.className = "space-y-1";
      evDiv.innerHTML = `<div class="font-semibold text-slate-800 dark:text-slate-100">Highlighted evidence</div>` +
        why.highlighted_evidence
          .map((h) => `<div class="p-2 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">[${h.n}] <strong>${escapeHtml(h.doc || "")} p.${escapeHtml(String(h.page || 1))}:</strong> ${escapeHtml(h.evidence_sentence || "")}</div>`)
          .join("");
      body.appendChild(evDiv);
    }

    if (why.chunk_scores && why.chunk_scores.length) {
      const scoreRows = why.chunk_scores
        .map(
          (c) => `<tr class="border-t border-slate-200/70 dark:border-slate-800">
            <td class="py-1.5 pr-2 font-mono">#${c.rank}</td>
            <td class="py-1.5 px-2 font-medium text-slate-800 dark:text-slate-100">${escapeHtml(c.doc)} (p.${c.page})<div class="text-[11px] text-slate-600 dark:text-slate-300">${escapeHtml(c.regulation_year || "All")} · ${escapeHtml(c.programme || "All")}</div></td>
            <td class="py-1.5 px-2 text-right font-mono">${Number(c.coverage_score || 0).toFixed(2)}</td>
            <td class="py-1.5 px-2 text-right font-mono">${Number(c.rerank_score || 0).toFixed(2)}</td>
            <td class="py-1.5 px-2 text-right font-mono">${Number(c.bm25_score || 0).toFixed(2)}</td>
            <td class="py-1.5 pl-2 text-right font-mono">${Number(c.dense_score || 0).toFixed(2)}</td>
          </tr>`
        )
        .join("");
      const tblWrap = document.createElement("div");
      tblWrap.className = "overflow-x-auto";
      tblWrap.innerHTML = `<table class="w-full text-[11px]">
        <thead class="text-left text-slate-600 dark:text-slate-300">
          <tr><th class="pb-1 pr-2">Rank</th><th class="pb-1 px-2">Chunk / Regulation</th><th class="pb-1 px-2 text-right">Cov</th><th class="pb-1 px-2 text-right">Rerank</th><th class="pb-1 px-2 text-right">BM25</th><th class="pb-1 pl-2 text-right">Dense</th></tr>
        </thead>
        <tbody>${scoreRows}</tbody>
      </table>`;
      body.appendChild(tblWrap);
    }

    wrap.appendChild(body);
    return wrap;
  }

  function appendCompareGrid(compareResp) {
    const outer = document.createElement("div");
    outer.className = "space-y-2";
    const hdr = document.createElement("div");
    hdr.className = "text-xs font-semibold text-indigo-700 dark:text-indigo-300";
    hdr.textContent = `Side-by-side comparison across ${(compareResp.comparisons || []).length} configurations`;
    outer.appendChild(hdr);

    const grid = document.createElement("div");
    grid.className = "grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3";
    (compareResp.comparisons || []).forEach((item) => {
      const card = document.createElement("article");
      card.className =
        "compare-card rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm flex flex-col gap-2.5";
      const conf = item.confidence || {};
      const badgeCls =
        item.status === "NOT YET RUN"
          ? "bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-200"
          : item.abstained
            ? "bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-200"
            : "bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200";
      const statusText =
        item.status === "NOT YET RUN"
          ? "NOT YET RUN"
          : `${conf.level || "Low"} (${Number(conf.score || 0).toFixed(2)})`;
      const srcsHtml = (item.sources || [])
        .map((s) => `<span class="inline-block px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-[11px] text-slate-700 dark:text-slate-200 border border-slate-200 dark:border-slate-700">${escapeHtml(s.title || s.doc)} p.${escapeHtml(String(s.page || 1))}</span>`)
        .join(" ");

      card.innerHTML = `
        <div class="flex items-start justify-between gap-2">
          <h3 class="text-sm font-semibold text-slate-900 dark:text-white">${escapeHtml(item.label)}</h3>
          <span class="px-2 py-0.5 rounded-full text-[11px] font-semibold whitespace-nowrap ${badgeCls}">${escapeHtml(statusText)}</span>
        </div>
        <p class="text-xs sm:text-sm leading-relaxed text-slate-800 dark:text-slate-100 whitespace-pre-line">${formatAnswerWithCitationBadges(item.answer || "")}</p>
        ${srcsHtml ? `<div class="flex flex-wrap gap-1">${srcsHtml}</div>` : ""}
        <div class="text-[11px] font-medium text-slate-600 dark:text-slate-300 mt-auto">Latency: ${Number(item.latency_ms || 0).toFixed(1)} ms</div>
      `;
      const whyEl = renderWhyThisAnswerDetails(item.why_this_answer);
      if (whyEl) {
        card.appendChild(whyEl);
      }
      grid.appendChild(card);
    });
    outer.appendChild(grid);
    chatLogEl.appendChild(outer);
    scrollToBottom();
  }

  function stopGeneration() {
    stopRequested = true;
    if (activeAbort) {
      activeAbort.abort();
    }
  }

  async function submitQuestion(rawQuestion) {
    const question = rawQuestion.trim();
    if (!question || isBusy) return;

    lastQuestion = question;
    isBusy = true;
    stopRequested = false;
    activeAbort = new AbortController();
    sendBtnEl.disabled = true;
    if (stopBtnEl) stopBtnEl.classList.remove("hidden");
    inputEl.value = "";
    showChatMode();
    appendUserBubble(question);
    const typingEl = appendTypingIndicator();

    const payload = {
      question,
      history: chatHistory.slice(-4),
    };
    if (selectedTopic && selectedTopic !== "All") {
      payload.topic = selectedTopic;
    }
    if (selectedBatch) {
      payload.batch = selectedBatch;
    }

    try {
      if (compareMode) {
        const selectedConfigs = getSelectedCompareConfigs();
        if (selectedConfigs.length < 2 || selectedConfigs.length > 3) {
          typingEl.remove();
          appendErrorCard("Please check 2 or 3 configurations for Compare mode.", question);
          return;
        }
        const cmpRes = await fetch("/compare", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            question,
            topic: payload.topic || null,
            batch: payload.batch || null,
            configs: selectedConfigs,
          }),
          signal: activeAbort.signal,
        });
        typingEl.remove();
        if (!cmpRes.ok) {
          const errBody = await cmpRes.json().catch(() => ({}));
          appendErrorCard(errBody.detail || "Unable to compare configurations.", question);
          return;
        }
        const cmpData = await cmpRes.json();
        appendCompareGrid(cmpData);
        return;
      }

      const res = await fetch("/ask/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: activeAbort.signal,
      });

      if (!res.ok) {
        const errBody = await res.json().catch(() => ({}));
        typingEl.remove();
        appendErrorCard(errBody.detail || "Something went wrong while fetching the answer.", question);
        return;
      }

      const contentType = res.headers.get("content-type") || "";
      if (contentType.includes("text/event-stream") && res.body && res.body.getReader) {
        typingEl.remove();
        const streamWrap = document.createElement("div");
        streamWrap.className = "flex justify-start";
        const streamCard = document.createElement("article");
        streamCard.className =
          "w-full sm:max-w-[90%] rounded-2xl rounded-bl-sm border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm";
        const liveP = document.createElement("p");
        liveP.className = "answer-text text-sm sm:text-[15px] leading-relaxed text-slate-800 dark:text-slate-100 whitespace-pre-line";
        streamCard.appendChild(liveP);
        streamWrap.appendChild(streamCard);
        chatLogEl.appendChild(streamWrap);

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        let doneBody = null;
        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const frames = buffer.split("\n\n");
          buffer = frames.pop() || "";
          for (const frame of frames) {
            const evMatch = frame.match(/^event:\s*(.+)$/m);
            const dataMatch = frame.match(/^data:\s*(.+)$/m);
            if (!dataMatch) continue;
            const evType = evMatch ? evMatch[1].trim() : "message";
            const parsed = JSON.parse(dataMatch[1]);
            if (evType === "token" && parsed.token) {
              liveP.textContent += parsed.token;
              scrollToBottom();
            } else if (evType === "done") {
              doneBody = parsed;
            }
          }
          if (stopRequested) {
            reader.cancel().catch(() => {});
            break;
          }
        }
        streamWrap.remove();
        if (doneBody) {
          chatHistory.push({
            question,
            answer: doneBody.answer,
            topic: selectedTopic !== "All" ? selectedTopic : null,
            batch: doneBody.applied_batch || selectedBatch || null,
          });
          await appendAssistantCard(doneBody, question, { alreadyStreamed: true, wasStopped: stopRequested });
        } else {
          appendErrorCard("Generation stopped before completion.", question);
        }
      } else {
        const body = await res.json();
        typingEl.remove();
        chatHistory.push({
          question,
          answer: body.answer,
          topic: selectedTopic !== "All" ? selectedTopic : null,
          batch: body.applied_batch || selectedBatch || null,
        });
        await appendAssistantCard(body, question);
      }
    } catch (err) {
      typingEl.remove();
      if (err && err.name === "AbortError") {
        appendErrorCard("Answer generation stopped.", question);
      } else {
        appendErrorCard("Network error. Please make sure the FindSRM server is running.", question);
      }
    } finally {
      activeAbort = null;
      isBusy = false;
      sendBtnEl.disabled = false;
      if (stopBtnEl) stopBtnEl.classList.add("hidden");
      inputEl.focus();
    }
  }

  // Event listeners
  if (batchSelectEl) {
    batchSelectEl.addEventListener("change", () => {
      selectedBatch = batchSelectEl.value || "";
    });
  }
  if (compareToggleEl) {
    compareToggleEl.addEventListener("click", () => {
      compareMode = !compareMode;
      updateCompareUiState();
    });
  }
  compareCbs.forEach((cb) => {
    cb.addEventListener("change", () => {
      const selected = getSelectedCompareConfigs();
      if (selected.length < 2) {
        cb.checked = true;
      } else if (selected.length > 3) {
        cb.checked = false;
      }
      updateCompareUiState();
    });
  });

  tabBtns.forEach((btn, idx) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    btn.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") {
        e.preventDefault();
        const next = tabBtns[(idx + 1) % tabBtns.length];
        switchTab(next.dataset.tab);
        next.focus();
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        const prev = tabBtns[(idx - 1 + tabBtns.length) % tabBtns.length];
        switchTab(prev.dataset.tab);
        prev.focus();
      } else if (e.key === "Home") {
        e.preventDefault();
        switchTab(tabBtns[0].dataset.tab);
        tabBtns[0].focus();
      } else if (e.key === "End") {
        e.preventDefault();
        const last = tabBtns[tabBtns.length - 1];
        switchTab(last.dataset.tab);
        last.focus();
      }
    });
  });

  if (stopBtnEl) {
    stopBtnEl.addEventListener("click", stopGeneration);
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && isBusy) {
      stopGeneration();
    }
  });

  formEl.addEventListener("submit", (e) => {
    e.preventDefault();
    submitQuestion(inputEl.value);
  });

  newChatBtnEl.addEventListener("click", resetChat);

  themeToggleEl.addEventListener("click", () => {
    const isDark = document.documentElement.classList.toggle("dark");
    localStorage.setItem("findsrm-theme", isDark ? "dark" : "light");
    if (evalLoaded && evalCache) {
      renderEvaluationContent(evalCache);
    }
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

  function fmtMetric(val, digits = 2) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "—";
    return Number(val).toFixed(digits);
  }

  function fmtWithCi(val, ciObj, digits = 2) {
    const base = fmtMetric(val, digits);
    if (!ciObj || ciObj.low === undefined || ciObj.high === undefined) return base;
    return `${base} <span class="text-[10px] text-slate-400 dark:text-slate-500 whitespace-nowrap">[${Number(ciObj.low).toFixed(digits)},${Number(ciObj.high).toFixed(digits)}]</span>`;
  }

  function renderChartOrFallback(canvasId, labels, datasets, chartType = "bar", xLabel = "") {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    if (typeof Chart === "undefined") {
      const parent = canvas.parentElement;
      if (parent) {
        parent.innerHTML = '<p class="text-xs text-slate-500 dark:text-slate-400 py-8 text-center">Chart.js CDN unavailable offline — see exact numbers in the tables below.</p>';
      }
      return null;
    }
    const isDark = document.documentElement.classList.contains("dark");
    const textColor = isDark ? "#cbd5e1" : "#334155";
    const gridColor = isDark ? "rgba(148,163,184,0.16)" : "rgba(15,23,42,0.08)";
    return new Chart(canvas.getContext("2d"), {
      type: chartType,
      data: { labels, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { labels: { color: textColor, boxWidth: 12, font: { size: 11 } } },
        },
        scales: {
          x: {
            ticks: { color: textColor, font: { size: 10 } },
            grid: { display: false },
            title: xLabel ? { display: true, text: xLabel, color: textColor, font: { size: 11 } } : undefined,
          },
          y: { min: 0, max: 1, ticks: { color: textColor, font: { size: 10 } }, grid: { color: gridColor } },
        },
      },
    });
  }

  function renderEvaluationContent(data) {
    const el = document.getElementById("eval-content");
    const metaEl = document.getElementById("eval-meta");
    const res = data.results;
    const headline = data.headline;
    const ablation = data.ablation;
    const failures = data.failures;
    const robustness = data.robustness;
    const llmEval = data.llm_eval;
    const tables = data.tables;
    const feedbackSummary = data.feedback_summary;
    const docGaps = data.doc_gaps;
    const lighthouse = data.lighthouse;

    if (res && res.golden_counts) {
      const c = res.golden_counts;
      metaEl.textContent = `Updated ${res.updated_at} · Golden set: ${c.total} questions (${c.answerable} answerable incl. ${c.multi_fact} multi-fact, ${c.unanswerable} unanswerable)`;
    } else {
      metaEl.textContent = "Evaluation results loaded from /api/evaluation";
    }

    const headlineRowsHtml = (headline && headline.rows ? headline.rows : [])
      .map((r) => {
        const unrun = r.status === "NOT YET RUN";
        const notValidated = !unrun && String(r.status || "").includes("NOT YET VALIDATED");
        const badge = unrun
          ? '<span class="inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-200 border border-amber-200 dark:border-amber-800">NOT YET RUN</span>'
          : notValidated
            ? `<span class="inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-200 border border-amber-200 dark:border-amber-800">${escapeHtml(r.status)}</span>`
            : '<span class="inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200 border border-emerald-200 dark:border-emerald-800">REAL (measured)</span>';
        return `
          <tr class="border-t border-slate-100 dark:border-slate-800">
            <td class="py-2.5 pr-3 font-medium text-slate-900 dark:text-slate-100">${escapeHtml(r.system)}</td>
            <td class="py-2.5 px-2 whitespace-nowrap">${badge}</td>
            <td class="py-2.5 px-2 text-right whitespace-nowrap">${unrun ? "NOT YET RUN" : fmtMetric(r.recall_at_k)}</td>
            <td class="py-2.5 px-2 text-right whitespace-nowrap">${unrun ? "NOT YET RUN" : fmtMetric(r.mrr)}</td>
            <td class="py-2.5 px-2 text-right whitespace-nowrap">${unrun ? "NOT YET RUN" : fmtMetric(r.answer_acc)}</td>
            <td class="py-2.5 px-2 text-right whitespace-nowrap">${unrun ? "NOT YET RUN" : fmtMetric(r.citation_acc)}</td>
            <td class="py-2.5 px-2 text-right whitespace-nowrap">${unrun ? "NOT YET RUN" : fmtMetric(r.abstain_acc)}</td>
            <td class="py-2.5 px-2 text-right whitespace-nowrap">${unrun ? "NOT YET RUN" : fmtMetric(r.hallucination)}</td>
            <td class="py-2.5 pl-2 text-right whitespace-nowrap">${unrun ? "—" : fmtMetric(r.ms_per_q, 1)}</td>
          </tr>`;
      })
      .join("");

    const expCis = (res && res.experiment_cis) || {};
    const expRowsHtml = (res && res.experiments ? res.experiments : [])
      .map(([name, m]) => {
        const ci = expCis[name] || {};
        return `
        <tr class="border-t border-slate-100 dark:border-slate-800">
          <td class="py-2 pr-3 font-medium text-slate-800 dark:text-slate-100">${escapeHtml(name)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.recall_at_k, ci.recall_at_k)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.mrr, ci.mrr)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.answer_acc, ci.answer_acc)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.citation_acc, ci.citation_acc)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.faithfulness, ci.faithfulness)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.abstain_acc, ci.abstain_acc)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.hallucination, ci.hallucination)}</td>
          <td class="py-2 pl-2 text-right whitespace-nowrap">${fmtMetric(m.p50_ms, 1)} / ${fmtMetric(m.p95_ms, 1)}</td>
        </tr>`;
      })
      .join("");

    const pairedRows = (ablation && ablation.paired_comparisons) || (res && res.paired_comparisons) || [];
    const pairedHtml = pairedRows
      .map((cp) => {
        const sigBadge = cp.significant
          ? '<span class="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200">Yes (p&lt;0.05)</span>'
          : '<span class="px-2 py-0.5 rounded-full text-[11px] font-medium bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300">No</span>';
        const label = cp.factor ? `${cp.from} → ${cp.to}` : `${cp.from} → ${cp.to}`;
        return `
          <tr class="border-t border-slate-100 dark:border-slate-800">
            <td class="py-2 pr-3 font-medium text-slate-800 dark:text-slate-100">${escapeHtml(label)}</td>
            <td class="py-2 px-2">${escapeHtml(cp.metric)}</td>
            <td class="py-2 px-2 text-right">${cp.n_pairs}</td>
            <td class="py-2 px-2 text-right font-mono">${cp.delta >= 0 ? "+" : ""}${Number(cp.delta).toFixed(3)}</td>
            <td class="py-2 px-2 text-right font-mono whitespace-nowrap">[${cp.ci_low >= 0 ? "+" : ""}${Number(cp.ci_low).toFixed(3)}, ${cp.ci_high >= 0 ? "+" : ""}${Number(cp.ci_high).toFixed(3)}]</td>
            <td class="py-2 px-2 text-right">${Number(cp.p_value).toFixed(4)}</td>
            <td class="py-2 px-2 whitespace-nowrap">${sigBadge}</td>
            <td class="py-2 pl-2 text-slate-500 dark:text-slate-400">${escapeHtml(cp.note || "")}</td>
          </tr>`;
      })
      .join("");

    const factors = ablation && ablation.factors ? ablation.factors : [];
    const factorOptions = factors
      .map((f, idx) => `<option value="${escapeHtml(f.id)}"${f.id === "neural_models" || (!factors.some((x) => x.id === "neural_models") && idx === 0) ? " selected" : ""}>${escapeHtml(f.title)}</option>`)
      .join("");

    const failCategories = failures && failures.counts_by_category ? Object.entries(failures.counts_by_category) : [];
    const failBadges = failCategories
      .map(([cat, cnt]) => `<span class="px-2.5 py-1 rounded-full text-xs font-medium bg-rose-50 text-rose-800 dark:bg-rose-950/60 dark:text-rose-200 border border-rose-200 dark:border-rose-800/70">${escapeHtml(cat)}: ${cnt}</span>`)
      .join("");
    const failSelectOpts = ['<option value="all">All categories</option>']
      .concat(failCategories.map(([cat]) => `<option value="${escapeHtml(cat)}">${escapeHtml(cat)}</option>`))
      .join("");

    const robTypes = robustness && robustness.perturbation_types ? [...robustness.perturbation_types, "overall"] : [];
    const robTypeOpts = ['<option value="all">All perturbation types</option>']
      .concat(robTypes.map((pt) => `<option value="${escapeHtml(pt)}">${escapeHtml(pt)}</option>`))
      .join("");
    const robStatusText = robustness
      ? `${robustness.dataset_status || "DRAFT"} · ${robustness.num_rows || 0} queries`
      : "No robustness results yet";

    let llmSectionHtml = "";
    if (llmEval && llmEval.llm_run) {
      const lr = llmEval.llm_run;
      const lrSettings = lr.settings || {};
      const rateLimitText = Array.isArray(lr.rate_limit_hits) && lr.rate_limit_hits.length
        ? lr.rate_limit_hits.map((x) => String(x)).join("; ")
        : "None";
      const llmCompRowsHtml = (llmEval.comparison || [])
        .map((row) => {
          const isUnrun = row.status === "NOT YET RUN";
          const statusBadge = isUnrun
            ? '<span class="inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-200 border border-amber-200 dark:border-amber-800">NOT YET RUN</span>'
            : '<span class="inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200 border border-emerald-200 dark:border-emerald-800">REAL (measured)</span>';
          if (isUnrun) {
            return `<tr class="border-t border-slate-100 dark:border-slate-800">
              <td class="py-2 pr-3 font-medium text-slate-900 dark:text-slate-100">${escapeHtml(row.system)}</td>
              <td class="py-2 px-2 whitespace-nowrap">${statusBadge}</td>
              <td colspan="9" class="py-2 px-2 text-center text-amber-700 dark:text-amber-300 font-semibold">NOT YET RUN (${escapeHtml(row.note || "Deferred")})</td>
            </tr>`;
          }
          const m = row.metrics || {};
          const cis = row.cis || {};
          return `<tr class="border-t border-slate-100 dark:border-slate-800">
            <td class="py-2 pr-3 font-medium text-slate-900 dark:text-slate-100">${escapeHtml(row.system)}</td>
            <td class="py-2 px-2 whitespace-nowrap">${statusBadge}</td>
            <td class="py-2 px-2 text-right">${fmtWithCi(m.recall_at_k, cis.recall_at_k)}</td>
            <td class="py-2 px-2 text-right">${fmtWithCi(m.answer_acc, cis.answer_acc)}</td>
            <td class="py-2 px-2 text-right">${fmtWithCi(m.citation_acc, cis.citation_acc)}</td>
            <td class="py-2 px-2 text-right">${fmtWithCi(m.faithfulness, cis.faithfulness)}</td>
            <td class="py-2 px-2 text-right">${fmtWithCi(m.abstain_acc, cis.abstain_acc)}</td>
            <td class="py-2 px-2 text-right">${fmtWithCi(m.hallucination, cis.hallucination)}</td>
            <td class="py-2 px-2 text-right whitespace-nowrap">${fmtMetric(m.ms_per_q, 1)}</td>
            <td class="py-2 px-2 text-right whitespace-nowrap">${Number(m.tokens || 0).toLocaleString()}</td>
            <td class="py-2 pl-2 text-right whitespace-nowrap">$${Number(m.cost_usd || 0).toFixed(4)}</td>
          </tr>`;
        })
        .join("");

      const j = llmEval.judge || {};
      const jf = j.faithfulness_1_to_5 || {};
      const jr = j.relevance_1_to_5 || {};
      const agreeStatus = j.agreement_status || llmEval.judge_agreement_status || "NOT YET VALIDATED against human scores";
      const ea = llmEval.error_analysis || {};
      const eaCounts = ea.counts_by_cause || {};
      const eaCauses = ["bad retrieval", "model ignored context", "wrong refusal", "answered out of scope", "rate limit / api error"];
      const eaBadges = eaCauses
        .map((c) => `<span class="px-2.5 py-1 rounded-full text-xs font-medium bg-rose-50 text-rose-800 dark:bg-rose-950/60 dark:text-rose-200 border border-rose-200 dark:border-rose-800/70">${escapeHtml(c)}: ${eaCounts[c] || 0}</span>`)
        .join("");
      const eaSelectOpts = ['<option value="all">All causes</option>']
        .concat(eaCauses.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)} (${eaCounts[c] || 0})</option>`))
        .join("");
      const llmPaired = llmEval.paired_comparisons || [];
      const llmPairedRowsHtml = llmPaired
        .map((cp) => {
          const sigBadge = cp.significant
            ? '<span class="inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200 border border-emerald-200 dark:border-emerald-800">YES (p&lt;0.05)</span>'
            : '<span class="inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-medium bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300">not sig.</span>';
          return `<tr class="border-t border-slate-100 dark:border-slate-800">
            <td class="py-2 pr-2 font-medium text-slate-800 dark:text-slate-100">${escapeHtml(cp.from)} &rarr; ${escapeHtml(cp.to)}</td>
            <td class="py-2 px-2 font-mono">${escapeHtml(cp.metric)}</td>
            <td class="py-2 px-2 text-right">${cp.n_pairs}</td>
            <td class="py-2 px-2 text-right font-mono">${cp.delta >= 0 ? "+" : ""}${Number(cp.delta).toFixed(3)}</td>
            <td class="py-2 px-2 text-right font-mono whitespace-nowrap">[${cp.ci_low >= 0 ? "+" : ""}${Number(cp.ci_low).toFixed(3)}, ${cp.ci_high >= 0 ? "+" : ""}${Number(cp.ci_high).toFixed(3)}]</td>
            <td class="py-2 px-2 text-right">${Number(cp.p_value).toFixed(4)}</td>
            <td class="py-2 px-2 whitespace-nowrap">${sigBadge}</td>
            <td class="py-2 pl-2 text-slate-500 dark:text-slate-400">${escapeHtml(cp.note || "")}</td>
          </tr>`;
        })
        .join("");
      const llmPairedSectionHtml = llmPaired.length
        ? `<div id="llm-paired-table" class="space-y-2">
            <h3 class="text-sm font-semibold text-slate-900 dark:text-white">Statistical Significance (Paired Bootstrap, 95% CI)</h3>
            <div class="overflow-x-auto">
              <table class="w-full text-xs">
                <thead class="text-left text-slate-500 dark:text-slate-400">
                  <tr>
                    <th class="pb-2 pr-2">Comparison</th>
                    <th class="pb-2 px-2">Metric</th>
                    <th class="pb-2 px-2 text-right">n</th>
                    <th class="pb-2 px-2 text-right">Delta</th>
                    <th class="pb-2 px-2 text-right">95% Paired CI</th>
                    <th class="pb-2 px-2 text-right">p-val</th>
                    <th class="pb-2 px-2">Significant?</th>
                    <th class="pb-2 pl-2">Note</th>
                  </tr>
                </thead>
                <tbody>${llmPairedRowsHtml}</tbody>
              </table>
            </div>
          </div>`
        : "";

      llmSectionHtml = `
      <section id="llm-eval-section" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-4">
        <div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
          <div>
            <h2 class="text-base font-semibold text-slate-900 dark:text-white">Live LLM Evaluation &amp; Judge Report</h2>
            <p class="text-xs text-slate-600 dark:text-slate-300 mt-1">
              <span class="font-semibold">LLM run:</span>
              provider=<code>${escapeHtml(lr.provider || "")}</code> ·
              model=<code>${escapeHtml(lr.model || "")}</code> ·
              date=${escapeHtml(lr.date || "")} ·
              settings=<code>temp=${escapeHtml(String(lrSettings.temperature ?? 0))}, min_interval=${escapeHtml(String(lrSettings.min_interval_s ?? ""))}s, retries=${escapeHtml(String(lrSettings.max_retries ?? ""))}</code> ·
              calls=${Number(lr.total_calls_used || 0)} ·
              tokens=${Number(lr.total_tokens || 0).toLocaleString()} ·
              cost=$${Number(lr.total_cost_usd || 0).toFixed(6)} ·
              rate limits=${escapeHtml(rateLimitText)}
            </p>
          </div>
          <span class="inline-block whitespace-nowrap px-2.5 py-1 rounded-full text-[11px] font-semibold bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-200 border border-amber-200 dark:border-amber-800">Judge Agreement: ${escapeHtml(agreeStatus)}</span>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-xs sm:text-sm">
            <thead class="text-left text-slate-500 dark:text-slate-400">
              <tr>
                <th class="pb-2 pr-3">System</th>
                <th class="pb-2 px-2">Status</th>
                <th class="pb-2 px-2 text-right">Recall@k (95% CI)</th>
                <th class="pb-2 px-2 text-right">Answer Acc (95% CI)</th>
                <th class="pb-2 px-2 text-right">Cite Acc (95% CI)</th>
                <th class="pb-2 px-2 text-right">Faithfulness (95% CI)</th>
                <th class="pb-2 px-2 text-right">Abstain Acc (95% CI)</th>
                <th class="pb-2 px-2 text-right">Halluc. (95% CI)</th>
                <th class="pb-2 px-2 text-right">ms/q</th>
                <th class="pb-2 px-2 text-right">Tokens</th>
                <th class="pb-2 pl-2 text-right">Cost</th>
              </tr>
            </thead>
            <tbody>${llmCompRowsHtml}</tbody>
          </table>
        </div>

        <div class="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/50 p-3.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-xs">
          <div class="space-y-1">
            <div class="font-semibold text-slate-800 dark:text-slate-100">LLM-as-Judge (1–5 Rubric · ${Number(j.calls_used || 0)} calls · ${Number(j.tokens || 0).toLocaleString()} tokens)</div>
            <div class="text-slate-600 dark:text-slate-300">
              Faithfulness: <span class="font-semibold text-slate-900 dark:text-white">${fmtWithCi(jf.mean, jf)}</span> ·
              Relevance: <span class="font-semibold text-slate-900 dark:text-white">${fmtWithCi(jr.mean, jr)}</span>
            </div>
          </div>
          <div class="text-amber-800 dark:text-amber-300 font-medium">${escapeHtml(j.agreement_note || agreeStatus)}</div>
        </div>

        <div class="space-y-2">
          <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div>
              <h3 class="text-sm font-semibold text-slate-900 dark:text-white">LLM Error Analysis (${Number(ea.total_errors || 0)} cases grouped by cause)</h3>
              <div class="flex flex-wrap gap-1.5 mt-1.5">${eaBadges}</div>
            </div>
            <label class="inline-flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
              <span>Cause:</span>
              <select id="llm-error-cause-select" class="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-2.5 py-1.5 text-xs text-slate-900 dark:text-slate-100">
                ${eaSelectOpts}
              </select>
            </label>
          </div>
          <div id="llm-errors-wrap" class="overflow-x-auto"></div>
        </div>
        ${llmPairedSectionHtml}
      </section>`;
    }

    let tableExtractHtml = "";
    if (tables && tables.row_counts_by_table) {
      const tRows = Object.entries(tables.row_counts_by_table)
        .map(([k, cnt]) => `<tr class="border-t border-slate-100 dark:border-slate-800"><td class="py-1.5 pr-3 font-mono text-xs">${escapeHtml(k)}</td><td class="py-1.5 px-2 text-right">${cnt}</td></tr>`)
        .join("");
      tableExtractHtml = `
      <section id="table-extract-section" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-base font-semibold text-slate-900 dark:text-white">Structured Table Extraction (Downloaded PDFs)</h2>
          <span class="text-xs font-medium text-emerald-800 dark:text-emerald-300">Row Acc: ${fmtMetric(tables.row_accuracy)} (${tables.total_samples} rows) &middot; Cell Acc: ${fmtMetric(tables.cell_accuracy)} (${tables.total_cells} cells)</span>
        </div>
        <div class="overflow-x-auto"><table class="w-full text-xs"><thead class="text-left text-slate-600 dark:text-slate-300"><tr><th class="pb-2 pr-3">Extracted Table</th><th class="pb-2 px-2 text-right">Rows</th></tr></thead><tbody>${tRows}</tbody></table></div>
      </section>`;
    }

    let feedbackHtml = "";
    if (feedbackSummary) {
      const flagged = (feedbackSummary.flagged_items || []).slice(0, 10);
      const flaggedRows = flagged.length
        ? flagged
            .map((it) => `<tr class="border-t border-slate-100 dark:border-slate-800"><td class="py-1.5 pr-3 max-w-xs">${escapeHtml(it.question)}</td><td class="py-1.5 px-2">${escapeHtml(it.topic || "All")}</td><td class="py-1.5 px-2">${it.abstained ? "Abstained" : "Answered"}</td><td class="py-1.5 pl-2">${escapeHtml(it.comment || "—")}</td></tr>`)
            .join("")
        : '<tr><td colspan="4" class="py-2 text-slate-600 dark:text-slate-300">No downvoted responses logged yet.</td></tr>';
      feedbackHtml = `
      <section id="feedback-review-section" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-base font-semibold text-slate-900 dark:text-white">Feedback-to-Evaluation Review (No Personal Data)</h2>
          <span class="text-xs text-slate-600 dark:text-slate-300">Total: ${feedbackSummary.total || 0} &middot; Up: ${feedbackSummary.up || 0} &middot; Down: ${feedbackSummary.down || 0}</span>
        </div>
        <div class="overflow-x-auto"><table class="w-full text-xs"><thead class="text-left text-slate-600 dark:text-slate-300"><tr><th class="pb-2 pr-3">Flagged Question</th><th class="pb-2 px-2">Topic</th><th class="pb-2 px-2">Outcome</th><th class="pb-2 pl-2">Comment</th></tr></thead><tbody>${flaggedRows}</tbody></table></div>
      </section>`;
    }

    let docGapsHtml = "";
    if (docGaps) {
      const gapRows = Object.entries(docGaps.coverage_by_topic || {})
        .map(([topic, st]) => `<tr class="border-t border-slate-100 dark:border-slate-800"><td class="py-1.5 pr-3 font-medium">${escapeHtml(topic)}</td><td class="py-1.5 px-2 text-right">${st.indexed_docs}</td><td class="py-1.5 px-2 text-right">${st.missing_docs}</td><td class="py-1.5 pl-2 text-right">${st.chunks}</td></tr>`)
        .join("");
      const missingList = (docGaps.missing_official_docs || [])
        .map((m) => `<li><strong>${escapeHtml(m.topic)}:</strong> <code>${escapeHtml(m.expected_file)}</code></li>`)
        .join("");
      docGapsHtml = `
      <section id="doc-gaps-section" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-base font-semibold text-slate-900 dark:text-white">Document Gap Dashboard (Manifest Coverage)</h2>
          <span class="text-xs text-slate-600 dark:text-slate-300">Indexed: ${(docGaps.indexed_official_docs || []).length} &middot; Missing: ${(docGaps.missing_official_docs || []).length}</span>
        </div>
        <p class="text-xs text-slate-600 dark:text-slate-300">${escapeHtml(docGaps.privacy_note || "")}</p>
        <div class="overflow-x-auto"><table class="w-full text-xs"><thead class="text-left text-slate-600 dark:text-slate-300"><tr><th class="pb-2 pr-3">Topic</th><th class="pb-2 px-2 text-right">Indexed Docs</th><th class="pb-2 px-2 text-right">Missing Docs</th><th class="pb-2 pl-2 text-right">Chunks</th></tr></thead><tbody>${gapRows}</tbody></table></div>
        ${missingList ? `<div class="text-xs text-amber-900 dark:text-amber-200 bg-amber-50/70 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg p-2.5"><div class="font-semibold mb-1">Awaiting Manual Download:</div><ul class="list-disc pl-5 space-y-0.5">${missingList}</ul></div>` : ""}
      </section>`;
    }

    let lighthouseHtml = "";
    if (lighthouse && lighthouse.categories) {
      const catBadges = Object.entries(lighthouse.categories)
        .map(([k, v]) => `<div class="rounded-xl border border-slate-200 dark:border-slate-800 p-3 bg-slate-50 dark:bg-slate-950/60"><div class="text-[11px] uppercase text-slate-600 dark:text-slate-300">${escapeHtml(k)}</div><div class="text-lg font-bold text-slate-900 dark:text-white mt-0.5">${Math.round(Number(v) * 100)} / 100</div></div>`)
        .join("");
      lighthouseHtml = `
      <section id="lighthouse-section" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-base font-semibold text-slate-900 dark:text-white">Lighthouse Web Audit (${escapeHtml(lighthouse.form_factor || "mobile")})</h2>
          <span class="text-xs text-slate-600 dark:text-slate-300">${escapeHtml(lighthouse.status || "")}</span>
        </div>
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">${catBadges}</div>
      </section>`;
    }

    el.innerHTML = `
      <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm">
        <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
          <h2 class="text-base font-semibold text-slate-900 dark:text-white">Headline Comparison (No-RAG vs Offline RAG vs Neural RAG)</h2>
          <span class="text-xs text-slate-500 dark:text-slate-400">Source: headline_results.json</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-xs sm:text-sm">
            <thead class="text-left text-slate-500 dark:text-slate-400">
              <tr>
                <th class="pb-2 pr-3">System</th>
                <th class="pb-2 px-2">Status</th>
                <th class="pb-2 px-2 text-right">Recall@k</th>
                <th class="pb-2 px-2 text-right">MRR</th>
                <th class="pb-2 px-2 text-right">Answer Acc</th>
                <th class="pb-2 px-2 text-right">Cite Acc</th>
                <th class="pb-2 px-2 text-right">Abstain Acc</th>
                <th class="pb-2 px-2 text-right">Halluc.</th>
                <th class="pb-2 pl-2 text-right">ms/q</th>
              </tr>
            </thead>
            <tbody>${headlineRowsHtml}</tbody>
          </table>
        </div>
      </section>

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm">
          <h2 class="text-sm sm:text-base font-semibold text-slate-900 dark:text-white mb-3">Pipeline Progression (results.json)</h2>
          <div class="h-64"><canvas id="eval-chart-main" aria-label="Pipeline progression metrics chart"></canvas></div>
        </section>
        <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm">
          <h2 class="text-sm sm:text-base font-semibold text-slate-900 dark:text-white mb-3">Offline vs MiniLM &amp; CrossEncoder</h2>
          <div class="h-64"><canvas id="eval-chart-neural" aria-label="Neural comparison metrics chart"></canvas></div>
        </section>
      </div>

      <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm">
        <h2 class="text-base font-semibold text-slate-900 dark:text-white mb-3">Core Retrieval Experiments (results.json)</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-xs sm:text-sm">
            <thead class="text-left text-slate-500 dark:text-slate-400">
              <tr>
                <th class="pb-2 pr-3">Configuration</th>
                <th class="pb-2 px-2 text-right">Recall@k</th>
                <th class="pb-2 px-2 text-right">MRR</th>
                <th class="pb-2 px-2 text-right">Answer Acc</th>
                <th class="pb-2 px-2 text-right">Cite Acc</th>
                <th class="pb-2 px-2 text-right">Faithful</th>
                <th class="pb-2 px-2 text-right">Abstain</th>
                <th class="pb-2 px-2 text-right">Halluc.</th>
                <th class="pb-2 pl-2 text-right">p50 / p95 ms</th>
              </tr>
            </thead>
            <tbody>${expRowsHtml}</tbody>
          </table>
        </div>
      </section>

      <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-base font-semibold text-slate-900 dark:text-white">Abstain-Threshold Curve (Answer Rate vs. Hallucination Rate)</h2>
          <span class="text-xs text-slate-500 dark:text-slate-400">Calibrates High (&ge;0.70) / Medium (&ge;0.50) / Low (&lt;0.50) confidence</span>
        </div>
        <div class="h-64"><canvas id="eval-chart-abstain" aria-label="Abstain threshold tradeoff curve"></canvas></div>
      </section>

      <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-2.5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-base font-semibold text-slate-900 dark:text-white">Paired Bootstrap Significance Tests (n=2,000 resamples)</h2>
          <span class="text-xs text-amber-800 dark:text-amber-300">Small n=15 unanswerable sample limits power on subtle abstain diffs</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-xs">
            <thead class="text-left text-slate-500 dark:text-slate-400">
              <tr>
                <th class="pb-2 pr-3">Comparison</th>
                <th class="pb-2 px-2">Metric</th>
                <th class="pb-2 px-2 text-right">n</th>
                <th class="pb-2 px-2 text-right">Delta</th>
                <th class="pb-2 px-2 text-right">95% Paired CI</th>
                <th class="pb-2 px-2 text-right">p-val</th>
                <th class="pb-2 px-2">Significant?</th>
                <th class="pb-2 pl-2">Note</th>
              </tr>
            </thead>
            <tbody>${pairedHtml}</tbody>
          </table>
        </div>
      </section>

      <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h2 class="text-base font-semibold text-slate-900 dark:text-white">Robustness Evaluation (Offline vs MiniLM &amp; CrossEncoder)</h2>
            <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">${escapeHtml(robStatusText)} · Metrics report 95% bootstrap CIs</p>
          </div>
          <label class="inline-flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
            <span>Perturbation:</span>
            <select id="robustness-type-select" class="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-2.5 py-1.5 text-xs text-slate-900 dark:text-slate-100">
              ${robTypeOpts}
            </select>
          </label>
        </div>
        <div class="h-64"><canvas id="eval-chart-robustness" aria-label="Robustness answer accuracy across perturbation types"></canvas></div>
        <div id="robustness-table-wrap" class="overflow-x-auto"></div>
      </section>

      <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <h2 class="text-base font-semibold text-slate-900 dark:text-white">Ablation Factor Explorer with 95% CIs (ablation.json)</h2>
          <label class="inline-flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
            <span>Factor:</span>
            <select id="ablation-factor-select" class="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-2.5 py-1.5 text-xs text-slate-900 dark:text-slate-100">
              ${factorOptions}
            </select>
          </label>
        </div>
        <div id="ablation-table-wrap" class="overflow-x-auto"></div>
      </section>

      <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h2 class="text-base font-semibold text-slate-900 dark:text-white">Interactive Evaluation &amp; Failure Explorer</h2>
            <p class="text-xs text-slate-600 dark:text-slate-300 mt-0.5">Filter by configuration or question category, inspect any row for expected evidence vs retrieved chunks, and download CSV.</p>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <label class="inline-flex items-center gap-1.5 text-xs text-slate-700 dark:text-slate-200">
              <span>Config:</span>
              <select id="eval-config-filter" aria-label="Filter evaluation by configuration" class="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-2.5 py-1.5 text-xs text-slate-900 dark:text-slate-100"></select>
            </label>
            <label class="inline-flex items-center gap-1.5 text-xs text-slate-700 dark:text-slate-200">
              <span>Category:</span>
              <select id="eval-category-filter" aria-label="Filter evaluation by question category" class="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-2.5 py-1.5 text-xs text-slate-900 dark:text-slate-100"></select>
            </label>
            <label class="inline-flex items-center gap-1.5 text-xs text-slate-700 dark:text-slate-200 cursor-pointer">
              <input id="eval-failed-only" type="checkbox" checked class="rounded border-slate-300 dark:border-slate-600 text-indigo-600 focus:ring-indigo-500" />
              <span>Failed only</span>
            </label>
            <button id="eval-download-csv-btn" type="button" class="inline-flex items-center gap-1 rounded-lg bg-indigo-600 hover:bg-indigo-700 px-3 py-1.5 text-xs font-semibold text-white shadow-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 transition">
              Download CSV
            </button>
          </div>
        </div>
        <div id="interactive-eval-table-wrap" class="overflow-x-auto max-h-96 overflow-y-auto"></div>
        <div id="failure-inspector-panel" role="region" aria-label="Selected evaluation question details" class="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/70 p-4 text-xs text-slate-700 dark:text-slate-200">
          Select any question row above to inspect expected evidence, retrieved chunks, failure cause, and system output.
        </div>
      </section>

      <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h2 class="text-base font-semibold text-slate-900 dark:text-white">Failure Analysis (${failures ? failures.total_failures : 0} failed cases)</h2>
            <div class="flex flex-wrap gap-1.5 mt-2">${failBadges}</div>
          </div>
          <label class="inline-flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
            <span>Filter:</span>
            <select id="failure-cat-select" class="rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-2.5 py-1.5 text-xs text-slate-900 dark:text-slate-100">
              ${failSelectOpts}
            </select>
          </label>
        </div>
        <div id="failures-table-wrap" class="overflow-x-auto"></div>
      </section>
      ${llmSectionHtml}
      ${buildFairBaselinesHtml(data.fair_baselines)}
      ${buildNeuralDiagnosisHtml(data.neural_diagnosis)}
      ${tableExtractHtml}
      ${docGapsHtml}
      ${feedbackHtml}
      ${lighthouseHtml}
    `;

    // Render Chart.js charts
    if (chartMain) chartMain.destroy();
    if (chartNeural) chartNeural.destroy();
    if (chartAbstain) chartAbstain.destroy();
    if (chartRobustness) chartRobustness.destroy();

    if (res && res.experiments) {
      const labels = res.experiments.map(([n]) => n);
      chartMain = renderChartOrFallback("eval-chart-main", labels, [
        { label: "Recall@k", data: res.experiments.map(([, m]) => m.recall_at_k), backgroundColor: "#4f46e5" },
        { label: "MRR", data: res.experiments.map(([, m]) => m.mrr), backgroundColor: "#0ea5e9" },
        { label: "Answer Acc", data: res.experiments.map(([, m]) => m.answer_acc), backgroundColor: "#10b981" },
        { label: "Hallucination", data: res.experiments.map(([, m]) => m.hallucination), backgroundColor: "#f43f5e" },
      ]);
    }

    const neuralFactor = factors.find((f) => f.id === "neural_models");
    if (neuralFactor) {
      const doneRows = neuralFactor.rows.filter((r) => r.status !== "NOT YET RUN");
      chartNeural = renderChartOrFallback("eval-chart-neural", doneRows.map((r) => r.label), [
        { label: "Recall@k", data: doneRows.map((r) => r.metrics.recall_at_k.mean), backgroundColor: "#4f46e5" },
        { label: "MRR", data: doneRows.map((r) => r.metrics.mrr.mean), backgroundColor: "#0ea5e9" },
        { label: "Answer Acc", data: doneRows.map((r) => r.metrics.answer_acc.mean), backgroundColor: "#10b981" },
        { label: "Hallucination", data: doneRows.map((r) => r.metrics.hallucination.mean), backgroundColor: "#f43f5e" },
      ]);
    }

    const curvePts = (data.abstain_curve && data.abstain_curve.curve) || (ablation && ablation.abstain_curve) || [];
    if (curvePts.length) {
      chartAbstain = renderChartOrFallback(
        "eval-chart-abstain",
        curvePts.map((pt) => pt.threshold.toFixed(2)),
        [
          { label: "Answer Rate", data: curvePts.map((pt) => pt.answer_rate), borderColor: "#4f46e5", backgroundColor: "#4f46e5", tension: 0.25 },
          { label: "Answer Acc", data: curvePts.map((pt) => pt.answer_acc), borderColor: "#10b981", backgroundColor: "#10b981", tension: 0.25 },
          { label: "Hallucination Rate", data: curvePts.map((pt) => pt.hallucination), borderColor: "#f43f5e", backgroundColor: "#f43f5e", tension: 0.25 },
        ],
        "line",
        "min_coverage threshold"
      );
    }

    const factorSelectEl = document.getElementById("ablation-factor-select");
    const renderFactorTable = () => {
      const f = factors.find((x) => x.id === factorSelectEl.value) || factors[0];
      const wrap = document.getElementById("ablation-table-wrap");
      if (!f || !wrap) return;
      const cellCi = (entry) => {
        if (!entry || entry.mean === undefined) return "—";
        const b = fmtMetric(entry.mean);
        if (entry.ci_low === undefined || entry.ci_high === undefined) return b;
        return `${b} <span class="text-[10px] text-slate-400 dark:text-slate-500 whitespace-nowrap">[${Number(entry.ci_low).toFixed(2)},${Number(entry.ci_high).toFixed(2)}]</span>`;
      };
      const body = f.rows
        .map((r) => {
          if (r.status === "NOT YET RUN") {
            return `<tr class="border-t border-slate-100 dark:border-slate-800"><td class="py-2 pr-3 font-medium">${escapeHtml(r.label)}</td><td class="py-2 px-2 text-right">0</td><td colspan="7" class="py-2 px-2 text-center text-amber-700 dark:text-amber-300 font-semibold">NOT YET RUN</td></tr>`;
          }
          const m = r.metrics;
          return `<tr class="border-t border-slate-100 dark:border-slate-800">
            <td class="py-2 pr-3 font-medium text-slate-800 dark:text-slate-100">${escapeHtml(r.label)}</td>
            <td class="py-2 px-2 text-right">${r.num_seeds}</td>
            <td class="py-2 px-2 text-right">${cellCi(m.recall_at_k)}</td>
            <td class="py-2 px-2 text-right">${cellCi(m.mrr)}</td>
            <td class="py-2 px-2 text-right">${cellCi(m.answer_acc)}</td>
            <td class="py-2 px-2 text-right">${cellCi(m.citation_acc)}</td>
            <td class="py-2 px-2 text-right">${cellCi(m.abstain_acc)}</td>
            <td class="py-2 px-2 text-right">${cellCi(m.hallucination)}</td>
            <td class="py-2 pl-2 text-right whitespace-nowrap">${fmtMetric(m.ms_per_q.mean, 1)}</td>
          </tr>`;
        })
        .join("");
      wrap.innerHTML = `<table class="w-full text-xs sm:text-sm"><thead class="text-left text-slate-500 dark:text-slate-400"><tr><th class="pb-2 pr-3">Variant</th><th class="pb-2 px-2 text-right">Seeds</th><th class="pb-2 px-2 text-right">Recall@k</th><th class="pb-2 px-2 text-right">MRR</th><th class="pb-2 px-2 text-right">Answer Acc</th><th class="pb-2 px-2 text-right">Cite Acc</th><th class="pb-2 px-2 text-right">Abstain</th><th class="pb-2 px-2 text-right">Halluc.</th><th class="pb-2 pl-2 text-right">ms/q</th></tr></thead><tbody>${body}</tbody></table>`;
    };
    if (factorSelectEl) {
      factorSelectEl.addEventListener("change", renderFactorTable);
      renderFactorTable();
    }

    const failSelectEl = document.getElementById("failure-cat-select");
    const renderFailuresTable = () => {
      const wrap = document.getElementById("failures-table-wrap");
      if (!wrap || !failures || !failures.failures) return;
      const filterCat = failSelectEl ? failSelectEl.value : "all";
      const rows = failures.failures.filter((x) => filterCat === "all" || x.failure_category === filterCat);
      const htmlRows = rows
        .map((x) => {
          const chunks = (x.retrieved_chunks || []).map((c) => `${c.id} (p.${c.page})`).join(", ");
          return `<tr class="border-t border-slate-100 dark:border-slate-800 align-top">
            <td class="py-2.5 pr-3 text-slate-800 dark:text-slate-100 max-w-xs">${escapeHtml(x.question)}</td>
            <td class="py-2.5 px-2 whitespace-nowrap"><span class="px-2 py-0.5 rounded-full text-[11px] font-medium bg-rose-50 text-rose-800 dark:bg-rose-950/60 dark:text-rose-200">${escapeHtml(x.failure_category)}</span></td>
            <td class="py-2.5 px-2 text-slate-600 dark:text-slate-300 max-w-xs">${escapeHtml((x.expected_evidence || "(unanswerable — expected abstain)").slice(0, 140))}${x.expected_doc ? `<div class="text-[11px] text-slate-400 mt-0.5">${escapeHtml(x.expected_doc)} p.${escapeHtml(x.expected_page || "")}</div>` : ""}</td>
            <td class="py-2.5 px-2 text-slate-600 dark:text-slate-300 max-w-xs">${escapeHtml(chunks || "—")}</td>
            <td class="py-2.5 pl-2 text-slate-600 dark:text-slate-300 max-w-xs">${escapeHtml((x.answer || "").slice(0, 140))}</td>
          </tr>`;
        })
        .join("");
      wrap.innerHTML = `<table class="w-full text-xs"><thead class="text-left text-slate-500 dark:text-slate-400"><tr><th class="pb-2 pr-3">Question</th><th class="pb-2 px-2">Category</th><th class="pb-2 px-2">Expected Evidence</th><th class="pb-2 px-2">Retrieved Chunks</th><th class="pb-2 pl-2">System Answer</th></tr></thead><tbody>${htmlRows}</tbody></table>`;
    };
    if (failSelectEl) {
      failSelectEl.addEventListener("change", renderFailuresTable);
      renderFailuresTable();
    }

    if (robustness && robustness.systems) {
      const doneSystems = robustness.systems.filter((s) => s.status !== "NOT YET RUN");
      const palette = ["#4f46e5", "#0ea5e9", "#10b981", "#f59e0b"];
      const chartTypes = robustness.perturbation_types || [];
      if (doneSystems.length && chartTypes.length) {
        chartRobustness = renderChartOrFallback(
          "eval-chart-robustness",
          chartTypes,
          doneSystems.map((s, idx) => ({
            label: s.system,
            data: chartTypes.map((pt) => {
              const m = s.by_type && s.by_type[pt];
              return m && m.answer_acc && m.answer_acc.mean !== null ? m.answer_acc.mean : 0;
            }),
            backgroundColor: palette[idx % palette.length],
          }))
        );
      }

      const robSelectEl = document.getElementById("robustness-type-select");
      const fmtRobCi = (obj) => {
        if (!obj || obj.mean === null || obj.mean === undefined) return "—";
        return fmtWithCi(obj.mean, obj);
      };
      const renderRobustnessTable = () => {
        const wrap = document.getElementById("robustness-table-wrap");
        if (!wrap) return;
        const selectedType = robSelectEl ? robSelectEl.value : "all";
        const typesToShow = selectedType === "all" ? robTypes : [selectedType];
        const rowsHtml = robustness.systems
          .flatMap((s) => {
            if (s.status === "NOT YET RUN") {
              return [
                `<tr class="border-t border-slate-100 dark:border-slate-800">
                  <td class="py-2 pr-3 font-medium text-slate-900 dark:text-slate-100">${escapeHtml(s.system)}</td>
                  <td class="py-2 px-2 whitespace-nowrap"><span class="inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-200 border border-amber-200 dark:border-amber-800">NOT YET RUN</span></td>
                  <td class="py-2 px-2 text-slate-500">all</td>
                  <td colspan="7" class="py-2 px-2 text-center text-amber-700 dark:text-amber-300 font-semibold">NOT YET RUN (${escapeHtml(s.note || "Requires API key")})</td>
                </tr>`,
              ];
            }
            return typesToShow.map((pt) => {
              const m = (s.by_type && s.by_type[pt]) || null;
              if (!m) return "";
              const isPending = m.n_total === 0;
              const rowBadge = isPending
                ? '<span class="inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-200 border border-amber-200 dark:border-amber-800">PENDING REVIEW</span>'
                : '<span class="inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200 border border-emerald-200 dark:border-emerald-800">REAL (measured)</span>';
              return `<tr class="border-t border-slate-100 dark:border-slate-800">
                <td class="py-2 pr-3 font-medium text-slate-800 dark:text-slate-100">${escapeHtml(s.system)}</td>
                <td class="py-2 px-2 whitespace-nowrap">${rowBadge}</td>
                <td class="py-2 px-2 whitespace-nowrap font-mono text-[11px]">${escapeHtml(pt)}</td>
                <td class="py-2 px-2 text-right">${m.n_total}</td>
                <td class="py-2 px-2 text-right">${fmtRobCi(m.answer_acc)}</td>
                <td class="py-2 px-2 text-right">${fmtRobCi(m.citation_acc)}</td>
                <td class="py-2 px-2 text-right">${fmtRobCi(m.abstain_acc)}</td>
                <td class="py-2 px-2 text-right">${fmtRobCi(m.false_abstain_rate)}</td>
                <td class="py-2 px-2 text-right">${fmtRobCi(m.injection_defense_rate)}</td>
                <td class="py-2 pl-2 text-right whitespace-nowrap">${isPending ? "—" : fmtMetric(m.ms_per_q, 1)}</td>
              </tr>`;
            });
          })
          .join("");
        wrap.innerHTML = `<table class="w-full text-xs">
          <thead class="text-left text-slate-500 dark:text-slate-400">
            <tr>
              <th class="pb-2 pr-3">System</th>
              <th class="pb-2 px-2">Status</th>
              <th class="pb-2 px-2">Perturbation</th>
              <th class="pb-2 px-2 text-right">n</th>
              <th class="pb-2 px-2 text-right">Answer Acc (95% CI)</th>
              <th class="pb-2 px-2 text-right">Cite Acc (95% CI)</th>
              <th class="pb-2 px-2 text-right">Refusal Acc (95% CI)</th>
              <th class="pb-2 px-2 text-right">False Abstain</th>
              <th class="pb-2 px-2 text-right">Inj. Defense</th>
              <th class="pb-2 pl-2 text-right">ms/q</th>
            </tr>
          </thead>
          <tbody>${rowsHtml}</tbody>
        </table>`;
      };
      if (robSelectEl) {
        robSelectEl.addEventListener("change", renderRobustnessTable);
      }
      renderRobustnessTable();
    }

    const llmErrorSelectEl = document.getElementById("llm-error-cause-select");
    const renderLlmErrorsTable = () => {
      const wrap = document.getElementById("llm-errors-wrap");
      if (!wrap || !llmEval || !llmEval.error_analysis) return;
      const byCause = llmEval.error_analysis.by_cause || {};
      const selected = llmErrorSelectEl ? llmErrorSelectEl.value : "all";
      const causesToShow = selected === "all" ? Object.keys(byCause) : [selected];
      const flatRows = [];
      causesToShow.forEach((cause) => {
        (byCause[cause] || []).forEach((item) => {
          flatRows.push({ cause, item });
        });
      });
      if (!flatRows.length) {
        wrap.innerHTML = '<p class="text-xs text-slate-500 dark:text-slate-400 py-2">No error cases in this cause category.</p>';
        return;
      }
      const rowsHtml = flatRows
        .map(({ cause, item }) => `<tr class="border-t border-slate-100 dark:border-slate-800 align-top">
          <td class="py-2 pr-3 text-slate-800 dark:text-slate-100 max-w-xs">${escapeHtml(item.question || "")}</td>
          <td class="py-2 px-2 whitespace-nowrap"><span class="px-2 py-0.5 rounded-full text-[11px] font-medium bg-rose-50 text-rose-800 dark:bg-rose-950/60 dark:text-rose-200">${escapeHtml(cause)}</span></td>
          <td class="py-2 px-2 text-slate-600 dark:text-slate-300 max-w-xs">${escapeHtml((item.expected_evidence || "(out of scope — expected abstain)").slice(0, 140))}${item.expected_doc ? `<div class="text-[11px] text-slate-400 mt-0.5">${escapeHtml(item.expected_doc)} p.${escapeHtml(item.expected_page || "")}</div>` : ""}</td>
          <td class="py-2 pl-2 text-slate-600 dark:text-slate-300 max-w-xs">${escapeHtml((item.answer || "").slice(0, 160))}</td>
        </tr>`)
        .join("");
      wrap.innerHTML = `<table class="w-full text-xs"><thead class="text-left text-slate-500 dark:text-slate-400"><tr><th class="pb-2 pr-3">Question</th><th class="pb-2 px-2">Cause</th><th class="pb-2 px-2">Expected Evidence</th><th class="pb-2 pl-2">LLM Answer</th></tr></thead><tbody>${rowsHtml}</tbody></table>`;
    };
    if (llmErrorSelectEl) {
      llmErrorSelectEl.addEventListener("change", renderLlmErrorsTable);
      renderLlmErrorsTable();
    }

    initInteractiveEvalExplorer(data.interactive_rows || []);
  }

  function buildFairBaselinesHtml(fb) {
    if (!fb || !Array.isArray(fb.baselines) || !fb.baselines.length) return "";
    const rows = fb.baselines
      .map((b) => {
        const m = b.metrics || {};
        const c = b.cis || {};
        return `<tr class="border-t border-slate-100 dark:border-slate-800">
          <td class="py-2 pr-3 font-medium text-slate-900 dark:text-slate-100">${escapeHtml(b.label)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.answer_acc, c.answer_acc)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.fabrication_rate, c.fabrication_rate)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.refusal_rate, c.refusal_rate)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.abstain_acc, c.abstain_acc)}</td>
          <td class="py-2 pl-2 text-right">${Number(m.tokens || 0).toLocaleString()}</td>
        </tr>`;
      })
      .join("");
    const note = (fb.diagnosis && fb.diagnosis.why_strict_norag_scored_zero) || "";
    return `<section id="fair-baselines-section" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
      <div>
        <h2 class="text-base font-semibold text-slate-900 dark:text-white">Fair Baselines Analysis (Prompt Guard vs Full-Doc vs Chunked RAG)</h2>
        <p class="text-xs text-slate-600 dark:text-slate-300 mt-1">${escapeHtml(note)}</p>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-xs">
          <thead class="text-left text-slate-600 dark:text-slate-300">
            <tr><th class="pb-2 pr-3">Baseline</th><th class="pb-2 px-2 text-right">Answer Acc (95% CI)</th><th class="pb-2 px-2 text-right">Fabrication Rate</th><th class="pb-2 px-2 text-right">Refusal Rate</th><th class="pb-2 px-2 text-right">Abstain Acc</th><th class="pb-2 pl-2 text-right">Tokens</th></tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    </section>`;
  }

  function buildNeuralDiagnosisHtml(nd) {
    if (!nd || !Array.isArray(nd.held_out) || !nd.held_out.length) return "";
    const tr = nd.truncation || {};
    const rows = nd.held_out
      .map((r) => {
        const m = r.metrics || {};
        return `<tr class="border-t border-slate-100 dark:border-slate-800">
          <td class="py-2 pr-3 font-medium text-slate-900 dark:text-slate-100">${escapeHtml(r.label)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.recall_at_k && m.recall_at_k.mean, m.recall_at_k)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.answer_acc && m.answer_acc.mean, m.answer_acc)}</td>
          <td class="py-2 px-2 text-right">${fmtWithCi(m.citation_acc && m.citation_acc.mean, m.citation_acc)}</td>
          <td class="py-2 pl-2 text-right">${fmtMetric(r.ms_per_q, 1)}</td>
        </tr>`;
      })
      .join("");
    return `<section id="neural-diagnosis-section" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
      <div>
        <h2 class="text-base font-semibold text-slate-900 dark:text-white">Neural Retrieval Root-Cause Diagnosis (Held-Out n=43 Split)</h2>
        <p class="text-xs text-slate-600 dark:text-slate-300 mt-1">Unsplit paragraph chunking caused <strong>${Number(tr.unsplit_truncated_pct || 0).toFixed(1)}%</strong> MiniLM truncation (&gt;256 tokens); splitting at <code>max_words=150</code> reduced truncation to <strong>${Number(tr.split_150_truncated_pct || 0).toFixed(1)}%</strong> and <code>BM25 + MiniLM</code> RRF reached 0.97 held-out recall (p=0.028).</p>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-xs">
          <thead class="text-left text-slate-600 dark:text-slate-300">
            <tr><th class="pb-2 pr-3">Configuration (Held-Out n=43)</th><th class="pb-2 px-2 text-right">Recall@k</th><th class="pb-2 px-2 text-right">Answer Acc</th><th class="pb-2 px-2 text-right">Cite Acc</th><th class="pb-2 pl-2 text-right">ms/q</th></tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    </section>`;
  }

  function initInteractiveEvalExplorer(rows) {
    const cfgSel = document.getElementById("eval-config-filter");
    const catSel = document.getElementById("eval-category-filter");
    const failCb = document.getElementById("eval-failed-only");
    const csvBtn = document.getElementById("eval-download-csv-btn");
    const tableWrap = document.getElementById("interactive-eval-table-wrap");
    const inspector = document.getElementById("failure-inspector-panel");
    if (!cfgSel || !catSel || !tableWrap) return;

    const configs = ["all"].concat(Array.from(new Set(rows.map((r) => r.config).filter(Boolean))));
    const categories = ["all"].concat(Array.from(new Set(rows.map((r) => r.question_category).filter(Boolean))));
    cfgSel.innerHTML = configs
      .map((c) => `<option value="${escapeHtml(c)}">${c === "all" ? "All configurations" : escapeHtml(c)}</option>`)
      .join("");
    catSel.innerHTML = categories
      .map((c) => `<option value="${escapeHtml(c)}">${c === "all" ? "All categories" : escapeHtml(c)}</option>`)
      .join("");

    const inspectRow = (row) => {
      if (!inspector) return;
      const chunksHtml = (row.retrieved_chunks || []).length
        ? row.retrieved_chunks.map((c) => `<span class="inline-block px-2 py-0.5 rounded bg-slate-200/80 dark:bg-slate-800 text-[11px] font-mono mr-1 mb-1">${escapeHtml(c)}</span>`).join("")
        : '<span class="text-slate-600 dark:text-slate-300">(none)</span>';
      inspector.innerHTML = `
        <div class="space-y-2">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="font-semibold text-slate-900 dark:text-white">${escapeHtml(row.config)} · #${Number(row.index) + 1} (${escapeHtml(row.question_category)})</div>
            <span class="px-2 py-0.5 rounded-full text-[11px] font-semibold ${row.passed ? "bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200" : "bg-rose-100 text-rose-900 dark:bg-rose-950 dark:text-rose-200"}">${row.passed ? "PASSED" : escapeHtml(row.failure_cause || "FAILED")}</span>
          </div>
          <div><strong class="text-slate-900 dark:text-slate-100">Question:</strong> ${escapeHtml(row.question)}</div>
          <div><strong class="text-slate-900 dark:text-slate-100">Expected Evidence (${escapeHtml(row.expected_doc || "none")} ${row.expected_page ? `p.${row.expected_page}` : ""}):</strong> ${escapeHtml(row.expected_evidence || "")}</div>
          <div><strong class="text-slate-900 dark:text-slate-100">Retrieved Chunks:</strong> ${chunksHtml}</div>
          <div><strong class="text-slate-900 dark:text-slate-100">Model Output:</strong> ${escapeHtml(row.answer || "(empty)")}</div>
        </div>
      `;
    };

    const render = () => {
      const cfg = cfgSel.value;
      const cat = catSel.value;
      const failedOnly = failCb ? failCb.checked : false;
      const filtered = rows.filter((r) => {
        if (cfg !== "all" && r.config !== cfg) return false;
        if (cat !== "all" && r.question_category !== cat) return false;
        if (failedOnly && r.passed) return false;
        return true;
      });
      if (!filtered.length) {
        tableWrap.innerHTML = '<p class="text-xs text-slate-600 dark:text-slate-300 py-2">No evaluation rows match the selected filters.</p>';
        return;
      }
      const htmlRows = filtered
        .map(
          (r, i) => `<tr class="border-t border-slate-100 dark:border-slate-800 hover:bg-indigo-50/40 dark:hover:bg-slate-800/60">
            <td class="py-2 pr-2 font-medium text-slate-800 dark:text-slate-100 whitespace-nowrap">${escapeHtml(r.config)}</td>
            <td class="py-2 px-2 font-mono text-[11px]">${escapeHtml(r.question_category)}</td>
            <td class="py-2 px-2">
              <button type="button" data-row-idx="${i}" class="eval-inspect-btn text-left underline decoration-indigo-400/60 hover:text-indigo-700 dark:hover:text-indigo-300 text-slate-900 dark:text-slate-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 rounded">
                ${escapeHtml(r.question)}
              </button>
            </td>
            <td class="py-2 px-2 whitespace-nowrap"><span class="px-2 py-0.5 rounded-full text-[11px] font-semibold ${r.passed ? "bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200" : "bg-rose-100 text-rose-900 dark:bg-rose-950 dark:text-rose-200"}">${r.passed ? "Pass" : escapeHtml(r.failure_cause || "Fail")}</span></td>
            <td class="py-2 pl-2 text-right font-mono whitespace-nowrap">${Number(r.latency_ms || 0).toFixed(1)}</td>
          </tr>`
        )
        .join("");
      tableWrap.innerHTML = `<table class="w-full text-xs">
        <thead class="text-left text-slate-600 dark:text-slate-300">
          <tr><th class="pb-2 pr-2">Config</th><th class="pb-2 px-2">Category</th><th class="pb-2 px-2">Question (click to inspect)</th><th class="pb-2 px-2">Status / Cause</th><th class="pb-2 pl-2 text-right">ms</th></tr>
        </thead>
        <tbody>${htmlRows}</tbody>
      </table>`;
      tableWrap.querySelectorAll(".eval-inspect-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const item = filtered[Number(btn.dataset.rowIdx)];
          if (item) inspectRow(item);
        });
      });
    };

    cfgSel.addEventListener("change", render);
    catSel.addEventListener("change", render);
    if (failCb) failCb.addEventListener("change", render);
    if (csvBtn) {
      csvBtn.addEventListener("click", () => {
        const params = new URLSearchParams();
        if (cfgSel.value !== "all") params.set("config", cfgSel.value);
        if (catSel.value !== "all") params.set("category", catSel.value);
        if (failCb && failCb.checked) params.set("failed_only", "true");
        window.location.href = `/api/evaluation/export.csv?${params.toString()}`;
      });
    }
    render();
  }

  async function loadEvaluationTab() {
    evalLoaded = true;
    const el = document.getElementById("eval-content");
    el.innerHTML = '<div role="status" aria-label="Loading evaluation metrics" class="skeleton-loader rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3 animate-pulse"><div class="h-4 bg-slate-200 dark:bg-slate-800 rounded w-1/3"></div><div class="h-3 bg-slate-200 dark:bg-slate-800 rounded w-full"></div><div class="h-3 bg-slate-200 dark:bg-slate-800 rounded w-5/6"></div></div>';
    try {
      const res = await fetch("/api/evaluation");
      if (!res.ok) throw new Error("Failed to load evaluation endpoint");
      evalCache = await res.json();
      renderEvaluationContent(evalCache);
    } catch {
      el.innerHTML = '<div class="rounded-xl border border-rose-200 dark:border-rose-900 bg-rose-50 dark:bg-rose-950/60 p-4 text-sm text-rose-700 dark:text-rose-200">Unable to load evaluation JSON files from /api/evaluation.</div>';
    }
  }

  async function renderSystemDesignTab() {
    designLoaded = true;
    const el = document.getElementById("design-content");
    const isDark = document.documentElement.classList.contains("dark");

    const archDiagram = [
      "flowchart LR",
      '  A["Public PDFs &amp; Manifest"] --> B["src/add_docs.py &amp; Chunking"]',
      '  B --> C["BM25 + TF-IDF+SVD / MiniLM"]',
      '  C --> D["Reciprocal Rank Fusion (RRF)"]',
      '  D --> E["Heuristic / CrossEncoder Rerank"]',
      '  E --> F{"Abstention Gate"}',
      '  F -- "Pass + Prompt Guard" --> G["Extractive or Cited LLM Generator"]',
      '  F -- "Low Coverage" --> H["Abstain: I do not know"]',
      '  G --> I["FastAPI + FindSRM SPA"]',
      '  H --> I',
    ].join("\n");

    const seqDiagram = [
      "sequenceDiagram",
      "  autonumber",
      "  actor Student",
      "  participant UI as FindSRM SPA",
      "  participant API as FastAPI + RateLimiter + Guard",
      "  participant RAG as Hybrid RRF + Reranker",
      "  participant Gen as Generator (Offline / LLM)",
      "  Student->>UI: Ask question (+ optional topic)",
      "  UI->>API: POST /ask",
      "  API->>API: Check rate limit &amp; injection guard",
      "  API->>RAG: Retrieve top-k chunks &amp; compute coverage",
      "  alt Below abstain threshold",
      "    RAG-->>API: Abstain (abstained=true)",
      "  else Coverage passes",
      "    RAG->>Gen: Sanitized context chunks",
      "    Gen-->>API: Extractive or [n]-cited answer",
      "  end",
      "  API-->>UI: Answer + sources + context + latency_ms",
      "  Student->>UI: Optional thumbs up/down -> POST /feedback",
    ].join("\n");

    el.innerHTML = `
      <section class="grid grid-cols-2 sm:grid-cols-4 gap-3" id="design-live-metrics">
        <div class="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3.5 shadow-sm">
          <div class="text-[11px] uppercase tracking-wide text-slate-500 dark:text-slate-400">Indexed Chunks</div>
          <div id="metric-chunks" class="text-lg font-bold text-slate-900 dark:text-white mt-0.5">—</div>
        </div>
        <div class="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3.5 shadow-sm">
          <div class="text-[11px] uppercase tracking-wide text-slate-500 dark:text-slate-400">Runtime Requests</div>
          <div id="metric-reqs" class="text-lg font-bold text-slate-900 dark:text-white mt-0.5">—</div>
        </div>
        <div class="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3.5 shadow-sm">
          <div class="text-[11px] uppercase tracking-wide text-slate-500 dark:text-slate-400">Latency (p50 / p95)</div>
          <div id="metric-lat" class="text-lg font-bold text-slate-900 dark:text-white mt-0.5">—</div>
        </div>
        <div class="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3.5 shadow-sm">
          <div class="text-[11px] uppercase tracking-wide text-slate-500 dark:text-slate-400">Generation Mode</div>
          <div id="metric-mode" class="text-lg font-bold text-indigo-600 dark:text-indigo-400 mt-0.5">Offline</div>
        </div>
      </section>

      <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
        <h2 class="text-base font-semibold text-slate-900 dark:text-white">RAG Architecture Flowchart</h2>
        <div class="overflow-x-auto"><pre class="mermaid">${archDiagram}</pre></div>
      </section>

      <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-3">
        <h2 class="text-base font-semibold text-slate-900 dark:text-white">Request Lifecycle Sequence</h2>
        <div class="overflow-x-auto"><pre class="mermaid">${seqDiagram}</pre></div>
      </section>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-5">
        <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-2.5">
          <h2 class="text-base font-semibold text-slate-900 dark:text-white">Pipeline Modules</h2>
          <ul class="text-xs sm:text-sm text-slate-600 dark:text-slate-300 space-y-1.5 list-disc pl-5">
            <li><span class="font-medium text-slate-900 dark:text-white">Ingestion &amp; Chunking:</span> <code>src/add_docs.py</code> cleans public PDFs/HTML with front-matter metadata; <code>src/chunking.py</code> supports fixed, paragraph, sentence-window, and heading-aware chunks.</li>
            <li><span class="font-medium text-slate-900 dark:text-white">Hybrid Retrieval &amp; Reranking:</span> <code>src/retrieval.py</code> fuses BM25 + TF-IDF+SVD (or disk-cached <code>all-MiniLM-L6-v2</code>) via RRF; <code>src/rerank.py</code> offers offline coverage/bigram scoring and optional CrossEncoder reranking.</li>
            <li><span class="font-medium text-slate-900 dark:text-white">Safety &amp; Abstention Gate:</span> <code>src/guard.py</code> filters embedded prompt-injection text from retrieved chunks, and <code>src/pipeline.py</code> abstains whenever query coverage or rerank score falls below threshold.</li>
            <li><span class="font-medium text-slate-900 dark:text-white">API &amp; Telemetry:</span> FastAPI enforces per-IP sliding-window rate limits, structured logging, <code>/metrics</code> quantiles, and JSONL feedback persistence.</li>
          </ul>
        </section>

        <section class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm space-y-2.5">
          <h2 class="text-base font-semibold text-slate-900 dark:text-white">Current Scope &amp; Limitations</h2>
          <ul class="text-xs sm:text-sm text-slate-600 dark:text-slate-300 space-y-1.5 list-disc pl-5">
            <li><span class="font-medium text-slate-900 dark:text-white">Document Coverage:</span> Production index currently contains verified public PDFs for MCA Academic Regulations 2020, FSH Academic Calendar 2025-2026, and the Ordinance for Examinations; Hostel, Fee, and Placement circulars await manual download.</li>
            <li><span class="font-medium text-slate-900 dark:text-white">Offline Extractive Mode:</span> By default (<code>RAG_OFFLINE=1</code>), answers extract exact sentences verbatim with zero hallucinated claims, rather than abstractive synthesis.</li>
            <li><span class="font-medium text-slate-900 dark:text-white">LLM &amp; Judge Status:</span> Live <code>gemini-3.5-flash-lite</code> generation, No-RAG baseline, and 1–5 Judge scores are measured (370 calls); Judge human agreement remains marked <strong>NOT YET VALIDATED against human scores</strong>.</li>
            <li><span class="font-medium text-slate-900 dark:text-white">Unofficial Tooling:</span> Always confirm critical deadlines, fees, and eligibility rules directly with official SRMIST offices.</li>
          </ul>
        </section>
      </div>
    `;

    if (typeof mermaid !== "undefined") {
      try {
        mermaid.initialize({ startOnLoad: false, theme: isDark ? "dark" : "default", securityLevel: "strict" });
        await mermaid.run({ querySelector: "#design-content .mermaid" });
      } catch {
        // Leave diagram source text visible cleanly if rendering fails
      }
    }

    try {
      const [hRes, mRes] = await Promise.all([fetch("/health"), fetch("/metrics")]);
      if (hRes.ok) {
        const h = await hRes.json();
        const chunksEl = document.getElementById("metric-chunks");
        const modeEl = document.getElementById("metric-mode");
        if (chunksEl) chunksEl.textContent = `${h.chunks} (${h.docs} docs)`;
        if (modeEl) modeEl.textContent = h.offline ? "Offline (extractive)" : `LLM (${h.llm_provider})`;
      }
      if (mRes.ok) {
        const m = await mRes.json();
        const reqsEl = document.getElementById("metric-reqs");
        const latEl = document.getElementById("metric-lat");
        if (reqsEl) reqsEl.textContent = `${m.requests_total} (${m.abstained_total} abstained)`;
        if (latEl) latEl.textContent = `${m.p50_ms} / ${m.p95_ms} ms`;
      }
    } catch {
      // Ignore telemetry fetch errors cleanly
    }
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
