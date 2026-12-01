(() => {
  const DM_ROLE = sessionStorage.getItem('dm_role') || 'dm';
  const DM_TOKEN = sessionStorage.getItem('dm_token') || '';

  const state = {
    activeScene: null,
    scenes: [],
    lighting: null,
    audio: null,
    combat: null,
  };

  const openStatusDrawers = new Set();

  const SFX_META = {
    "grzmot.wav": { sprite: "lightning.png", label: "Grzmot" },
    "szczek_miecza.wav": { sprite: "scene_walka.png", label: "Szczęk miecza" },
    "kula_ognia.wav": { sprite: "sfx_kula_ognia.png", label: "Kula ognia" },
    "karczma_wiwat.wav": { sprite: "sfx_wiwat.png", label: "Wiwat w karczmie" },
  };

  const TONE_CLASSES = {
    rose: {
      active: "bg-rose-500/20 text-rose-200 border-rose-400/60",
      badge: "bg-rose-500/20 text-rose-100 border-rose-400/55",
    },
    emerald: {
      active: "bg-emerald-500/20 text-emerald-200 border-emerald-400/60",
      badge: "bg-emerald-500/20 text-emerald-100 border-emerald-400/55",
    },
    amber: {
      active: "bg-amber-500/20 text-amber-200 border-amber-400/60",
      badge: "bg-amber-500/20 text-amber-100 border-amber-400/55",
    },
    sky: {
      active: "bg-sky-500/20 text-sky-200 border-sky-400/60",
      badge: "bg-sky-500/20 text-sky-100 border-sky-400/55",
    },
    purple: {
      active: "bg-purple-500/20 text-purple-200 border-purple-400/60",
      badge: "bg-purple-500/20 text-purple-100 border-purple-400/55",
    },
    orange: {
      active: "bg-orange-500/20 text-orange-200 border-orange-400/60",
      badge: "bg-orange-500/20 text-orange-100 border-orange-400/55",
    },
    slate: {
      active: "bg-slate-400/20 text-slate-100 border-slate-400/60",
      badge: "bg-slate-500/25 text-slate-100 border-slate-400/55",
    },
  };

  // --- DOM refs ---
  const fantasyTooltip = document.getElementById("fantasyTooltip");
  const ledStripBar = document.getElementById("ledStripBar");
  const ledAmbientFrame = document.getElementById("ledAmbientFrame");
  const ledModeBadge = document.getElementById("ledModeBadge");
  const ledSwatch = document.getElementById("ledSwatch");
  const ledHexLabel = document.getElementById("ledHexLabel");
  const ledBrightnessLabel = document.getElementById("ledBrightnessLabel");
  const ledEffectLabel = document.getElementById("ledEffectLabel");

  const wsDot = document.getElementById("wsDot");
  const wsText = document.getElementById("wsText");

  const scenesGrid = document.getElementById("scenesGrid");
  const manualColorInput = document.getElementById("manualColorInput");
  const manualEffectSelect = document.getElementById("manualEffectSelect");
  const manualBrightnessInput = document.getElementById("manualBrightnessInput");
  const flashTestBtn = document.getElementById("flashTestBtn");

  const audioDriverBadge = document.getElementById("audioDriverBadge");
  const musicStatusText = document.getElementById("musicStatusText");
  const musicSelect = document.getElementById("musicSelect");
  const playMusicBtn = document.getElementById("playMusicBtn");
  const stopMusicBtn = document.getElementById("stopMusicBtn");

  const volMaster = document.getElementById("volMaster");
  const volMusic = document.getElementById("volMusic");
  const volSfx = document.getElementById("volSfx");
  const volMasterVal = document.getElementById("volMasterVal");
  const volMusicVal = document.getElementById("volMusicVal");
  const volSfxVal = document.getElementById("volSfxVal");
  const sfxGrid = document.getElementById("sfxGrid");

  const roundBadge = document.getElementById("roundBadge");
  const nextTurnBtn = document.getElementById("nextTurnBtn");
  const clearCombatBtn = document.getElementById("clearCombatBtn");
  const seedCombatBtn = document.getElementById("seedCombatBtn");
  const addParticipantForm = document.getElementById("addParticipantForm");
  const partNameInput = document.getElementById("partName");
  const partInitInput = document.getElementById("partInit");
  const partHpInput = document.getElementById("partHp");
  const combatList = document.getElementById("combatList");

  function spriteImg(filename, sizeClass = "w-4 h-4") {
    return `<img src="/static/sprites/${encodeURIComponent(filename)}" alt="" class="pixel-art ${sizeClass} shrink-0" />`;
  }

  function escapeHtml(str) {
    return String(str)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  async function api(url, options = {}) {
    // Inject role + token into every request
    const sep = url.includes('?') ? '&' : '?';
    const authUrl = `${url}${sep}role=${DM_ROLE}&token=${encodeURIComponent(DM_TOKEN)}`;
    const res = await fetch(authUrl, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    if (res.status === 401 || res.status === 403) {
      localStorage.clear();
      window.location.replace('/');
      throw new Error('unauthorized');
    }
    if (!res.ok) {
      const errText = await res.text();
      console.error(`API error ${res.status}:`, errText);
      throw new Error(errText);
    }
    return res.json();
  }

  // --- Floating Tooltip Logic ---
  function positionTooltip(targetEl) {
    const rect = targetEl.getBoundingClientRect();
    const ttRect = fantasyTooltip.getBoundingClientRect();
    const pad = 10;

    let left = rect.left + rect.width / 2 - ttRect.width / 2;
    left = Math.max(pad, Math.min(window.innerWidth - ttRect.width - pad, left));

    let top = rect.top - ttRect.height - 8;
    if (top < pad) {
      top = rect.bottom + 8;
    }
    fantasyTooltip.style.left = `${Math.round(left)}px`;
    fantasyTooltip.style.top = `${Math.round(top)}px`;
  }

  function showConditionTooltip(targetEl, cond, activeLevel = 0) {
    if (!cond) return;
    let extraHtml = "";
    if (cond.levels && Array.isArray(cond.levels)) {
      extraHtml = `
        <div class="mt-2.5 pt-2 border-t border-amber-500/25 space-y-1">
          <div class="grid grid-cols-12 text-[10px] uppercase tracking-wider text-amber-300/80 font-semibold pb-0.5">
            <span class="col-span-3">Poz.</span>
            <span class="col-span-9">Efekt skumulowany</span>
          </div>
          ${cond.levels
            .map((row) => {
              const isHit = activeLevel >= row.level;
              const isDeath = row.level === 6 && isHit;
              return `
                <div class="grid grid-cols-12 items-start rounded px-1.5 py-0.5 text-[11px] ${
                  isDeath
                    ? "bg-rose-600/35 text-rose-100 font-bold"
                    : isHit
                      ? "bg-amber-500/20 text-amber-100 font-semibold"
                      : "text-slate-400"
                }">
                  <span class="col-span-3 font-mono">${row.level}${isHit ? " *" : ""}</span>
                  <span class="col-span-9">${escapeHtml(row.effect)}</span>
                </div>
              `;
            })
            .join("")}
        </div>
      `;
    }

    fantasyTooltip.innerHTML = `
      <div class="flex items-center gap-2.5 mb-2">
        <div class="w-8 h-8 rounded-lg bg-slate-900 border border-amber-400/35 flex items-center justify-center shrink-0">
          ${spriteImg(cond.sprite, "w-6 h-6")}
        </div>
        <div>
          <div class="font-fantasy font-bold text-sm text-amber-200 leading-tight">
            ${escapeHtml(cond.name_pl)}
          </div>
          <div class="text-[11px] text-slate-400">
            (${escapeHtml(cond.name_en)})${activeLevel > 0 ? ` — Poziom ${activeLevel}/6` : ""}
          </div>
        </div>
      </div>
      <p class="text-xs text-slate-200 leading-relaxed">${escapeHtml(cond.description)}</p>
      ${extraHtml}
    `;

    fantasyTooltip.classList.remove("hidden");
    positionTooltip(targetEl);
  }

  function hideTooltip() {
    fantasyTooltip.classList.add("hidden");
  }

  function bindTooltip(el, getCond, getLevel = () => 0) {
    el.addEventListener("mouseenter", () => showConditionTooltip(el, getCond(), getLevel()));
    el.addEventListener("focus", () => showConditionTooltip(el, getCond(), getLevel()));
    el.addEventListener("mouseleave", hideTooltip);
    el.addEventListener("blur", hideTooltip);
  }

  // --- LED Strip ---
  function applyLighting(lighting) {
    if (!lighting) return;
    state.lighting = lighting;

    const alpha = Math.max(0.12, lighting.brightness / 100);
    document.documentElement.style.setProperty("--led-color", lighting.color);
    document.documentElement.style.setProperty("--led-alpha", alpha.toFixed(2));

    const effects = ["effect-solid", "effect-pulse", "effect-flicker", "effect-flash"];
    [ledStripBar, ledAmbientFrame].forEach((el) => {
      el.classList.remove(...effects);
      el.classList.add(`effect-${lighting.effect}`);
    });

    ledModeBadge.textContent = `${lighting.mode} LED`;
    ledSwatch.style.backgroundColor = lighting.color;
    ledHexLabel.textContent = lighting.color.toUpperCase();
    ledBrightnessLabel.textContent = `${lighting.brightness}%`;
    ledEffectLabel.textContent = lighting.effect;

    if (lighting.effect !== "flash") {
      manualColorInput.value = lighting.color;
      manualEffectSelect.value = lighting.effect;
      manualBrightnessInput.value = lighting.brightness;
    }
  }

  // --- Scenes ---
  function renderScenes() {
    scenesGrid.innerHTML = "";
    for (const scene of state.scenes) {
      const isActive = state.activeScene === scene.id;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.style.setProperty("--scene-accent", scene.accent);
      btn.className = `scene-card text-left rounded-xl p-3.5 flex flex-col justify-between gap-2.5 ${
        isActive ? "active" : ""
      }`;

      const musicTag = scene.music
        ? `<span class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-slate-900/90 border border-slate-800">${spriteImg("music_note.png", "w-3.5 h-3.5")}<span>${escapeHtml(scene.music.replace(/\.[^.]+$/, ""))}</span></span>`
        : `<span class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-slate-900/90 border border-slate-800">${spriteImg("music_mute.png", "w-3.5 h-3.5")}<span>Cisza</span></span>`;

      const sfxTag = scene.sfx
        ? `<span class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-slate-900/90 border border-slate-800">${spriteImg("sfx_burst.png", "w-3.5 h-3.5")}<span>SFX</span></span>`
        : "";

      btn.innerHTML = `
        <div class="flex items-start justify-between gap-2">
          <div class="flex items-center gap-2.5">
            ${spriteImg(scene.sprite, "w-6 h-6")}
            <span class="font-fantasy font-bold text-sm text-amber-100">${escapeHtml(scene.name)}</span>
          </div>
          <span class="w-3 h-3 rounded-full border border-white/30 shrink-0 mt-1"
                style="background:${scene.color}; box-shadow: 0 0 8px ${scene.color}"></span>
        </div>
        <p class="text-xs text-slate-400 leading-relaxed">${escapeHtml(scene.subtitle)}</p>
        <div class="flex flex-wrap items-center gap-1.5 text-[11px] text-slate-300/90 pt-1 border-t border-slate-800/80">
          ${musicTag}
          ${sfxTag}
        </div>
      `;
      btn.addEventListener("click", async () => {
        const data = await api(`/api/scenes/${encodeURIComponent(scene.id)}`, {
          method: "POST",
        });
        applyFullState(data);
      });
      scenesGrid.appendChild(btn);
    }
  }

  // --- Audio & Soundboard ---
  function formatSfxMeta(filename) {
    if (SFX_META[filename]) return SFX_META[filename];
    const clean = filename.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ");
    return {
      sprite: "speaker_master.png",
      label: clean.charAt(0).toUpperCase() + clean.slice(1),
    };
  }

  function renderAudio(audio) {
    if (!audio) return;
    state.audio = audio;

    audioDriverBadge.textContent = `mixer: ${audio.driver}`;
    if (audio.is_playing_music && audio.current_music) {
      musicStatusText.textContent = `Odtwarzanie: ${audio.current_music}`;
      musicStatusText.className = "text-xs font-medium text-emerald-300";
    } else {
      musicStatusText.textContent = "Wyciszono";
      musicStatusText.className = "text-xs font-medium text-slate-400";
    }

    const prevSelected = musicSelect.value;
    musicSelect.innerHTML = "";
    for (const track of audio.music_files) {
      const opt = document.createElement("option");
      opt.value = track;
      opt.textContent = track;
      musicSelect.appendChild(opt);
    }
    if (audio.current_music && audio.music_files.includes(audio.current_music)) {
      musicSelect.value = audio.current_music;
    } else if (prevSelected && audio.music_files.includes(prevSelected)) {
      musicSelect.value = prevSelected;
    }

    volMaster.value = audio.volumes.master;
    volMusic.value = audio.volumes.music;
    volSfx.value = audio.volumes.sfx;
    volMasterVal.textContent = `${audio.volumes.master}%`;
    volMusicVal.textContent = `${audio.volumes.music}%`;
    volSfxVal.textContent = `${audio.volumes.sfx}%`;

    sfxGrid.innerHTML = "";
    for (const sfxFile of audio.sfx_files) {
      const meta = formatSfxMeta(sfxFile);
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        "flex items-center gap-2.5 px-3 py-2.5 rounded-xl bg-slate-900/90 hover:bg-amber-500/15 border border-slate-700/80 hover:border-amber-400/50 text-left transition active:scale-95";
      btn.innerHTML = `
        ${spriteImg(meta.sprite, "w-5 h-5")}
        <span class="text-xs sm:text-sm font-medium text-slate-100 truncate">${escapeHtml(meta.label)}</span>
      `;
      btn.addEventListener("click", () => {
        btn.classList.add("ring-2", "ring-amber-400/70");
        setTimeout(() => btn.classList.remove("ring-2", "ring-amber-400/70"), 220);
        api(`/api/audio/sfx/${encodeURIComponent(sfxFile)}`, { method: "POST" });
      });
      sfxGrid.appendChild(btn);
    }
  }

  // --- Combat Tracker ---
  function renderCombat(combat) {
    if (!combat) return;
    state.combat = combat;
    hideTooltip();

    roundBadge.textContent = `Runda ${combat.round_number}`;
    combatList.innerHTML = "";

    if (!combat.participants.length) {
      combatList.innerHTML = `
        <div class="rounded-xl border border-dashed border-slate-700 p-8 text-center text-sm text-slate-400">
          Brak uczestników w walce. Dodaj postać powyżej lub załaduj przykładową walkę.
        </div>
      `;
      return;
    }

    const conditions = combat.conditions || [];
    const condMap = new Map(conditions.map((c) => [c.id, c]));
    const exhaustionMeta = combat.exhaustion_meta || null;

    for (const p of combat.participants) {
      const isActive = p.id === combat.current_participant_id;
      const pct = Math.max(0, Math.min(100, Math.round((p.hp / p.max_hp) * 100)));
      const hpBarColor =
        p.hp === 0
          ? "bg-slate-600"
          : pct <= 25
            ? "bg-rose-500"
            : pct <= 55
              ? "bg-amber-500"
              : "bg-emerald-500";
      const exhaustionLevel = Number(p.exhaustion_level || 0);
      const isDrawerOpen = openStatusDrawers.has(p.id);

      const card = document.createElement("div");
      card.className = `rounded-xl p-3.5 border transition ${
        isActive
          ? "bg-amber-500/10 border-amber-400/70 shadow-lg shadow-amber-950/30"
          : "bg-slate-950/70 border-slate-800/90"
      }`;

      card.innerHTML = `
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="flex items-center gap-3 min-w-0">
            <button type="button" data-edit-init title="Kliknij, aby zmienić inicjatywę"
                    class="w-10 h-10 rounded-lg flex flex-col items-center justify-center shrink-0 border cursor-pointer hover:ring-2 hover:ring-amber-400/70 transition ${
              isActive
                ? "bg-amber-500 text-slate-950 border-amber-300 font-extrabold"
                : "bg-slate-900 text-amber-200 border-slate-700 font-bold"
            }">
              <span class="text-[9px] uppercase leading-none opacity-75">INI</span>
              <span class="text-sm leading-tight">${p.initiative}</span>
            </button>

            <div class="min-w-0">
              <div class="flex items-center gap-2 flex-wrap">
                <span class="font-semibold text-sm sm:text-base text-slate-100 truncate ${
                  p.hp === 0 || exhaustionLevel === 6 ? "line-through text-slate-500" : ""
                }">${escapeHtml(p.name)}</span>
                ${
                  isActive
                    ? `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider bg-amber-400 text-slate-950">Aktywna tura</span>`
                    : ""
                }
                ${
                  p.hp === 0
                    ? `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-rose-950 text-rose-300 border border-rose-500/40">0 HP</span>`
                    : ""
                }
              </div>

              <!-- HP bar -->
              <div class="flex items-center gap-2.5 mt-1.5">
                <div class="w-36 sm:w-48 h-2 rounded-full bg-slate-800 overflow-hidden">
                  <div class="h-full ${hpBarColor} transition-all duration-300" style="width: ${pct}%"></div>
                </div>
                <span class="font-mono text-xs text-slate-200">${p.hp} / ${p.max_hp} HP</span>
              </div>
            </div>
          </div>

          <!-- Quick HP controls + Delete -->
          <div class="flex items-center gap-1.5">
            ${[-5, -1, 1, 5]
              .map((delta) => {
                const isDmg = delta < 0;
                return `<button type="button" data-hp-delta="${delta}"
                  class="px-2 py-1 rounded-lg text-xs font-bold border transition active:scale-95 ${
                    isDmg
                      ? "bg-rose-500/15 hover:bg-rose-500/30 text-rose-200 border-rose-500/35"
                      : "bg-emerald-500/15 hover:bg-emerald-500/30 text-emerald-200 border-emerald-500/35"
                  }">${delta > 0 ? `+${delta}` : delta}</button>`;
              })
              .join("")}
            <button type="button" data-remove="1" title="Usuń uczestnika"
                    class="ml-1 px-2 py-1 rounded-lg text-xs text-slate-400 hover:text-rose-300 hover:bg-rose-500/15 border border-transparent hover:border-rose-500/30 transition">
              ✕
            </button>
          </div>
        </div>

        <!-- Active Statuses + Drawer Toggle -->
        <div class="flex flex-wrap items-center justify-between gap-2 mt-3 pt-2.5 border-t border-slate-800/70">
          <div data-active-statuses class="flex flex-wrap items-center gap-1.5"></div>
          <button type="button" data-toggle-drawer
                  class="px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition ${
                    isDrawerOpen
                      ? "bg-amber-500/20 text-amber-200 border-amber-400/50"
                      : "bg-slate-900/90 text-slate-300 border-slate-700 hover:border-amber-400/40"
                  }">
            ${isDrawerOpen ? "Ukryj stany ▲" : "+ Stany ▼"}
          </button>
        </div>

        <!-- Expandable All Official D&D Conditions Drawer -->
        <div data-status-drawer class="${isDrawerOpen ? "mt-3 pt-3 border-t border-slate-800/60 space-y-3" : "hidden"}">
          <div data-condition-grid class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-1.5"></div>
          <div data-exhaustion-bar class="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-slate-900/80 border border-slate-800 px-2.5 py-2"></div>
        </div>
      `;

      // Render active status badges on card
      const activeContainer = card.querySelector("[data-active-statuses]");
      if (p.statuses.length === 0 && exhaustionLevel === 0) {
        activeContainer.innerHTML = `<span class="text-[11px] text-slate-500 italic">Brak aktywnych stanów</span>`;
      } else {
        for (const statusId of p.statuses) {
          const cond = condMap.get(statusId);
          if (!cond) continue;
          const tone = TONE_CLASSES[cond.tone] || TONE_CLASSES.slate;
          const badge = document.createElement("button");
          badge.type = "button";
          badge.className = `inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs border transition hover:brightness-110 ${tone.badge}`;
          badge.innerHTML = `${spriteImg(cond.sprite, "w-4 h-4")}<span>${escapeHtml(cond.name_pl)}</span><span class="opacity-65 text-[10px]">✕</span>`;
          bindTooltip(badge, () => cond);
          badge.addEventListener("click", async () => {
            const updated = await api(`/api/combat/participants/${p.id}/status`, {
              method: "POST",
              body: JSON.stringify({ status: cond.id }),
            });
            renderCombat(updated);
          });
          activeContainer.appendChild(badge);
        }

        if (exhaustionLevel > 0 && exhaustionMeta) {
          const exBadge = document.createElement("div");
          exBadge.tabIndex = 0;
          exBadge.className = `inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs border ${
            exhaustionLevel >= 6
              ? "bg-rose-600/30 text-rose-100 border-rose-400/70 font-bold"
              : "bg-rose-500/20 text-rose-100 border-rose-400/55"
          }`;
          exBadge.innerHTML = `
            ${spriteImg(exhaustionMeta.sprite, "w-4 h-4")}
            <span>Wyczerpanie ${exhaustionLevel}/6</span>
            <button type="button" data-ex-step="-1" class="ml-0.5 px-1 rounded hover:bg-black/30 font-bold">-</button>
            <button type="button" data-ex-step="1" class="px-1 rounded hover:bg-black/30 font-bold">+</button>
          `;
          bindTooltip(exBadge, () => exhaustionMeta, () => exhaustionLevel);
          exBadge.querySelectorAll("[data-ex-step]").forEach((stepBtn) => {
            stepBtn.addEventListener("click", async (e) => {
              e.stopPropagation();
              const delta = Number(stepBtn.getAttribute("data-ex-step"));
              const nextLvl = Math.max(0, Math.min(6, exhaustionLevel + delta));
              const updated = await api(`/api/combat/participants/${p.id}/exhaustion`, {
                method: "POST",
                body: JSON.stringify({ level: nextLvl }),
              });
              renderCombat(updated);
            });
          });
          activeContainer.appendChild(exBadge);
        }
      }

      // Render condition grid inside drawer
      const condGrid = card.querySelector("[data-condition-grid]");
      for (const cond of conditions) {
        const isOn = p.statuses.includes(cond.id);
        const tone = TONE_CLASSES[cond.tone] || TONE_CLASSES.slate;
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `flex items-center gap-1.5 px-2 py-1.5 rounded-lg text-xs border text-left transition ${
          isOn
            ? tone.active
            : "bg-slate-900/75 text-slate-300 border-slate-800 hover:border-slate-600"
        }`;
        btn.innerHTML = `${spriteImg(cond.sprite, "w-4 h-4")}<span class="truncate">${escapeHtml(cond.name_pl)}</span>`;
        bindTooltip(btn, () => cond);
        btn.addEventListener("click", async () => {
          const updated = await api(`/api/combat/participants/${p.id}/status`, {
            method: "POST",
            body: JSON.stringify({ status: cond.id }),
          });
          renderCombat(updated);
        });
        condGrid.appendChild(btn);
      }

      // Render Exhaustion 0..6 selector inside drawer
      if (exhaustionMeta) {
        const exBar = card.querySelector("[data-exhaustion-bar]");
        const label = document.createElement("div");
        label.tabIndex = 0;
        label.className = "flex items-center gap-2 text-xs text-slate-200 font-medium cursor-help";
        label.innerHTML = `${spriteImg(exhaustionMeta.sprite, "w-4 h-4")}<span>Wyczerpanie (poziom):</span>`;
        bindTooltip(label, () => exhaustionMeta, () => exhaustionLevel);
        exBar.appendChild(label);

        const levelBtns = document.createElement("div");
        levelBtns.className = "flex items-center gap-1";
        for (let lvl = 0; lvl <= 6; lvl += 1) {
          const lBtn = document.createElement("button");
          lBtn.type = "button";
          const selected = exhaustionLevel === lvl;
          lBtn.className = `w-7 h-7 rounded-md text-xs font-bold border transition ${
            selected
              ? lvl === 6
                ? "bg-rose-600 text-white border-rose-300"
                : lvl > 0
                  ? "bg-amber-500 text-slate-950 border-amber-300"
                  : "bg-slate-600 text-white border-slate-400"
              : "bg-slate-950 text-slate-400 border-slate-700 hover:text-slate-100 hover:border-slate-500"
          }`;
          lBtn.textContent = String(lvl);
          bindTooltip(lBtn, () => exhaustionMeta, () => lvl);
          lBtn.addEventListener("click", async () => {
            const updated = await api(`/api/combat/participants/${p.id}/exhaustion`, {
              method: "POST",
              body: JSON.stringify({ level: lvl }),
            });
            renderCombat(updated);
          });
          levelBtns.appendChild(lBtn);
        }
        exBar.appendChild(levelBtns);
      }

      // Drawer toggle
      card.querySelector("[data-toggle-drawer]").addEventListener("click", () => {
        if (openStatusDrawers.has(p.id)) {
          openStatusDrawers.delete(p.id);
        } else {
          openStatusDrawers.add(p.id);
        }
        renderCombat(state.combat);
      });

      // HP controls
      card.querySelectorAll("[data-hp-delta]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const delta = Number(btn.getAttribute("data-hp-delta"));
          const updated = await api(`/api/combat/participants/${p.id}/hp`, {
            method: "POST",
            body: JSON.stringify({ delta }),
          });
          renderCombat(updated);
        });
      });

      // Edit Initiative inline
      card.querySelector("[data-edit-init]").addEventListener("click", async () => {
        const raw = prompt(`Nowa inicjatywa dla: ${p.name}`, String(p.initiative));
        if (raw === null) return;
        const parsed = parseInt(raw, 10);
        if (Number.isNaN(parsed)) return;

        const updated = await api(`/api/combat/participants/${p.id}/initiative`, {
          method: "POST",
          body: JSON.stringify({ initiative: parsed }),
        });
        renderCombat(updated);
      });

      // Flag toggles (is_player / is_hidden)
      const flagsBar = document.createElement("div");
      flagsBar.className = "flex flex-wrap items-center gap-2 mt-2 pt-2 border-t border-slate-800/60 text-xs";
      // is_player toggle
      const isPlayerBtn = document.createElement("button");
      isPlayerBtn.type = "button";
      isPlayerBtn.className = `px-2.5 py-0.5 rounded-full border transition font-semibold ${
        p.is_player
          ? "bg-emerald-500/25 text-emerald-200 border-emerald-400/60"
          : "bg-slate-900/70 text-slate-400 border-slate-700 hover:text-slate-200"
      }`;
      isPlayerBtn.textContent = p.is_player ? "✓ Gracz (PC)" : "○ Potwór / NPC";
      isPlayerBtn.addEventListener("click", async () => {
        const updated = await api(`/api/combat/participants/${p.id}/flags`, {
          method: "POST",
          body: JSON.stringify({ is_player: !p.is_player }),
        });
        renderCombat(updated);
      });
      // is_hidden toggle
      const isHiddenBtn = document.createElement("button");
      isHiddenBtn.type = "button";
      isHiddenBtn.className = `px-2.5 py-0.5 rounded-full border transition font-semibold ${
        p.is_hidden
          ? "bg-rose-500/25 text-rose-200 border-rose-400/60"
          : "bg-slate-900/70 text-slate-400 border-slate-700 hover:text-slate-200"
      }`;
      isHiddenBtn.textContent = p.is_hidden ? "👁 Ukryty (gracze nie widzą)" : "👁 Widoczny";
      isHiddenBtn.addEventListener("click", async () => {
        const updated = await api(`/api/combat/participants/${p.id}/flags`, {
          method: "POST",
          body: JSON.stringify({ is_hidden: !p.is_hidden }),
        });
        renderCombat(updated);
      });
      flagsBar.appendChild(isPlayerBtn);
      flagsBar.appendChild(isHiddenBtn);
      card.appendChild(flagsBar);

      // Remove participant
      card.querySelector("[data-remove]").addEventListener("click", async () => {
        openStatusDrawers.delete(p.id);
        const updated = await api(`/api/combat/participants/${p.id}`, {
          method: "DELETE",
        });
        renderCombat(updated);
      });

      combatList.appendChild(card);
    }
  }

  function applyFullState(payload) {
    if (!payload) return;
    state.activeScene = payload.active_scene;
    if (payload.scenes) state.scenes = payload.scenes;
    renderScenes();
    applyLighting(payload.lighting);
    renderAudio(payload.audio);
    renderCombat(payload.combat);
  }

  // --- Manual LED Controls ---
  let ledTimer = null;
  function pushManualLighting() {
    clearTimeout(ledTimer);
    ledTimer = setTimeout(() => {
      api("/api/lighting", {
        method: "POST",
        body: JSON.stringify({
          color: manualColorInput.value,
          brightness: Number(manualBrightnessInput.value),
          effect: manualEffectSelect.value,
        }),
      });
    }, 60);
  }

  manualColorInput.addEventListener("input", pushManualLighting);
  manualEffectSelect.addEventListener("change", pushManualLighting);
  manualBrightnessInput.addEventListener("input", pushManualLighting);
  flashTestBtn.addEventListener("click", () => {
    api("/api/lighting/flash", {
      method: "POST",
      body: JSON.stringify({ color: "#f8fafc", duration_ms: 450 }),
    });
  });

  // --- Music & Volume Controls ---
  playMusicBtn.addEventListener("click", () => {
    if (!musicSelect.value) return;
    api("/api/audio/music/play", {
      method: "POST",
      body: JSON.stringify({ filename: musicSelect.value }),
    });
  });

  stopMusicBtn.addEventListener("click", () => {
    api("/api/audio/music/stop", { method: "POST" });
  });

  let volumeTimer = null;
  function scheduleVolumeUpdate() {
    volMasterVal.textContent = `${volMaster.value}%`;
    volMusicVal.textContent = `${volMusic.value}%`;
    volSfxVal.textContent = `${volSfx.value}%`;
    clearTimeout(volumeTimer);
    volumeTimer = setTimeout(() => {
      api("/api/audio/volume", {
        method: "POST",
        body: JSON.stringify({
          master: Number(volMaster.value),
          music: Number(volMusic.value),
          sfx: Number(volSfx.value),
        }),
      });
    }, 50);
  }

  panicBtn.addEventListener('click', async () => {
      panicBtn.style.transform = 'scale(0.95)';
      setTimeout(() => panicBtn.style.transform = '', 150);
      await api('/api/audio/panic', { method: 'POST' });
    });

  [volMaster, volMusic, volSfx].forEach((slider) =>
    slider.addEventListener("input", scheduleVolumeUpdate)
  );

  // --- Combat Tracker Events ---
  addParticipantForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = partNameInput.value.trim();
    if (!name) return;
    const isPlayer = document.getElementById("partIsPlayer")?.checked ?? false;
    const isHidden = document.getElementById("partIsHidden")?.checked ?? false;
    const updated = await api("/api/combat/participants", {
      method: "POST",
      body: JSON.stringify({
        name,
        initiative: Number(partInitInput.value),
        max_hp: Number(partHpInput.value),
        is_player: isPlayer,
        is_hidden: isHidden,
      }),
    });
    partNameInput.value = "";
    renderCombat(updated);
  });

  nextTurnBtn.addEventListener("click", async () => {
    const updated = await api("/api/combat/next-turn", { method: "POST" });
    renderCombat(updated);
  });

  clearCombatBtn.addEventListener("click", async () => {
    openStatusDrawers.clear();
    const updated = await api("/api/combat/clear", { method: "POST" });
    renderCombat(updated);
  });

  // seedCombatBtn.addEventListener("click", async () => {
  //   const updated = await api("/api/combat/seed", { method: "POST" });
  //   renderCombat(updated);
  // });

  clearCombatBtn.addEventListener("click", async () => {
    openStatusDrawers.clear();
    const updated = await api("/api/combat/clear", { method: "POST" });
    renderCombat(updated);
  });

  const endEncounterBtn = document.getElementById("endEncounterBtn");
  if (endEncounterBtn) {
    endEncounterBtn.addEventListener("click", async () => {
      if (state.combat && state.combat.participants) {
        state.combat.participants
          .filter((p) => !p.is_player)
          .forEach((m) => openStatusDrawers.delete(m.id));
      }
      const updated = await api("/api/combat/end-encounter", {
        method: "POST",
      });
      renderCombat(updated);
    });
  }

  // --- WebSocket Connection ---
  function connectWebSocket() {
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${proto}//${window.location.host}/ws?role=${DM_ROLE}&token=${encodeURIComponent(DM_TOKEN)}`);

    ws.onopen = () => {
      wsDot.className = "w-2 h-2 rounded-full bg-emerald-400";
      wsText.textContent = "WebSocket Aktywny";
    };

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      switch (msg.type) {
        case "full_state":
          applyFullState(msg.payload);
          break;
        case "scene_update":
          state.activeScene = msg.payload.active_scene;
          renderScenes();
          break;
        case "lighting_update":
          applyLighting(msg.payload);
          break;
        case "audio_update":
          renderAudio(msg.payload);
          break;
        case "combat_update":
          renderCombat(msg.payload);
          break;
      }
    };

    ws.onclose = () => {
      wsDot.className = "w-2 h-2 rounded-full bg-rose-400 animate-pulse";
      wsText.textContent = "Rozłączono — ponawianie...";
      setTimeout(connectWebSocket, 1800);
    };
  }

  // --- Custom Encounter Builder (localStorage + api) ---
  const ENCOUNTERS_KEY = "dm_deck_custom_encounters";
  let draftMobs = [];

  const encounterModal = document.getElementById("encounterModal");
  const openEncountersBtn = document.getElementById("openEncountersBtn");
  const closeEncounterModalBtn = document.getElementById("closeEncounterModalBtn");
  const addDraftMobBtn = document.getElementById("addDraftMobBtn");
  const saveEncounterBtn = document.getElementById("saveEncounterBtn");
  const draftMobListEl = document.getElementById("draftMobList");
  const savedEncountersListEl = document.getElementById("savedEncountersList");

  const getSavedEncounters = () =>
    JSON.parse(localStorage.getItem(ENCOUNTERS_KEY) || "[]");
  const setSavedEncounters = (list) =>
    localStorage.setItem(ENCOUNTERS_KEY, JSON.stringify(list));

  function renderDraftMobs() {
    if (!draftMobListEl) return;
    if (!draftMobs.length) {
      draftMobListEl.innerHTML =
        '<p class="text-slate-500 italic">Brak dodanych przeciwników...</p>';
      return;
    }
    draftMobListEl.innerHTML = draftMobs
      .map(
        (m, idx) => `
      <div class="flex items-center justify-between bg-slate-900/90 px-2.5 py-1.5 rounded-lg border border-slate-800">
        <div>
          <span class="font-semibold text-slate-200">${m.count}x ${escapeHtml(m.name)}</span>
          <span class="text-slate-400 ml-2">(HP: ${m.hp}, Inicj: ${m.init}${m.hidden ? ", Ukryty" : ""})</span>
        </div>
        <button type="button" data-idx="${idx}" class="remove-draft-mob text-rose-400 hover:text-rose-300 px-1.5 font-bold">&times;</button>
      </div>`
      )
      .join("");

    draftMobListEl.querySelectorAll(".remove-draft-mob").forEach((btn) => {
      btn.addEventListener("click", () => {
        draftMobs.splice(Number(btn.dataset.idx), 1);
        renderDraftMobs();
      });
    });
  }

  function renderSavedEncounters() {
    if (!savedEncountersListEl) return;
    const list = getSavedEncounters();
    if (!list.length) {
      savedEncountersListEl.innerHTML =
        '<p class="text-xs text-slate-500 italic">Brak zapisanych starć. Stwórz pierwsze po lewej.</p>';
      return;
    }

    savedEncountersListEl.innerHTML = list
      .map((enc) => {
        const summary = enc.mobs
          .map((m) => `${m.count}x ${escapeHtml(m.name)}`)
          .join(", ");
        return `
        <div class="bg-slate-950/80 border border-slate-800 rounded-xl p-3 space-y-2">
          <div class="flex items-start justify-between gap-2">
            <div>
              <h4 class="font-semibold text-sm text-amber-200">${escapeHtml(enc.title)}</h4>
              <p class="text-[11px] text-slate-400 mt-0.5">${summary}</p>
            </div>
            <button type="button" data-id="${enc.id}" class="delete-enc-btn text-slate-500 hover:text-rose-400 text-xs">Usuń</button>
          </div>
          <button type="button" data-id="${enc.id}"
                  class="load-enc-btn w-full py-1.5 rounded-lg bg-amber-500/20 hover:bg-amber-500/35 text-amber-200 border border-amber-400/40 text-xs font-semibold transition">
            ⚔️ Wrzuć do Trackera Walki
          </button>
        </div>`;
      })
      .join("");

    savedEncountersListEl.querySelectorAll(".delete-enc-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const updated = getSavedEncounters().filter(
          (e) => e.id !== Number(btn.dataset.id)
        );
        setSavedEncounters(updated);
        renderSavedEncounters();
      });
    });

    savedEncountersListEl.querySelectorAll(".load-enc-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const enc = getSavedEncounters().find(
          (e) => e.id === Number(btn.dataset.id)
        );
        if (!enc) return;

        btn.disabled = true;
        btn.textContent = "Dodawanie...";

        let latestCombatState = null;
        for (const mob of enc.mobs) {
          for (let i = 1; i <= mob.count; i++) {
            const suffix = mob.count > 1 ? ` #${i}` : "";
            const jitter = mob.varyInit ? Math.floor(Math.random() * 5) - 2 : 0;

            latestCombatState = await api("/api/combat/participants", {
              method: "POST",
              body: JSON.stringify({
                name: `${mob.name}${suffix}`,
                initiative: mob.init + jitter,
                max_hp: mob.hp,
                is_player: false,
                is_hidden: mob.hidden,
              }),
            });
          }
        }

        if (latestCombatState) renderCombat(latestCombatState);
        encounterModal.classList.add("hidden");
      });
    });
  }

  if (encounterModal && openEncountersBtn) {
    openEncountersBtn.addEventListener("click", () => {
      renderSavedEncounters();
      encounterModal.classList.remove("hidden");
    });

    closeEncounterModalBtn.addEventListener("click", () =>
      encounterModal.classList.add("hidden")
    );

    encounterModal.addEventListener("click", (e) => {
      if (e.target === encounterModal) encounterModal.classList.add("hidden");
    });

    addDraftMobBtn.addEventListener("click", () => {
      const nameInput = document.getElementById("draftMobName");
      const name = nameInput.value.trim();
      if (!name) return;

      const count = Math.max(
        1,
        parseInt(document.getElementById("draftMobCount").value, 10) || 1
      );
      const init =
        parseInt(document.getElementById("draftMobInit").value, 10) || 10;
      const hp = Math.max(
        1,
        parseInt(document.getElementById("draftMobHp").value, 10) || 10
      );
      const hidden = document.getElementById("draftMobHidden").checked;
      const varyInit = document.getElementById("draftMobRollInit").checked;

      draftMobs.push({ name, count, init, hp, hidden, varyInit });
      nameInput.value = "";
      renderDraftMobs();
    });

    saveEncounterBtn.addEventListener("click", () => {
      const titleInput = document.getElementById("encTitle");
      const title = titleInput.value.trim() || "Starcie bez nazwy";
      if (!draftMobs.length) {
        alert("Dodaj przynajmniej jednego przeciwnika do starcia!");
        return;
      }
      const list = getSavedEncounters();
      list.push({ id: Date.now(), title, mobs: [...draftMobs] });
      setSavedEncounters(list);

      draftMobs = [];
      titleInput.value = "";
      renderDraftMobs();
      renderSavedEncounters();
    });
  }

  // Initial load + live WS
  api("/api/state").then(applyFullState).catch(console.error);
  connectWebSocket();
})();

