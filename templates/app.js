(function () {
  const data = JSON.parse(document.getElementById("book-data").textContent);
  const meta = data.metadata || {};
  const pres = data.presentation || {};
  const modules = new Set(pres.modules || []);
  const root = document.documentElement;
  const LIGHT_THEMES = new Set(["minimal", "academic", "vintage", "journal", "warm"]);
  if (pres.cover_color) root.style.setProperty("--cover", pres.cover_color);
  if (pres.accent) root.style.setProperty("--accent", pres.accent);
  if (pres.pattern && pres.pattern !== "none") root.dataset.pattern = pres.pattern;

  function nativeBrightness() {
    const theme = pres.theme || root.dataset.theme || "";
    return LIGHT_THEMES.has(theme) ? "light" : "dark";
  }
  function brightness() {
    if (root.dataset.dark === "1") return "dark";
    if (root.dataset.dark === "0") return "light";
    return nativeBrightness();
  }
  function applySurface() {
    const mode = brightness();
    let color = "";
    if (mode === "light" && pres.paper_light) color = pres.paper_light;
    else if (mode === "dark" && pres.paper_dark) color = pres.paper_dark;
    else if (pres.paper && mode === nativeBrightness()) color = pres.paper;
    if (color) root.style.setProperty("--paper", color);
    else root.style.removeProperty("--paper");
  }
  applySurface();

  const STR = {
    zh: {
      brand: "书架上的这一本",
      lang: "EN",
      darkOn: "暗色",
      darkOff: "亮色",
      print: "打印",
      export: "导出",
      json: "笔记 JSON",
      md: "笔记 Markdown",
      html: "笔记 HTML",
      caption: "点一下，书会打开",
      captionOpen: "再点一下，把书合上",
      search: "搜索章节",
      toc: "目录",
      words: "字",
      study: "知识笔记",
      studyFrom: "根据这一章整理，不是原文。",
      excerpt: "这里只收了摘录。",
      full: "这一章是完整正文。",
      note: "这一章的笔记",
      empty: "这一章没有可显示的文字。",
      characters: "人物",
      charactersHint: "人物由你来写。页面不会凭书名编造关系。",
      timeline: "时间线",
      timelineHint: "时间由你来记。页面不会自动排年表。",
      glossary: "术语",
      glossaryHint: "术语由你来记，并标上它来自哪一章。",
      quiz: "自测",
      quizHint: "各章的题写在该章下面。这里可以再加自己的题。",
      entries: "词条",
      add: "添加",
      name: "名字",
      noteField: "备注",
      when: "时间",
      term: "术语",
      meaning: "解释",
      chapter: "章节",
      question: "题目",
      correct: "正确答案 A-D",
      check: "核对",
      right: "对",
      wrong: "再看一次",
      noQuestion: "还没有题目。",
    },
    en: {
      brand: "This book",
      lang: "中文",
      darkOn: "Dark",
      darkOff: "Light",
      print: "Print",
      export: "Export",
      json: "Notes JSON",
      md: "Notes Markdown",
      html: "Notes HTML",
      caption: "Click the book to open it",
      captionOpen: "Click again to close it",
      search: "Search chapters",
      toc: "Contents",
      words: "words",
      study: "Chapter notes",
      studyFrom: "Compressed from this chapter, not a quotation.",
      excerpt: "Excerpt only.",
      full: "Full chapter text.",
      note: "Notes for this chapter",
      empty: "Nothing to show for this chapter.",
      characters: "People",
      charactersHint: "You write the people. This page does not invent a cast from the title.",
      timeline: "Timeline",
      timelineHint: "You write the dates. This page does not invent a chronology.",
      glossary: "Terms",
      glossaryHint: "You write the terms, and which chapter they came from.",
      quiz: "Quiz",
      quizHint: "Each chapter's questions sit under that chapter. Add your own here.",
      entries: "Entries",
      add: "Add",
      name: "Name",
      noteField: "Note",
      when: "When",
      term: "Term",
      meaning: "Meaning",
      chapter: "Chapter",
      question: "Question",
      correct: "Answer A-D",
      check: "Check",
      right: "Right",
      wrong: "Look again",
      noQuestion: "No questions yet.",
    },
  };

  let lang = root.lang === "en" ? "en" : "zh";
  const storedUi = safeGet("b2h-ui");
  if (storedUi === "zh" || storedUi === "en") lang = storedUi;
  function t(key) { return STR[lang][key]; }

  const bookKey = storageId();
  const bookBtn = document.getElementById("book");
  const speech = document.getElementById("speech");
  const caption = document.getElementById("book-caption");

  function storageId() {
    const raw = (meta.title || "") + "|" + (meta.author || "");
    let hash = 0;
    for (let i = 0; i < raw.length; i += 1) hash = (Math.imul(31, hash) + raw.charCodeAt(i)) | 0;
    return "b2h-" + (hash >>> 0).toString(16);
  }
  function safeGet(key) {
    try { return localStorage.getItem(key); } catch (err) { return null; }
  }
  function safeSet(key, value) {
    try { localStorage.setItem(key, value); } catch (err) {}
  }
  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }
  function download(filename, mime, text) {
    const blob = new Blob([text], { type: mime });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  }
  function isDangling(line) {
    return /^\[\d+\]$/.test(line) || /^\d{1,3}$/.test(line) || /^[。！？…、，；：）)」』"'“”\.]+$/.test(line) || line === "更多";
  }
  function paragraphs(text) {
    const raw = String(text || "").replace(/\r\n/g, "\n");
    const hasBlank = /\n\s*\n/.test(raw);
    const lines = raw.split("\n").map((line) => line.trim()).filter(Boolean);
    const out = [];
    let index = 0;
    while (index < lines.length) {
      let line = lines[index];
      if (/^[0-9A-Za-z]$/.test(line)) {
        let end = index;
        let token = "";
        while (end < lines.length && /^[0-9A-Za-z]$/.test(lines[end])) {
          token += lines[end];
          end += 1;
        }
        if (end - index >= 3) {
          line = token;
          index = end - 1;
          if (out.length && !/[。！？…」』]$/.test(out[out.length - 1])) {
            const prev = out[out.length - 1];
            out[out.length - 1] += (/[A-Za-z0-9]$/.test(prev) ? " " : "") + line;
            index += 1;
            continue;
          }
        }
      }
      if (/^\d+\.$/.test(line) && index + 1 < lines.length) {
        line = line + " " + lines[index + 1];
        index += 1;
      }
      if (/^[◆✦●◇○·•]+$/.test(line)) {
        const marks = [line];
        while (index + 1 < lines.length && /^[◆✦●◇○·•]+$/.test(lines[index + 1])) {
          index += 1;
          marks.push(lines[index]);
        }
        out.push(marks.join(" "));
        index += 1;
        continue;
      }
      if (out.length && isDangling(line)) {
        out[out.length - 1] += (line === "更多" ? " " : "") + line;
        index += 1;
        continue;
      }
      const prev = out[out.length - 1] || "";
      const wrapped = hasBlank && prev.length >= 48 && !/[\u4e00-\u9fff]/.test(prev) && !/[。！？…」』.!?]["')\]]*$/.test(prev);
      if (wrapped) {
        out[out.length - 1] += " " + line;
        index += 1;
        continue;
      }
      out.push(line);
      index += 1;
    }
    return out;
  }
  function splitGlossary(text) {
    const lines = String(text || "").replace(/\r\n/g, "\n").split("\n");
    for (let index = 0; index < lines.length; index += 1) {
      if (/^\[[^\d\]][^\]]*\]$/.test(lines[index].trim())) {
        const window = lines.slice(index, index + 9).join("\n");
        if (window.includes("更多")) {
          return { prose: lines.slice(0, index).join("\n").trim(), glossary: lines.slice(index).join("\n").trim() };
        }
      }
    }
    return { prose: String(text || ""), glossary: "" };
  }
  function firstLine() {
    const chapter = (data.chapters || []).find((item) => item.text && item.id !== "front" && item.title !== "书前");
    if (!chapter) return meta.description || meta.title || "";
    const clean = chapter.text.replace(/§\s*/g, "").replace(/\s+/g, " ").trim();
    return clean.length > 180 ? clean.slice(0, 179).trim() + "…" : clean;
  }
  function noteKey(id) { return bookKey + ":note:" + id; }
  function collectNotes() {
    const notes = {};
    document.querySelectorAll("textarea.note").forEach((area) => {
      notes[area.dataset.id] = area.value;
    });
    return notes;
  }

  function paintChrome() {
    root.lang = lang;
    document.getElementById("brand").textContent = t("brand");
    document.getElementById("lang").textContent = t("lang");
    const darkOn = root.dataset.dark === "1";
    document.getElementById("dark").textContent = darkOn ? t("darkOff") : t("darkOn");
    document.getElementById("print").textContent = t("print");
    document.getElementById("export").textContent = t("export");
    document.getElementById("export-json").textContent = t("json");
    document.getElementById("export-md").textContent = t("md");
    document.getElementById("export-html").textContent = t("html");
    document.getElementById("search").placeholder = t("search");
    document.getElementById("search").setAttribute("aria-label", t("search"));
    caption.textContent = bookBtn.classList.contains("is-open") ? t("captionOpen") : t("caption");
    bookBtn.setAttribute("aria-label", caption.textContent);
    document.getElementById("dark").classList.toggle("hidden", !modules.has("dark"));
    document.getElementById("print").classList.toggle("hidden", !modules.has("print"));
    document.getElementById("export-menu").classList.toggle("hidden", !modules.has("export"));
    document.getElementById("searchbar").classList.toggle("hidden", !modules.has("search"));
    document.getElementById("toc").classList.toggle("hidden", !modules.has("toc"));
  }

  function ornament(kind) {
    const node = el("div", "", "ornament ornament-" + kind);
    const mark = el("span", "", "mark");
    if (kind === "flame") mark.textContent = "✦  ✦  ✦";
    else if (kind === "dots") mark.textContent = "●   ●   ●";
    else mark.textContent = "◇";
    node.append(el("i", "", "arm"), mark, el("i", "", "arm right"));
    return node;
  }

  function paintHero() {
    document.getElementById("cover-title").textContent = meta.title || "";
    document.getElementById("doc-title").textContent = meta.title || "";
    const language = String(meta.language || "");
    const bits = [meta.author, meta.year].filter(Boolean);
    if (language && !/^[a-z]{2,3}([-_][A-Za-z0-9]+)*$/i.test(language)) bits.push(language);
    document.getElementById("byline").textContent = bits.join(" · ");
    document.getElementById("notice").textContent = data.notice || "";
    const epigraph = document.getElementById("epigraph");
    if (epigraph) {
      epigraph.textContent = pres.epigraph || "";
      epigraph.hidden = !pres.epigraph;
      const oldMark = epigraph.previousElementSibling;
      if (oldMark && oldMark.classList.contains("epigraph-mark")) oldMark.remove();
      if (pres.epigraph && pres.divider && pres.divider !== "none") {
        const mark = ornament(pres.divider);
        mark.classList.add("epigraph-mark");
        epigraph.before(mark);
      }
    }
    document.getElementById("byline").classList.toggle("hidden", !modules.has("meta"));
    if (data.cover && data.cover.base64) {
      const img = document.createElement("img");
      img.className = "cover-img";
      img.alt = "";
      img.src = "data:" + (data.cover.media_type || "image/jpeg") + ";base64," + data.cover.base64;
      document.getElementById("front").prepend(img);
      document.getElementById("cover-title").classList.add("hidden");
    }
    if (data.motif && data.motif.base64) {
      const motif = document.createElement("img");
      motif.className = "motif-img";
      motif.alt = "";
      motif.src = "data:" + (data.motif.media_type || "image/jpeg") + ";base64," + data.motif.base64;
      document.getElementById("book-caption").before(motif);
    }
    speech.textContent = firstLine();
  }

  function paintChapters() {
    const toc = document.getElementById("toc");
    const content = document.getElementById("content");
    toc.replaceChildren();
    content.replaceChildren();
    if (modules.has("toc")) {
      toc.append(el("h2", t("toc")));
    }
    if (!modules.has("chapters")) return;
    const chapters = data.chapters || [];
    const openAt = Math.max(0, chapters.findIndex((item) => item.id !== "front" && item.title !== "书前"));
    chapters.forEach((chapter, index) => {
      if (index > 0 && pres.divider && pres.divider !== "none") {
        content.append(ornament(pres.divider));
      }
      if (modules.has("toc")) {
        const link = document.createElement("a");
        link.href = "#" + chapter.id;
        link.onclick = () => { document.getElementById(chapter.id).open = true; };
        link.textContent = chapter.title;
        toc.append(link);
      }
      const details = document.createElement("details");
      details.className = "chapter";
      details.id = chapter.id;
      details.open = index === openAt;
      const summary = document.createElement("summary");
      summary.append(el("span", chapter.title));
      summary.append(el("span", chapter.word_count + " " + t("words"), "count"));
      details.append(summary, el("div","","illustration"));
      const prose = el("div", "", "prose");
      if (chapter.study_note) {
        const study = el("div", "", "study");
        study.append(el("p", t("study"), "excerpt-flag"));
        study.append(el("p", t("studyFrom"), "hint"));
        paragraphs(chapter.study_note).forEach((part) => study.append(el("p", part)));
        details.append(study);
      }
      const flag = el("p", chapter.is_excerpt ? t("excerpt") : t("full"), "excerpt-flag");
      prose.append(flag);
      const split = splitGlossary(chapter.text);
      const parts = paragraphs(split.prose);
      if (!parts.length && !split.glossary) prose.append(el("p", t("empty")));
      parts.forEach((part) => {
        if (part.startsWith("§ ")) prose.append(el("h3", part.slice(2), "front-label"));
        else prose.append(el("p", part));
      });
      if (split.glossary) {
        const gloss = document.createElement("details");
        gloss.className = "gloss";
        gloss.append(el("summary", t("entries")));
        paragraphs(split.glossary).forEach((part) => {
          if (part.startsWith("§ ")) gloss.append(el("h3", part.slice(2), "front-label"));
          else gloss.append(el("p", part));
        });
        prose.append(gloss);
      }
      details.append(prose);
      if (modules.has("quiz")) {
        const rows = (data.quiz || []).filter((row) => row.chapter === chapter.id);
        if (rows.length) {
          const block = el("div", "", "quiz-block");
          block.append(el("h3", t("quiz")));
          paintQuizRows(block, rows, chapter.id + "-", false);
          details.append(block);
        }
      }
      if (modules.has("notes")) {
        const label = el("label", t("note"));
        const area = document.createElement("textarea");
        area.className = "note";
        area.dataset.id = chapter.id;
        area.value = safeGet(noteKey(chapter.id)) || "";
        area.addEventListener("input", () => safeSet(noteKey(chapter.id), area.value));
        label.append(area);
        details.append(label);
      }
      content.append(details);
    });
  }

  function mountRecords(titleKey, hintKey, storeKey, fields) {
    const panel = el("section", "", "panel");
    panel.append(el("h2", t(titleKey)));
    panel.append(el("p", t(hintKey), "hint"));
    const list = el("div", "", "record-list");
    const form = document.createElement("form");
    form.className = "record-form";
    fields.forEach((field) => {
      const label = el("label", t(field.label), "field");
      const input = document.createElement("input");
      input.name = field.name;
      input.required = field.name !== "chapter";
      label.append(input);
      form.append(label);
    });
    form.append(el("button", t("add"), "btn primary"));
    panel.append(list, form);
    function read() {
      try { return JSON.parse(safeGet(bookKey + ":" + storeKey) || "[]"); }
      catch (err) { return []; }
    }
    function write(rows) { safeSet(bookKey + ":" + storeKey, JSON.stringify(rows)); }
    function paintRow(row) {
      const item = el("div", "", "record");
      fields.forEach((field) => {
        if (row[field.name]) item.append(el("div", row[field.name]));
      });
      return item;
    }
    function paint() {
      list.replaceChildren();
      const built = Array.isArray(data[storeKey]) ? data[storeKey] : [];
      if (built.length) {
        list.append(el("p", lang === "zh" ? "根据正文整理，不是原文。" : "Arranged from the chapters, not a quotation.", "hint"));
        built.forEach((row) => list.append(paintRow(row)));
      }
      const mine = read();
      if (mine.length) {
        list.append(el("p", lang === "zh" ? "你加的" : "Yours", "hint"));
        mine.forEach((row) => list.append(paintRow(row)));
      }
    }
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const row = {};
      fields.forEach((field) => { row[field.name] = form.elements[field.name].value.trim(); });
      const rows = read();
      rows.push(row);
      write(rows);
      form.reset();
      paint();
    });
    paint();
    document.getElementById("content").append(panel);
  }

  function paintQuizRows(list, rows, namePrefix, showChapter) {
    rows.forEach((row, index) => {
      const item = el("div", "", "quiz-item");
      const chapter = showChapter ? (data.chapters || []).find((item) => item.id === row.chapter) : null;
      const where = chapter ? " · " + chapter.title : "";
      item.append(el("p", (index + 1) + ". " + row.question + where));
      ["a", "b", "c", "d"].forEach((letter) => {
        const choice = el("label", "", "choice");
        const radio = document.createElement("input");
        radio.type = "radio";
        radio.name = namePrefix + index;
        radio.value = letter;
        choice.append(radio, document.createTextNode(letter.toUpperCase() + ". " + row[letter]));
        item.append(choice);
      });
      const result = el("p", "");
      const check = el("button", t("check"), "btn");
      check.type = "button";
      check.addEventListener("click", () => {
        const picked = item.querySelector("input:checked");
        const good = picked && picked.value === String(row.answer || "").toLowerCase();
        result.textContent = good ? t("right") : t("wrong");
        result.className = good ? "ok" : "bad";
      });
      item.append(check, result);
      list.append(item);
    });
  }

  function mountQuiz() {
    const panel = el("section", "", "panel");
    panel.append(el("h2", t("quiz")));
    panel.append(el("p", t("quizHint"), "hint"));
    const list = el("div");
    const form = document.createElement("form");
    form.className = "quiz-form";
    ["question", "a", "b", "c", "d", "answer"].forEach((name) => {
      const label = el("label", name === "question" ? t("question") : (name === "answer" ? t("correct") : name.toUpperCase()), "field");
      const input = document.createElement("input");
      input.name = name;
      input.required = true;
      if (name === "answer") input.maxLength = 1;
      label.append(input);
      form.append(label);
    });
    form.append(el("button", t("add"), "btn primary"));
    panel.append(list, form);
    const key = bookKey + ":quiz";
    function read() {
      try { return JSON.parse(safeGet(key) || "[]"); } catch (err) { return []; }
    }
    function paint() {
      list.replaceChildren();
      const placed = new Set((data.chapters || []).map((chapter) => chapter.id));
      const built = (data.quiz || []).filter((row) => !placed.has(row.chapter));
      const mine = read();
      if (!built.length && !mine.length && !(data.quiz || []).length) {
        list.append(el("p", t("noQuestion"), "hint"));
        return;
      }
      if (built.length) paintQuizRows(list, built, "built-", true);
      if (mine.length) {
        list.append(el("p", lang === "zh" ? "你加的题" : "Your questions", "hint"));
        paintQuizRows(list, mine, "mine-", true);
      }
    }
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const row = {};
      ["question", "a", "b", "c", "d", "answer"].forEach((name) => {
        row[name] = form.elements[name].value.trim();
      });
      row.answer = row.answer.toLowerCase();
      const rows = read();
      rows.push(row);
      safeSet(key, JSON.stringify(rows));
      form.reset();
      paint();
    });
    paint();
    document.getElementById("content").append(panel);
  }

  function render() {
    paintChrome();
    paintChapters();
    if (modules.has("characters")) {
      mountRecords("characters", "charactersHint", "people", [
        { name: "name", label: "name" },
        { name: "note", label: "noteField" },
      ]);
    }
    if (modules.has("timeline")) {
      mountRecords("timeline", "timelineHint", "timeline", [
        { name: "when", label: "when" },
        { name: "note", label: "noteField" },
      ]);
    }
    if (modules.has("glossary")) {
      mountRecords("glossary", "glossaryHint", "terms", [
        { name: "term", label: "term" },
        { name: "meaning", label: "meaning" },
        { name: "chapter", label: "chapter" },
      ]);
    }
    if (modules.has("quiz")) mountQuiz();
  }

  bookBtn.addEventListener("click", () => {
    const open = bookBtn.classList.toggle("is-open");
    bookBtn.setAttribute("aria-expanded", open ? "true" : "false");
    speech.hidden = !open;
    caption.textContent = open ? t("captionOpen") : t("caption");
  });
  document.getElementById("lang").addEventListener("click", () => {
    lang = lang === "zh" ? "en" : "zh";
    safeSet("b2h-ui", lang);
    render();
  });
  document.getElementById("dark").addEventListener("click", () => {
    root.dataset.dark = root.dataset.dark === "1" ? "0" : "1";
    safeSet("b2h-dark", root.dataset.dark);
    applySurface();
    paintChrome();
  });
  document.getElementById("print").addEventListener("click", () => window.print());
  document.getElementById("export").addEventListener("click", () => {
    document.getElementById("export-menu").classList.toggle("open");
  });
  document.getElementById("searchbar").addEventListener("submit", (event) => event.preventDefault());
  document.getElementById("search").addEventListener("input", (event) => {
    const query = event.target.value.trim().toLowerCase();
    document.querySelectorAll(".chapter").forEach((chapter) => {
      const hit = !query || chapter.textContent.toLowerCase().includes(query);
      chapter.classList.toggle("hidden", !hit);
      if (hit && query) chapter.open = true;
    });
  });
  document.getElementById("export-json").addEventListener("click", () => {
    download(slug() + "-notes.json", "application/json", JSON.stringify({
      title: meta.title,
      notes: collectNotes(),
    }, null, 2));
  });
  document.getElementById("export-md").addEventListener("click", () => {
    const notes = collectNotes();
    const lines = ["# " + (meta.title || "Notes"), ""];
    (data.chapters || []).forEach((chapter) => {
      lines.push("## " + chapter.title, "", notes[chapter.id] || "", "");
    });
    download(slug() + "-notes.md", "text/markdown", lines.join("\n"));
  });
  document.getElementById("export-html").addEventListener("click", () => {
    const notes = collectNotes();
    const body = (data.chapters || []).map((chapter) => {
      return "<h2>" + escapeHtml(chapter.title) + "</h2><pre>" + escapeHtml(notes[chapter.id] || "") + "</pre>";
    }).join("");
    download(slug() + "-notes.html", "text/html", "<!DOCTYPE html><meta charset=\"utf-8\"><title>" + escapeHtml(meta.title || "") + "</title>" + body);
  });
  const chapterOpen = new Map();
  window.addEventListener("beforeprint", () => {
    document.querySelectorAll("details.chapter").forEach((node) => {
      chapterOpen.set(node, node.open);
      node.open = true;
    });
    document.querySelectorAll("textarea.note").forEach((area) => {
      let printed = area.parentElement.querySelector(".notes-print");
      if (!printed) {
        printed = el("p", "", "notes-print");
        area.after(printed);
      }
      printed.textContent = area.value;
    });
  });
  window.addEventListener("afterprint", () => {
    chapterOpen.forEach((wasOpen, node) => { node.open = wasOpen; });
    chapterOpen.clear();
  });
  function slug() {
    return (meta.title || "book").toLowerCase().replace(/[^a-z0-9\u4e00-\u9fff]+/gi, "-").replace(/^-|-$/g, "") || "book";
  }
  function escapeHtml(text) {
    return String(text).replace(/[&<>]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[ch]));
  }

  paintHero();
  render();

  const byId=id=>document.getElementById(id);
  const editions=['vintage','minimal','cyber','ink','magazine','blue'];
  const defaults={look:editions.indexOf(pres.theme),size:19,leading:19,pictures:true};
  let prefs={...defaults,...pres.reader};
  try {Object.assign(prefs,JSON.parse(safeGet(bookKey+':reading')||'null'))} catch {}
  if(!editions[prefs.look]) prefs.look=({academic:1,journal:4,tech:2,warm:0,dark:5})[pres.theme]??1;
  byId('signature').textContent=meta.author||'BOOK  /  02';
  const leave=el('button','','btn');
  leave.id='leave';document.body.append(leave);
  function labels(){
    const zh=lang==='zh';
    const names=zh?['复古典藏','极简主义','赛博朋克','东方水墨','杂志特刊','蓝调时刻']:
      ['Vintage','Minimal','Cyberpunk','Ink wash','Magazine','Blue hour'];
    byId('looks').replaceChildren(...names.map((name,i)=>{
      const b=el('button',name,'btn');
      b.setAttribute('aria-pressed',String(prefs.look===i));
      b.onclick=()=>{
        prefs.look=i;prefs.dark=Number([2,5].includes(i));
        root.dataset.theme=editions[i];
        for(const key of ['--cover','--accent','--paper'])root.style.removeProperty(key);
        update();labels();paintChrome();
      };
      return b;
    }));
    for(const [id,cn,en] of [['settings','Aa 排版','Aa Type'],['focusMode','沉浸','Focus'],['leave','退出','Exit'],['sizeLabel','字号','Size'],['lineLabel','行距','Spacing'],['picLabel','主题插画','Artwork']])
      byId(id).textContent=zh?cn:en;
  }
  function save(){
    prefs.dark=Number(root.dataset.dark);
    safeSet(bookKey+':reading',JSON.stringify(prefs));
    window.readerSettings={...prefs};
  }
  function update(){
    root.dataset.look=prefs.look;
    root.dataset.dark=String(prefs.dark??Number([2,5].includes(prefs.look)));
    root.style.setProperty('--size',prefs.size+'px');
    root.style.setProperty('--leading',prefs.leading/10);
    root.classList.toggle('noart',!prefs.pictures);
    save();requestAnimationFrame(track);
  }
  for(const key of ['size','leading','pictures']){
    const input=byId(key),check=key==='pictures';
    input[check?'checked':'value']=prefs[key];
    input.oninput=()=>{prefs[key]=check?input.checked:Number(input.value);update()};
  }
  byId('settings').onclick=()=>byId('prefs').hidden=!byId('prefs').hidden;
  byId('lang').addEventListener('click',()=>{labels();requestAnimationFrame(track)});
  byId('dark').addEventListener('click',save);
  let current,ready=false,queued=false;
  function focus(){
    const y=current?.getBoundingClientRect().top;
    root.classList.toggle('reading');
    if(current)scrollBy(0,current.getBoundingClientRect().top-Math.min(100,y));
    requestAnimationFrame(track);
  }
  byId('focusMode').onclick=leave.onclick=focus;
  addEventListener('keydown',e=>{if(e.key==='Escape')root.classList.remove('reading')});
  function track(){
    queued=false;
    const all=[...document.querySelectorAll('.chapter')];
    const opened=all.filter(n=>n.open&&!n.classList.contains('hidden'));
    current=opened.filter(n=>n.getBoundingClientRect().top<innerHeight*.45).pop()||opened[0];
    if(!current)return;
    const chapter=current.getBoundingClientRect(),index=all.indexOf(current);
    const ratio=Math.max(0,Math.min(1,(innerHeight-chapter.top)/Math.max(1,chapter.height)));
    const percent=Math.round(100*(index+ratio)/all.length);
    byId('bar').value=percent;
    byId('meterText').textContent=(lang==='zh'?'全书 ':'Book ')+percent+'%  ·  '+(index+1)+'/'+all.length+'  ·  '+(lang==='zh'?'本章 ':'Chapter ')+Math.round(ratio*100)+'%';
    if(ready&&!byId('search').value) safeSet(bookKey+':position',JSON.stringify({index,offset:(80-chapter.top)/chapter.height,top:scrollY<5}));
  }
  function schedule(){if(!queued){queued=true;requestAnimationFrame(track)}}
  ['scroll','resize','pagehide'].forEach(k=>addEventListener(k,schedule));
  document.addEventListener('toggle',schedule,true);
  labels();update();paintChrome();
  addEventListener('load',()=>{
    let pos;
    try{pos=JSON.parse(safeGet(bookKey+':position'))}catch{}
    const n=document.querySelectorAll('.chapter')[pos?.index];
    if(n&&!pos.top&&!location.hash){
      n.open=true;const box=n.getBoundingClientRect();
      scrollBy(0,box.top+box.height*pos.offset-80);
    }
    ready=true;track();
  });
})();
