/**
 * CAPTAIN SHIELD: Operational Command Center
 * Client-side Controller & Dynamic Telemetry Engine
 * Pure Vanilla JavaScript (No External JS Frameworks)
 */

(function () {
  'use strict';

  // State Management
  let soundEnabled = true;
  let activeFilter = 'all';
  let searchTerm = '';
  let audioCtx = null;

  // DOM Elements Cache
  const cardsContainer = document.getElementById('nodes-container');
  const metricTotal = document.getElementById('metric-total');
  const metricOnline = document.getElementById('metric-online');
  const metricDegraded = document.getElementById('metric-degraded');
  const metricOffline = document.getElementById('metric-offline');
  const metricHealthScore = document.getElementById('metric-health-score');
  const healthProgressBar = document.getElementById('health-progress-bar');
  const healthBadge = document.getElementById('health-badge');
  const terminalLog = document.getElementById('terminal-log');
  const restoreAllBtn = document.getElementById('btn-restore-all');
  const breachSimulationBtn = document.getElementById('btn-breach-sim');
  const resetFleetBtn = document.getElementById('btn-reset-fleet');
  const soundToggleBtn = document.getElementById('btn-sound-toggle');
  const searchInput = document.getElementById('search-input');
  const filterButtons = document.querySelectorAll('.filter-btn');
  const createNodeModal = document.getElementById('create-node-modal');
  const openModalBtn = document.getElementById('btn-open-modal');
  const closeModalBtn = document.getElementById('btn-close-modal');
  const createNodeForm = document.getElementById('create-node-form');
  const liveClock = document.getElementById('live-clock');

  // Helper to obtain CSRF token
  function getCsrfToken() {
    const metaTag = document.querySelector('meta[name="csrf-token"]');
    if (metaTag) return metaTag.getAttribute('content');
    const inputToken = document.querySelector('[name=csrfmiddlewaretoken]');
    if (inputToken) return inputToken.value;
    const cookie = document.cookie.split('; ').find(row => row.startsWith('csrftoken='));
    return cookie ? cookie.split('=')[1] : '';
  }

  // Audio synthesis for cyber/tactical sound effects (Web Audio API)
  function initAudio() {
    if (!audioCtx) {
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      if (AudioContext) {
        audioCtx = new AudioContext();
      }
    }
  }

  function playAlertSound(type = 'outage') {
    if (!soundEnabled) return;
    try {
      initAudio();
      if (!audioCtx) return;
      if (audioCtx.state === 'suspended') {
        audioCtx.resume();
      }

      const now = audioCtx.currentTime;
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();

      osc.connect(gain);
      gain.connect(audioCtx.destination);

      if (type === 'outage') {
        // High-low alarm drop
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(440, now);
        osc.frequency.exponentialRampToValueAtTime(110, now + 0.35);

        gain.gain.setValueAtTime(0.2, now);
        gain.gain.exponentialRampToValueAtTime(0.01, now + 0.35);

        osc.start(now);
        osc.stop(now + 0.35);
      } else if (type === 'restore') {
        // Uplifting high synth chord
        osc.type = 'sine';
        osc.frequency.setValueAtTime(260, now);
        osc.frequency.exponentialRampToValueAtTime(520, now + 0.25);

        gain.gain.setValueAtTime(0.15, now);
        gain.gain.exponentialRampToValueAtTime(0.01, now + 0.25);

        osc.start(now);
        osc.stop(now + 0.25);
      }
    } catch (e) {
      console.warn('Audio synthesis issue:', e);
    }
  }

  // Live Clock Updater
  function updateLiveClock() {
    if (!liveClock) return;
    const now = new Date();
    const utcHours = String(now.getUTCHours()).padStart(2, '0');
    const utcMins = String(now.getUTCMinutes()).padStart(2, '0');
    const utcSecs = String(now.getUTCSeconds()).padStart(2, '0');
    const localTime = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    liveClock.innerHTML = `
      <span class="text-cyan-400 font-mono tracking-wider font-semibold">UTC ${utcHours}:${utcMins}:${utcSecs}</span>
      <span class="text-slate-500 font-mono">|</span>
      <span class="text-slate-400 font-mono">${localTime} LOCAL</span>
    `;
  }
  setInterval(updateLiveClock, 1000);
  updateLiveClock();

  // Logging to the telemetry console
  function logEvent(title, detail, type = 'info') {
    if (!terminalLog) return;
    const now = new Date();
    const timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    
    let colorClass = 'text-cyan-400';
    let badgeClass = 'bg-cyan-900/40 text-cyan-300 border-cyan-700/50';

    if (type === 'critical' || type === 'offline') {
      colorClass = 'text-rose-400';
      badgeClass = 'bg-rose-950/70 text-rose-300 border-rose-600/50';
    } else if (type === 'warning' || type === 'degraded') {
      colorClass = 'text-amber-300';
      badgeClass = 'bg-amber-950/70 text-amber-300 border-amber-600/50';
    } else if (type === 'success' || type === 'online') {
      colorClass = 'text-emerald-400';
      badgeClass = 'bg-emerald-950/70 text-emerald-300 border-emerald-600/50';
    }

    const logEntry = document.createElement('div');
    logEntry.className = 'font-mono text-xs py-1 border-b border-slate-800/60 flex items-start gap-2.5 transition-all';
    logEntry.innerHTML = `
      <span class="text-slate-500 shrink-0 select-none">[${timeStr}]</span>
      <span class="px-1.5 py-0.5 rounded text-[10px] uppercase font-bold border ${badgeClass} shrink-0">${type}</span>
      <div class="flex-1 break-words">
        <span class="font-bold ${colorClass}">${title}</span>: 
        <span class="text-slate-300">${detail}</span>
      </div>
    `;

    terminalLog.insertBefore(logEntry, terminalLog.firstChild);

    // Limit log size to 100 entries to prevent memory buildup
    if (terminalLog.children.length > 100) {
      terminalLog.removeChild(terminalLog.lastChild);
    }
  }

  // Update Summary Dashboard Counters and Progress Bar
  function updateSummaryMetrics(summary) {
    if (!summary) return;

    if (metricTotal) metricTotal.textContent = summary.total;
    if (metricOnline) metricOnline.textContent = summary.online;
    if (metricDegraded) metricDegraded.textContent = summary.degraded;
    if (metricOffline) metricOffline.textContent = summary.offline;
    if (metricHealthScore) metricHealthScore.textContent = `${summary.health_percentage}%`;

    if (healthProgressBar) {
      healthProgressBar.style.width = `${summary.health_percentage}%`;
      // Update color based on health percentage
      healthProgressBar.className = 'h-full transition-all duration-700 rounded-full ' +
        (summary.health_percentage >= 80 ? 'bg-gradient-to-r from-emerald-500 to-teal-400' :
         summary.health_percentage >= 40 ? 'bg-gradient-to-r from-amber-500 to-yellow-400' :
         'bg-gradient-to-r from-rose-600 to-red-500');
    }

    if (healthBadge) {
      if (summary.health_percentage >= 80) {
        healthBadge.textContent = 'OPTIMAL';
        healthBadge.className = 'px-2 py-0.5 rounded text-[11px] font-bold tracking-wider uppercase border border-emerald-500/40 bg-emerald-500/20 text-emerald-400';
      } else if (summary.health_percentage >= 40) {
        healthBadge.textContent = 'DEGRADED';
        healthBadge.className = 'px-2 py-0.5 rounded text-[11px] font-bold tracking-wider uppercase border border-amber-500/40 bg-amber-500/20 text-amber-300';
      } else {
        healthBadge.textContent = 'CRITICAL DEFENSE BREACH';
        healthBadge.className = 'px-2 py-0.5 rounded text-[11px] font-bold tracking-wider uppercase border border-rose-500/40 bg-rose-500/20 text-rose-400 animate-pulse';
      }
    }
  }

  // Dynamic Card Update Function
  function updateCardDOM(cardElement, newStatus, reason = '') {
    if (!cardElement) return;

    // Set dataset attribute for filtering
    cardElement.dataset.status = newStatus;

    // Remove old flash classes to re-trigger animation
    cardElement.classList.remove('card-flash-red', 'card-flash-yellow', 'online-glow', 'degraded-glow', 'offline-glow');
    void cardElement.offsetWidth; // Force DOM reflow

    // Get sub-elements
    const topAccentStrip = cardElement.querySelector('.card-accent-strip');
    const statusPill = cardElement.querySelector('.card-status-pill');
    const statusDotPing = cardElement.querySelector('.card-dot-ping');
    const statusDotCore = cardElement.querySelector('.card-dot-core');
    const statusText = cardElement.querySelector('.card-status-text');
    const outageBtn = cardElement.querySelector('[data-action="induce-outage"]');
    const restoreBtn = cardElement.querySelector('[data-action="restore-node"]');
    const healthTag = cardElement.querySelector('.card-health-tag');

    if (newStatus === 'Offline') {
      // Offline Styles (Red)
      cardElement.className = 'node-card group relative rounded-xl border border-rose-500/70 bg-gradient-to-b from-rose-950/50 via-[#021c15]/95 to-[#01140e]/95 p-5 transition-all duration-300 hover:shadow-2xl overflow-hidden card-flash-red offline-glow backdrop-blur-md';

      if (topAccentStrip) {
        topAccentStrip.className = 'card-accent-strip absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-rose-600 via-red-500 to-rose-600 shadow-[0_0_12px_rgba(239,68,68,0.8)]';
      }

      if (statusPill) {
        statusPill.className = 'card-status-pill inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider border border-rose-500/50 bg-rose-500/20 text-rose-300 shadow-[0_0_15px_rgba(239,68,68,0.35)]';
      }
      if (statusDotPing) {
        statusDotPing.className = 'card-dot-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75 animate-ping';
      }
      if (statusDotCore) {
        statusDotCore.className = 'card-dot-core relative inline-flex rounded-full h-2 w-2 bg-rose-500';
      }
      if (statusText) statusText.textContent = 'OFFLINE';

      if (outageBtn) {
        outageBtn.disabled = true;
        outageBtn.className = 'cursor-not-allowed opacity-40 px-3 py-2 text-xs font-semibold rounded-lg bg-emerald-950 text-slate-500 border border-emerald-900 transition-all flex items-center justify-center gap-1.5 w-full';
        outageBtn.innerHTML = `
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636"></path></svg>
          <span>OUTAGE ACTIVE</span>
        `;
      }

      if (restoreBtn) {
        restoreBtn.classList.remove('hidden');
        restoreBtn.className = 'px-3 py-2 text-xs font-semibold rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white shadow-[0_0_18px_rgba(16,185,129,0.4)] transition-all flex items-center justify-center gap-1.5 w-full border border-emerald-400/50';
      }

      if (healthTag) {
        healthTag.textContent = 'CRITICAL FAILURE';
        healthTag.className = 'card-health-tag text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-rose-950/80 text-rose-300 border border-rose-700/50';
      }

    } else if (newStatus === 'Degraded') {
      // Degraded Styles (Yellow / Amber)
      cardElement.className = 'node-card group relative rounded-xl border border-amber-400/70 bg-gradient-to-b from-amber-950/40 via-[#021c15]/95 to-[#01140e]/95 p-5 transition-all duration-300 hover:shadow-2xl overflow-hidden card-flash-yellow degraded-glow backdrop-blur-md';

      if (topAccentStrip) {
        topAccentStrip.className = 'card-accent-strip absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-amber-500 via-yellow-400 to-amber-500 shadow-[0_0_12px_rgba(245,158,11,0.8)]';
      }

      if (statusPill) {
        statusPill.className = 'card-status-pill inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider border border-amber-400/50 bg-amber-500/20 text-amber-300 shadow-[0_0_15px_rgba(245,158,11,0.35)]';
      }
      if (statusDotPing) {
        statusDotPing.className = 'card-dot-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75 animate-ping';
      }
      if (statusDotCore) {
        statusDotCore.className = 'card-dot-core relative inline-flex rounded-full h-2 w-2 bg-amber-400';
      }
      if (statusText) statusText.textContent = 'DEGRADED';

      if (outageBtn) {
        outageBtn.disabled = false;
        outageBtn.className = 'cursor-pointer px-3 py-2 text-xs font-semibold rounded-lg bg-rose-700/80 hover:bg-rose-600 text-white border border-rose-500/50 hover:shadow-[0_0_15px_rgba(239,68,68,0.5)] transition-all flex items-center justify-center gap-1.5 w-full';
        outageBtn.innerHTML = `
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path></svg>
          <span>INDUCE COMPLETE OUTAGE</span>
        `;
      }

      if (restoreBtn) {
        restoreBtn.classList.remove('hidden');
        restoreBtn.className = 'px-3 py-2 text-xs font-semibold rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white transition-all flex items-center justify-center gap-1.5 w-full border border-emerald-400/50';
      }

      if (healthTag) {
        healthTag.textContent = 'UNSTABLE';
        healthTag.className = 'card-health-tag text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-amber-950/80 text-amber-300 border border-amber-700/50';
      }

    } else {
      // Online Styles (Neon Emerald & Sage Accents)
      cardElement.className = 'node-card group relative rounded-xl border border-emerald-500/50 bg-[#03231c]/90 p-5 transition-all duration-300 hover:border-emerald-400 hover:shadow-2xl overflow-hidden online-glow backdrop-blur-md';

      if (topAccentStrip) {
        topAccentStrip.className = 'card-accent-strip absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-emerald-400 via-teal-300 to-mint-400 shadow-[0_0_12px_rgba(52,211,153,0.8)]';
      }

      if (statusPill) {
        statusPill.className = 'card-status-pill inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider border border-emerald-400/50 bg-emerald-500/20 text-emerald-300 shadow-[0_0_12px_rgba(16,185,129,0.3)]';
      }
      if (statusDotPing) {
        statusDotPing.className = 'card-dot-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75 animate-ping';
      }
      if (statusDotCore) {
        statusDotCore.className = 'card-dot-core relative inline-flex rounded-full h-2 w-2 bg-emerald-400 shadow-[0_0_6px_#34d399]';
      }
      if (statusText) statusText.textContent = 'ONLINE';

      if (outageBtn) {
        outageBtn.disabled = false;
        outageBtn.className = 'cursor-pointer px-3 py-2 text-xs font-semibold rounded-lg bg-rose-600/20 hover:bg-rose-600 hover:text-white text-rose-300 border border-rose-500/40 hover:shadow-[0_0_15px_rgba(239,68,68,0.5)] transition-all flex items-center justify-center gap-1.5 w-full';
        outageBtn.innerHTML = `
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path></svg>
          <span>INDUCE OUTAGE</span>
        `;
      }

      if (restoreBtn) {
        restoreBtn.classList.add('hidden');
      }

      if (healthTag) {
        healthTag.textContent = 'NOMINAL';
        healthTag.className = 'card-health-tag text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-emerald-950/90 text-emerald-200 border border-emerald-600/50 font-medium';
      }
    }

    applyFiltering();
  }

  // Handle Induce Outage Action via Asynchronous Fetch
  async function handleInduceOutage(nodeId, buttonElement) {
    if (!nodeId) return;

    // Set loading state on clicked button
    const originalContent = buttonElement.innerHTML;
    buttonElement.disabled = true;
    buttonElement.innerHTML = `
      <svg class="w-3.5 h-3.5 animate-spin" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
      </svg>
      <span>TRANSMITTING OUTAGE...</span>
    `;

    try {
      const response = await fetch(`/api/nodes/${nodeId}/induce-outage/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrfToken(),
        },
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || `HTTP ${response.status}`);
      }

      const data = await response.json();

      if (!data.success) {
        throw new Error(data.error || 'Server reported failure.');
      }

      // Play tactical outage alert sound
      playAlertSound('outage');

      // Log ground zero outage
      const target = data.target_node;
      logEvent('GROUND ZERO OUTAGE', `Node '${target.node_name}' successfully knocked OFFLINE via command center trigger.`, 'offline');

      // Update affected cards dynamically in the DOM without refresh
      if (Array.isArray(data.affected_nodes)) {
        data.affected_nodes.forEach((affected, index) => {
          const cardEl = document.querySelector(`.node-card[data-node-id="${affected.id}"]`);
          if (cardEl) {
            // Apply delay to cascade visuals for dramatic propagation effect
            setTimeout(() => {
              updateCardDOM(cardEl, affected.health_status, affected.reason);
            }, index * 40);
          }

          // Telemetry log for cascading nodes
          if (affected.id !== target.id) {
            const logType = affected.health_status === 'Offline' ? 'critical' : 'warning';
            logEvent(
              `CASCADE [Depth ${affected.cascade_depth}]`,
              `'${affected.node_name}' updated to ${affected.health_status.toUpperCase()}. ${affected.reason}`,
              logType
            );
          }
        });
      }

      // Update Header Metrics
      updateSummaryMetrics(data.system_summary);

    } catch (err) {
      console.error('Failed to induce outage:', err);
      logEvent('COMMAND FAILED', `Failed to induce outage on node #${nodeId}: ${err.message}`, 'critical');
      buttonElement.disabled = false;
      buttonElement.innerHTML = originalContent;
      alert(`Outage transmission failed: ${err.message}`);
    }
  }

  // Handle Restore Single Node Action
  async function handleRestoreNode(nodeId, buttonElement) {
    if (!nodeId) return;

    buttonElement.disabled = true;
    buttonElement.textContent = 'RESTORING...';

    try {
      const response = await fetch(`/api/nodes/${nodeId}/restore/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrfToken(),
        },
      });

      const data = await response.json();
      if (!data.success) throw new Error(data.error);

      playAlertSound('restore');

      const restored = data.restored_node;
      logEvent('SUBSYSTEM RESTORED', `'${restored.node_name}' reboot sequence complete -> ONLINE.`, 'online');

      const cardEl = document.querySelector(`.node-card[data-node-id="${nodeId}"]`);
      if (cardEl) {
        updateCardDOM(cardEl, 'Online');
      }

      updateSummaryMetrics(data.system_summary);

    } catch (err) {
      console.error('Failed to restore node:', err);
      buttonElement.disabled = false;
      buttonElement.textContent = 'RESTORE';
      logEvent('RESTORE FAILED', err.message, 'critical');
    }
  }

  // Handle Restore All Nodes
  async function handleRestoreAll() {
    if (restoreAllBtn) {
      restoreAllBtn.disabled = true;
      restoreAllBtn.innerHTML = `
        <svg class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
        <span>RESTORING ALL FLEET SYSTEMS...</span>
      `;
    }

    try {
      const response = await fetch('/api/nodes/restore-all/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrfToken(),
        },
      });

      const data = await response.json();
      if (!data.success) throw new Error(data.error);

      playAlertSound('restore');
      logEvent('FLEET-WIDE REBOOT', 'All defense grid nodes successfully re-synchronized and brought ONLINE.', 'online');

      // Update all cards in DOM to Online
      const allCards = document.querySelectorAll('.node-card');
      allCards.forEach((card, idx) => {
        setTimeout(() => {
          updateCardDOM(card, 'Online');
        }, idx * 25);
      });

      updateSummaryMetrics(data.system_summary);

    } catch (err) {
      console.error('Failed to restore all:', err);
      logEvent('RESTORE ERROR', err.message, 'critical');
    } finally {
      if (restoreAllBtn) {
        restoreAllBtn.disabled = false;
        restoreAllBtn.innerHTML = `
          <svg class="w-4 h-4 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path></svg>
          <span>RESTORE ALL SYSTEMS</span>
        `;
      }
    }
  }

  // Breach Simulation: Knock out the Core Reactor (Node 1)
  function handleBreachSimulation() {
    const coreCard = document.querySelector('.node-card');
    if (!coreCard) return;
    const coreId = coreCard.dataset.nodeId;
    const outageBtn = coreCard.querySelector('[data-action="induce-outage"]');
    if (outageBtn) {
      handleInduceOutage(coreId, outageBtn);
    }
  }

  // Reset Fleet to Default Sample Configuration
  async function handleResetFleet() {
    if (!confirm('Reset all nodes to standard Captain Shield fleet configuration?')) return;
    try {
      const response = await fetch('/api/nodes/reset-sample/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrfToken(),
        },
      });

      const data = await response.json();
      if (!data.success) throw new Error(data.error);

      window.location.reload();
    } catch (err) {
      alert(`Reset failed: ${err.message}`);
    }
  }

  // Filtering & Search
  function applyFiltering() {
    const cards = document.querySelectorAll('.node-card');
    cards.forEach(card => {
      const status = card.dataset.status ? card.dataset.status.toLowerCase() : '';
      const name = card.dataset.nodeName ? card.dataset.nodeName.toLowerCase() : '';
      const type = card.dataset.nodeType ? card.dataset.nodeType.toLowerCase() : '';

      const matchesStatus = (activeFilter === 'all') || (status === activeFilter.toLowerCase());
      const matchesSearch = !searchTerm || name.includes(searchTerm) || type.includes(searchTerm);

      if (matchesStatus && matchesSearch) {
        card.style.display = '';
      } else {
        card.style.display = 'none';
      }
    });
  }

  // Create Node Dynamically via Modal
  async function handleCreateNode(event) {
    event.preventDefault();
    const nodeName = document.getElementById('new-node-name').value.trim();
    const nodeType = document.getElementById('new-node-type').value.trim();
    const healthStatus = document.getElementById('new-health-status').value;
    const dependentNodes = document.getElementById('new-dependent-nodes').value.trim();

    if (!nodeName || !nodeType) return;

    try {
      const response = await fetch('/api/nodes/create/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrfToken(),
        },
        body: JSON.stringify({
          node_name: nodeName,
          node_type: nodeType,
          health_status: healthStatus,
          dependent_nodes: dependentNodes,
        }),
      });

      const data = await response.json();
      if (!data.success) throw new Error(data.error);

      logEvent('NEW NODE DEPLOYED', `'${nodeName}' added to defense grid registry.`, 'online');

      // Reload page to re-render clean card template
      window.location.reload();

    } catch (err) {
      alert(`Failed to create node: ${err.message}`);
    }
  }

  // Setup Event Delegation for Cards Container
  if (cardsContainer) {
    cardsContainer.addEventListener('click', (e) => {
      const outageBtn = e.target.closest('[data-action="induce-outage"]');
      if (outageBtn) {
        const card = outageBtn.closest('.node-card');
        if (card && card.dataset.nodeId) {
          handleInduceOutage(card.dataset.nodeId, outageBtn);
        }
        return;
      }

      const restoreBtn = e.target.closest('[data-action="restore-node"]');
      if (restoreBtn) {
        const card = restoreBtn.closest('.node-card');
        if (card && card.dataset.nodeId) {
          handleRestoreNode(card.dataset.nodeId, restoreBtn);
        }
        return;
      }
    });
  }

  // Setup Action Button Listeners
  if (restoreAllBtn) {
    restoreAllBtn.addEventListener('click', handleRestoreAll);
  }

  if (breachSimulationBtn) {
    breachSimulationBtn.addEventListener('click', handleBreachSimulation);
  }

  if (resetFleetBtn) {
    resetFleetBtn.addEventListener('click', handleResetFleet);
  }

  if (soundToggleBtn) {
    soundToggleBtn.addEventListener('click', () => {
      soundEnabled = !soundEnabled;
      soundToggleBtn.innerHTML = soundEnabled
        ? `<svg class="w-4 h-4 text-cyan-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z"></path></svg> <span>AUDIO ON</span>`
        : `<svg class="w-4 h-4 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2"></path></svg> <span>MUTED</span>`;
      soundToggleBtn.className = soundEnabled
        ? 'px-3 py-1.5 rounded-lg text-xs font-mono font-semibold bg-slate-800/80 border border-cyan-500/30 text-cyan-300 hover:bg-slate-700/80 flex items-center gap-1.5 transition-all'
        : 'px-3 py-1.5 rounded-lg text-xs font-mono font-semibold bg-slate-800/40 border border-slate-700 text-slate-400 hover:bg-slate-800 flex items-center gap-1.5 transition-all';
    });
  }

  // Setup Search and Filter Handlers
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      searchTerm = e.target.value.trim().toLowerCase();
      applyFiltering();
    });
  }

  filterButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      filterButtons.forEach(b => {
        b.classList.remove('bg-cyan-500', 'text-slate-950', 'border-cyan-400');
        b.classList.add('bg-slate-800/60', 'text-slate-300', 'border-slate-700/60');
      });
      btn.classList.remove('bg-slate-800/60', 'text-slate-300', 'border-slate-700/60');
      btn.classList.add('bg-cyan-500', 'text-slate-950', 'border-cyan-400');

      activeFilter = btn.dataset.filter || 'all';
      applyFiltering();
    });
  });

  // Modal Controls
  if (openModalBtn && createNodeModal) {
    openModalBtn.addEventListener('click', () => {
      createNodeModal.classList.remove('hidden');
    });
  }

  if (closeModalBtn && createNodeModal) {
    closeModalBtn.addEventListener('click', () => {
      createNodeModal.classList.add('hidden');
    });
  }

  if (createNodeForm) {
    createNodeForm.addEventListener('submit', handleCreateNode);
  }

  // Initial welcome telemetry log
  logEvent('SYSTEM BOOT', 'Captain Shield Command Center active. SQLite live data connection verified.', 'online');

})();
