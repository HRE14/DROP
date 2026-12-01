/* DROP — small progressive enhancements. Everything works without this file. */
(() => {
  const motion = document.documentElement.classList.contains("motion");
  const reduceQuery = window.matchMedia("(prefers-reduced-motion: reduce)");

  /* 1. Times in the visitor's own time zone ------------------------------ */
  const fmt = {
    full: { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", timeZoneName: "short" },
    date: { day: "numeric", month: "short", year: "numeric" },
    day: { day: "numeric", month: "short" },
    time: { hour: "2-digit", minute: "2-digit", timeZoneName: "short" },
    month: { month: "short", year: "numeric" },
  };
  document.querySelectorAll("time[data-local]").forEach((el) => {
    const d = new Date(el.getAttribute("datetime"));
    if (isNaN(d)) return;
    const opts = fmt[el.dataset.local] || fmt.full;
    el.textContent = new Intl.DateTimeFormat(undefined, opts).format(d);
  });
  // Pass the visitor's time zone to the sign-in form, for reminder emails.
  document.querySelectorAll("input[name=tz]").forEach((el) => {
    try { el.value = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) { /* ignore */ }
  });

  /* 2. Letter-by-letter titles (release titles only) --------------------- */
  document.querySelectorAll("[data-letters]").forEach((el) => {
    const text = el.textContent.trim();
    const visual = document.createElement("span");
    visual.setAttribute("aria-hidden", "true");
    let i = 0;
    text.split(/(\s+)/).forEach((part) => {
      if (/^\s+$/.test(part)) { visual.append(" "); return; }
      const word = document.createElement("span");
      word.className = "word";
      for (const ch of part) {
        const s = document.createElement("span");
        s.className = "ch";
        s.style.setProperty("--i", i++);
        s.textContent = ch;
        word.append(s);
      }
      visual.append(word);
    });
    const label = document.createElement("span");
    label.className = "sr-only";
    label.textContent = text;
    el.textContent = "";
    el.append(label, visual);
    el.classList.add("letters");
    if (!el.closest(".premiere")) el.classList.add("reveal-letters");
  });

  /* 3. Slide-up reveals as sections scroll into view --------------------- */
  const targets = document.querySelectorAll(".reveal, .reveal-letters");
  if (motion && "IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    targets.forEach((t) => io.observe(t));
  } else {
    targets.forEach((t) => t.classList.add("is-in"));
  }

  /* 4. Header shrinks to a compact "Menu" button on scroll --------------- */
  const header = document.getElementById("site-header");
  if (header) {
    let ticking = false;
    const update = () => { header.classList.toggle("is-compact", window.scrollY > 90); ticking = false; };
    window.addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
    update();
  }

  /* 5. Full-screen menu (native <dialog> handles focus and Escape) ------- */
  const menu = document.getElementById("menu");
  document.querySelectorAll("[data-menu-open]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (menu && menu.showModal) { menu.showModal(); btn.setAttribute("aria-expanded", "true"); }
      else window.location.href = "/makers/";
    });
  });
  if (menu) {
    menu.addEventListener("close", () => {
      document.querySelectorAll("[data-menu-open]").forEach((b) => b.setAttribute("aria-expanded", "false"));
    });
    menu.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => menu.close()));
  }

  /* 7. Giant wordmark letters rise into place (Santalarch) --------------- */
  document.querySelectorAll("[data-rise]").forEach((el) => {
    const text = el.textContent.trim();
    el.setAttribute("aria-label", text);
    el.textContent = "";
    [...text].forEach((ch, i) => {
      const clip = document.createElement("span");
      clip.className = "clip";
      clip.setAttribute("aria-hidden", "true");
      const s = document.createElement("span");
      s.className = "ch";
      s.style.setProperty("--i", i);
      s.textContent = ch;
      clip.append(s);
      el.append(clip);
    });
  });

  /* 8. A manifesto that lights up word by word as you read (Sondaven) ---- */
  document.querySelectorAll("[data-light]").forEach((el) => {
    const words = el.textContent.trim().split(/\s+/);
    el.textContent = "";
    el.classList.add("light-words");
    const spans = words.map((w, i) => {
      const s = document.createElement("span");
      s.className = "w";
      s.textContent = w;
      el.append(s, i < words.length - 1 ? " " : "");
      return s;
    });
    if (!motion) { spans.forEach((s) => s.classList.add("lit")); return; }
    const update = () => {
      const r = el.getBoundingClientRect();
      const vh = window.innerHeight;
      // Fully lit by the time the text's middle reaches 55% of the screen.
      const p = Math.min(1, Math.max(0, (vh * 0.9 - r.top) / (vh * 0.9 - vh * 0.55 + r.height / 2)));
      const n = Math.round(p * spans.length);
      spans.forEach((s, i) => s.classList.toggle("lit", i < n));
    };
    window.addEventListener("scroll", () => requestAnimationFrame(update), { passive: true });
    update();
  });

  /* 9. Kinetic words drift at different speeds as you scroll (Santalarch) */
  document.querySelectorAll("[data-kinetic]").forEach((el) => {
    if (!motion) return;
    const update = () => {
      const r = el.getBoundingClientRect();
      const p = (window.innerHeight - r.top) / (window.innerHeight + r.height); // 0 → 1 across the screen
      el.style.setProperty("--p", (p * 2 - 1).toFixed(3));
    };
    window.addEventListener("scroll", () => requestAnimationFrame(update), { passive: true });
    update();
  });

  /* 10. Time is the page: the NOW clock, hangers lowering, the date readout */
  const sky = document.querySelector("[data-sky]");
  if (sky) {
    const HORIZON = 24 * 28;
    const clock = sky.querySelector("[data-now]");
    const until = (ms) => {
      const m = Math.floor(ms / 60000);
      if (m <= 0) return "now";
      if (m < 60) return `in ${m} minute${m === 1 ? "" : "s"}`;
      const h = Math.floor(m / 60);
      if (h < 48) return `in ${h} hour${h === 1 ? "" : "s"}`;
      return `in ${Math.floor(h / 24)} days`;
    };
    const tick = () => {
      const now = new Date();
      if (clock) {
        clock.setAttribute("datetime", now.toISOString());
        clock.textContent = new Intl.DateTimeFormat(undefined, fmt.full).format(now);
      }
      sky.querySelectorAll(".hanger[data-at]").forEach((el) => {
        const ms = new Date(el.dataset.at) - now;
        const hours = Math.max(0, ms / 3.6e6);
        const drop = 1 - Math.pow(Math.min(1, Math.log1p(hours) / Math.log1p(HORIZON)), 1.8);
        el.style.setProperty("--drop", drop.toFixed(4));
        el.style.setProperty("--s", (0.55 + drop * 0.6).toFixed(3));
        const label = el.querySelector("[data-until]");
        if (label) label.textContent = until(ms);
      });
    };
    tick();
    // Once a minute is plenty: calm, never a ticking countdown.
    setInterval(tick, 60000);

    const readout = document.querySelector("[data-when-readout]");
    const layers = document.querySelectorAll("[data-when]");
    if (readout && layers.length && "IntersectionObserver" in window) {
      const label = readout.querySelector("span");
      const visible = new Map();
      const io = new IntersectionObserver((entries) => {
        entries.forEach((e) => (e.isIntersecting && e.intersectionRatio > 0.04 ? visible.set(e.target, true) : visible.delete(e.target)));
        // The layer nearest the middle of the screen is "when" you are.
        let best = null, bestDist = Infinity;
        visible.forEach((_, el) => {
          const r = el.getBoundingClientRect();
          const d = Math.abs(r.top + r.height / 2 - window.innerHeight / 2);
          if (d < bestDist) { bestDist = d; best = el; }
        });
        if (best) label.textContent = best.dataset.when;
        readout.classList.toggle("is-on", !!best);
      }, { threshold: [0, 0.05, 0.25, 0.5, 0.75, 1] });
      layers.forEach((l) => io.observe(l));
    }
  }

  /* 11. Filters apply as soon as you choose (search applies on Enter) ---- */
  document.querySelectorAll("form[data-autosubmit]").forEach((form) => {
    // Keep addresses short and shareable: leave out empty filters and the default sort.
    form.addEventListener("submit", () => {
      form.querySelectorAll("input[name], select[name]").forEach((f) => {
        if (!f.value || (f.name === "sort" && f.value === "new")) f.disabled = true;
      });
    });
    form.querySelectorAll("select").forEach((sel) => sel.addEventListener("change", () => form.requestSubmit ? form.requestSubmit() : form.submit()));
  });

  /* 6. Premiere slider: numbered, thin progress bar, pausable ------------ */
  document.querySelectorAll("[data-premiere]").forEach((root) => {
    const track = root.querySelector(".premiere__track");
    const slides = [...root.querySelectorAll(".premiere__slide")];
    const current = root.querySelector("[data-current]");
    const bar = root.querySelector(".premiere__progress");
    const pauseBtn = root.querySelector("[data-pause]");
    const live = root.querySelector("[data-live]");
    const ms = parseInt(root.dataset.interval || "7000", 10);
    let index = 0;
    let timer = null;
    // Auto-advance only when motion is welcome and the visitor hasn't paused.
    let playing = motion && slides.length > 1;
    let hoverHold = false;

    root.style.setProperty("--slide-ms", ms + "ms");

    const setCurrent = (i, announce) => {
      index = (i + slides.length) % slides.length;
      slides.forEach((s, n) => {
        const on = n === index;
        s.classList.toggle("is-current", on);
        s.inert = !on;
        const title = s.querySelector(".letters");
        if (title) {
          title.classList.remove("is-in");
          if (on) requestAnimationFrame(() => requestAnimationFrame(() => title.classList.add("is-in")));
        }
      });
      if (current) current.textContent = String(index + 1).padStart(2, "0");
      if (live && announce) live.textContent = `Slide ${index + 1} of ${slides.length}`;
      if (bar) {
        bar.style.setProperty("--p", playing ? 0 : (index + 1) / slides.length);
        bar.classList.remove("is-running");
        void bar.offsetWidth; // restart the CSS animation
        if (playing) bar.classList.add("is-running");
      }
    };

    const go = (i, announce = true) => {
      const target = (i + slides.length) % slides.length;
      track.scrollTo({ left: slides[target].offsetLeft, behavior: reduceQuery.matches ? "auto" : "smooth" });
      setCurrent(target, announce);
      schedule();
    };

    const schedule = () => {
      clearTimeout(timer);
      if (playing && !hoverHold) timer = setTimeout(() => go(index + 1, false), ms);
    };

    const setPlaying = (on) => {
      playing = on;
      if (pauseBtn) {
        pauseBtn.setAttribute("aria-pressed", on ? "false" : "true");
        pauseBtn.setAttribute("aria-label", on ? "Pause slideshow" : "Play slideshow");
        pauseBtn.textContent = on ? "❚❚" : "▶";
      }
      setCurrent(index, false);
      schedule();
    };

    root.querySelector("[data-prev]")?.addEventListener("click", () => go(index - 1));
    root.querySelector("[data-next]")?.addEventListener("click", () => go(index + 1));
    pauseBtn?.addEventListener("click", () => setPlaying(!playing));
    if (!motion && pauseBtn) pauseBtn.hidden = true;

    // Hold while the pointer or keyboard focus is inside.
    const hold = (on) => {
      hoverHold = on;
      bar?.classList.toggle("is-paused", on);
      if (on) clearTimeout(timer); else schedule();
    };
    root.addEventListener("mouseenter", () => hold(true));
    root.addEventListener("mouseleave", () => hold(false));
    root.addEventListener("focusin", () => hold(true));
    root.addEventListener("focusout", (e) => { if (!root.contains(e.relatedTarget)) hold(false); });

    // Keep the counter right when someone swipes.
    let scrollEnd;
    track.addEventListener("scroll", () => {
      clearTimeout(scrollEnd);
      scrollEnd = setTimeout(() => {
        const i = Math.round(track.scrollLeft / track.clientWidth);
        if (i !== index) { setCurrent(i, true); schedule(); }
      }, 120);
    }, { passive: true });

    // Stop when the slider is off screen or the tab is hidden.
    document.addEventListener("visibilitychange", () => (document.hidden ? clearTimeout(timer) : schedule()));

    setPlaying(playing);
  });
})();
