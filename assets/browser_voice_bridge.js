(function attachVoiceBridge(root, createApi) {
  const api = createApi();

  if (typeof module === "object" && module.exports) {
    module.exports = api;
  }

  if (!root || !root.document) {
    return;
  }

  const boot = () => {
    const voiceBridge = new api.VoiceBridgeConsole({ window: root, document: root.document });
    void voiceBridge.start();
  };

  if (root.document.readyState === "loading") {
    root.document.addEventListener("DOMContentLoaded", boot, { once: true });
  } else {
    boot();
  }
})(typeof window === "undefined" ? null : window, function createVoiceBridgeApi() {
  "use strict";

  const VOICE_STORAGE_KEY = "euterpe.browserVoiceId";
  const POLL_INTERVAL_MS = 200;
  const TERMINAL_STATES = new Set(["finished", "failed", "canceled", "expired"]);

  class BridgeRequestError extends Error {
    constructor(status, body) {
      super((body && (body.status || body.reason)) || `HTTP ${status}`);
      this.name = "BridgeRequestError";
      this.status = status;
      this.body = body;
    }
  }

  class VoiceBridgeConsole {
    constructor(options = {}) {
      this.window = options.window || (typeof window === "undefined" ? null : window);
      this.document = options.document || (this.window && this.window.document);
      this.fetch =
        options.fetch ||
        (this.window && this.window.fetch
          ? this.window.fetch.bind(this.window)
          : typeof fetch === "function"
            ? fetch.bind(globalThis)
            : null);
      this.synthesis =
        options.speechSynthesis ||
        (this.window && this.window.speechSynthesis) ||
        null;
      this.Utterance =
        options.SpeechSynthesisUtterance ||
        (this.window && this.window.SpeechSynthesisUtterance) ||
        (typeof SpeechSynthesisUtterance === "function"
          ? SpeechSynthesisUtterance
          : null);
      this.storage =
        options.storage ||
        this.safeWindowStorage();
      this.now = options.now || (() => Date.now());
      this.autoPoll = options.autoPoll !== false;
      this.pollInterval = options.pollInterval || POLL_INTERVAL_MS;

      this.elements = this.findElements();
      this.supported = Boolean(
        this.synthesis &&
          this.Utterance &&
          typeof this.synthesis.getVoices === "function" &&
          typeof this.synthesis.speak === "function",
      );
      this.voices = [];
      this.savedVoiceId = this.readSavedVoice();
      this.sessionId = null;
      this.sessionEpoch = 0;
      this.workEpoch = 0;
      this.eventCursor = 0;
      this.connected = false;
      this.ready = false;
      this.readyVoiceId = null;
      this.dispatchPaused = false;
      this.pollInFlight = null;
      this.pollTimer = null;
      this.controlChains = new Map();
      this.acknowledgedCancellations = new Set();
      this.lineGeneration = 0;
      this.currentShell = null;
      this.activeLine = null;
      this.waitingLine = null;
      this.auditionSequence = 0;
      this.auditionPreparing = null;
      this.activeAudition = null;
      this.started = false;
      this.voiceChangeHandler = () => this.refreshVoices();
    }

    safeWindowStorage() {
      try {
        return this.window && this.window.localStorage;
      } catch (_error) {
        return null;
      }
    }

    findElements() {
      if (!this.document) {
        return {};
      }
      const ids = [
        "connection-status",
        "voice-select",
        "voice-details",
        "audition-text",
        "audition-button",
        "reconnect-button",
        "readiness-status",
        "readiness-indicator",
        "stop-button",
        "current-status",
        "current-text",
        "queued-status",
      ];
      return Object.fromEntries(ids.map((id) => [id, this.document.getElementById(id)]));
    }

    readSavedVoice() {
      try {
        return this.storage && this.storage.getItem(VOICE_STORAGE_KEY);
      } catch (_error) {
        return null;
      }
    }

    async start() {
      if (this.started) {
        return;
      }
      this.started = true;
      this.bindControls();

      if (this.synthesis) {
        if (typeof this.synthesis.addEventListener === "function") {
          this.synthesis.addEventListener("voiceschanged", this.voiceChangeHandler);
        } else {
          this.synthesis.onvoiceschanged = this.voiceChangeHandler;
        }
      }

      this.refreshVoices();
      if (!this.supported) {
        this.setConnectionStatus("This browser does not provide speech synthesis.");
        this.setReadiness("Not ready — speech synthesis is unavailable.", false);
      }
      await this.connect();
    }

    bindControls() {
      const { "voice-select": voiceSelect, "audition-button": auditionButton,
        "reconnect-button": reconnectButton, "stop-button": stopButton } = this.elements;

      voiceSelect?.addEventListener("change", () => this.onVoiceChanged());
      auditionButton?.addEventListener("click", () => void this.audition());
      reconnectButton?.addEventListener("click", () => void this.connect());
      stopButton?.addEventListener("click", () => void this.stop());
    }

    async request(method, path, payload) {
      if (!this.fetch) {
        throw new Error("Fetch is unavailable.");
      }
      const init = {
        method,
        cache: "no-store",
        headers: { Accept: "application/json" },
      };
      if (payload !== undefined) {
        init.headers["Content-Type"] = "application/json";
        init.body = JSON.stringify(payload);
      }

      const response = await this.fetch(path, init);
      let body = null;
      try {
        body = await response.json();
      } catch (_error) {
        body = null;
      }
      if (!response.ok) {
        throw new BridgeRequestError(response.status, body);
      }
      return body;
    }

    enqueueControl(sessionId, method, path, payload) {
      const previous = this.controlChains.get(sessionId) || Promise.resolve();
      const operation = previous
        .catch(() => undefined)
        .then(() => this.request(method, path, payload));
      this.controlChains.set(sessionId, operation.catch(() => undefined));
      return operation;
    }

    async connect() {
      const epoch = ++this.sessionEpoch;
      this.workEpoch += 1;
      this.clearPollTimer();
      this.invalidateLocalSpeech();
      this.sessionId = null;
      this.connected = false;
      this.ready = false;
      this.readyVoiceId = null;
      this.dispatchPaused = false;
      this.eventCursor = 0;
      this.activeLine = null;
      this.waitingLine = null;
      this.setConnectionStatus("Connecting to the local bridge…");
      this.setReadiness("Not ready — select and audition an available voice.", false);
      this.renderLines();
      this.updateControls();

      try {
        const response = await this.request("POST", "/browser/connect", {});
        if (epoch !== this.sessionEpoch) {
          return;
        }
        if (!response || typeof response.sessionId !== "string") {
          throw new Error("The bridge returned an invalid session.");
        }
        this.sessionId = response.sessionId;
        this.connected = true;
        this.eventCursor = 0;
        this.setConnectionStatus("Connected to the local bridge.");
        this.setReadiness("Not ready — audition the selected voice to enable speech.", false);
        this.updateControls();
        if (this.autoPoll) {
          this.schedulePoll(0);
        }
      } catch (error) {
        if (epoch === this.sessionEpoch) {
          this.failClosed(`Could not connect: ${error.message}`);
        }
      }
    }

    clearPollTimer() {
      if (this.pollTimer !== null) {
        clearTimeout(this.pollTimer);
        this.pollTimer = null;
      }
    }

    schedulePoll(delay = this.pollInterval) {
      if (!this.autoPoll || !this.connected || this.pollTimer !== null) {
        return;
      }
      this.pollTimer = setTimeout(() => {
        this.pollTimer = null;
        void this.pollOnce();
      }, delay);
    }

    async pollOnce() {
      if (!this.connected || !this.sessionId) {
        return null;
      }
      if (this.pollInFlight) {
        return this.pollInFlight;
      }

      const sessionId = this.sessionId;
      const sessionEpoch = this.sessionEpoch;
      const workEpoch = this.workEpoch;
      const operation = (async () => {
        try {
          const response = await this.request("POST", "/browser/poll", {
            sessionId,
            after: this.eventCursor,
          });
          if (
            sessionEpoch !== this.sessionEpoch ||
            sessionId !== this.sessionId ||
            workEpoch !== this.workEpoch
          ) {
            return null;
          }
          await this.applyPoll(response, sessionId, sessionEpoch, workEpoch);
          return response;
        } catch (error) {
          if (
            sessionEpoch === this.sessionEpoch &&
            sessionId === this.sessionId &&
            workEpoch === this.workEpoch
          ) {
            this.failClosed(`Bridge polling failed: ${error.message}`);
          }
          return null;
        }
      })();

      let wrapped;
      wrapped = operation.finally(() => {
        if (this.pollInFlight === wrapped) {
          this.pollInFlight = null;
        }
        if (this.autoPoll && this.connected) {
          this.schedulePoll();
        }
      });
      this.pollInFlight = wrapped;
      return wrapped;
    }

    async forcePoll() {
      if (this.pollInFlight) {
        await this.pollInFlight;
      }
      return this.pollOnce();
    }

    async applyPoll(response, sessionId, sessionEpoch, workEpoch) {
      if (
        sessionEpoch !== this.sessionEpoch ||
        sessionId !== this.sessionId ||
        workEpoch !== this.workEpoch
      ) {
        return;
      }
      if (
        !response ||
        response.sessionId !== sessionId ||
        !Array.isArray(response.events) ||
        !Number.isSafeInteger(response.eventSequence)
      ) {
        this.failClosed("The bridge returned an invalid poll response.");
        return;
      }
      if (response.eventsLost) {
        this.failClosed("Lifecycle history was lost; reconnect before speaking.");
        return;
      }

      this.eventCursor = Math.max(this.eventCursor, response.eventSequence);
      this.applySnapshot(response);
      for (const event of response.events) {
        this.applyLifecycleEvent(event, response);
      }
      this.renderLines();
      this.updateControls();

      const command = response.command;
      if (!command || command.sessionId !== sessionId) {
        return;
      }
      if (command.type === "cancel") {
        await this.handleCancelCommand(command, sessionEpoch);
      } else if (command.type === "speak") {
        if (!this.dispatchPaused) {
          this.handleSpeakCommand(command, sessionEpoch, workEpoch);
        }
      } else {
        this.failClosed("The bridge returned an unknown browser command.");
      }
    }

    applySnapshot(response) {
      const active = response.active;
      const waiting = response.waiting;

      if (active && typeof active.requestId === "string") {
        let line = null;
        if (this.activeLine && this.activeLine.requestId === active.requestId) {
          line = this.activeLine;
        } else if (this.waitingLine && this.waitingLine.requestId === active.requestId) {
          line = this.waitingLine;
          this.waitingLine = null;
        }
        this.activeLine = line || {
          requestId: active.requestId,
          text: "",
          state: active.state || "accepted",
        };
        if (!TERMINAL_STATES.has(this.activeLine.state)) {
          this.activeLine.state = active.state || this.activeLine.state;
        }
      }

      if (waiting && typeof waiting.requestId === "string") {
        if (this.waitingLine && this.waitingLine.requestId === waiting.requestId) {
          this.waitingLine.state = waiting.state || "queued";
        } else {
          this.waitingLine = {
            requestId: waiting.requestId,
            text: "",
            state: waiting.state || "queued",
          };
        }
      }
    }

    applyLifecycleEvent(event, response) {
      if (
        !event ||
        event.sessionId !== this.sessionId ||
        typeof event.requestId !== "string" ||
        !["queued", "started", "finished", "failed", "canceled", "expired"].includes(
          event.state,
        )
      ) {
        return;
      }

      let line = null;
      if (this.activeLine && this.activeLine.requestId === event.requestId) {
        line = this.activeLine;
      } else if (this.waitingLine && this.waitingLine.requestId === event.requestId) {
        line = this.waitingLine;
      } else if (
        event.state === "queued" &&
        (response.waiting?.requestId === event.requestId ||
          (response.active?.requestId !== event.requestId &&
            response.events.some(
              (later) =>
                later.requestId === event.requestId &&
                TERMINAL_STATES.has(later.state),
            )))
      ) {
        this.waitingLine = {
          requestId: event.requestId,
          text: "",
          state: "queued",
        };
        line = this.waitingLine;
      }
      if (!line) {
        return;
      }
      if (TERMINAL_STATES.has(line.state)) {
        return;
      }

      line.state = event.state;
    }

    handleSpeakCommand(command, sessionEpoch, workEpoch) {
      if (
        sessionEpoch !== this.sessionEpoch ||
        workEpoch !== this.workEpoch ||
        command.sessionId !== this.sessionId
      ) {
        return;
      }
      if (
        typeof command.requestId !== "string" ||
        typeof command.text !== "string" ||
        typeof command.voiceId !== "string" ||
        !Number.isFinite(command.expiresAt)
      ) {
        this.failClosed("The bridge returned an invalid speech command.");
        return;
      }
      if (this.currentShell) {
        this.failClosed("A second speech command arrived while one was active.");
        return;
      }
      if (!this.ready || this.dispatchPaused) {
        this.activeLine = {
          requestId: command.requestId,
          text: command.text,
          state: "canceled",
        };
        this.renderLines();
        void this.setUnready("A line arrived while this console was not ready.");
        return;
      }

      const selectedVoice = this.findVoice(command.voiceId);
      if (
        !selectedVoice ||
        this.elements["voice-select"]?.value !== command.voiceId
      ) {
        this.activeLine = {
          requestId: command.requestId,
          text: command.text,
          state: "failed",
        };
        this.renderLines();
        void this.setUnready("The selected voice is unavailable; no replacement voice was used.");
        return;
      }
      if (this.now() >= command.expiresAt) {
        this.activeLine = {
          requestId: command.requestId,
          text: command.text,
          state: "expired",
        };
        this.renderLines();
        void this.setUnready("The line expired before browser playback; it was not spoken.");
        return;
      }

      const utterance = new this.Utterance(command.text);
      utterance.voice = selectedVoice;
      const generation = {
        sessionId: this.sessionId,
        sessionEpoch,
        lineEpoch: ++this.lineGeneration,
        requestId: command.requestId,
        text: command.text,
        voiceId: command.voiceId,
        utterance,
        started: false,
        reportChain: Promise.resolve(),
      };
      this.currentShell = generation;
      this.activeLine = {
        requestId: command.requestId,
        text: command.text,
        state: "accepted",
      };
      this.renderLines();
      this.updateControls();

      utterance.onstart = () => {
        if (!this.isCurrentShell(generation)) {
          return;
        }
        generation.started = true;
        this.activeLine = {
          requestId: generation.requestId,
          text: generation.text,
          state: "started",
        };
        this.renderLines();
        void this.reportLineEvent(generation, "started");
      };
      utterance.onend = () => {
        if (!this.isCurrentShell(generation)) {
          return;
        }
        this.activeLine = {
          requestId: generation.requestId,
          text: generation.text,
          state: "finished",
        };
        this.renderLines();
        void this.finishShellLine(generation, "finished");
      };
      utterance.onerror = () => {
        if (!this.isCurrentShell(generation)) {
          return;
        }
        this.activeLine = {
          requestId: generation.requestId,
          text: generation.text,
          state: "failed",
        };
        this.renderLines();
        void this.finishShellLine(generation, "failed").then(() =>
          this.setUnready("Browser speech failed; audition again before sending more lines."),
        );
      };

      // This is the final deadline check, with no await between it and speak().
      if (this.now() >= command.expiresAt) {
        this.currentShell = null;
        this.activeLine.state = "expired";
        this.renderLines();
        void this.setUnready("The line expired before browser playback; it was not spoken.");
        return;
      }
      try {
        this.synthesis.speak(utterance);
      } catch (_error) {
        this.currentShell = null;
        this.activeLine.state = "failed";
        this.renderLines();
        void this.setUnready("The browser could not start speech; audition again.");
      }
    }

    isCurrentShell(generation) {
      return Boolean(
        generation &&
          this.sessionId === generation.sessionId &&
          this.sessionEpoch === generation.sessionEpoch &&
          this.lineGeneration === generation.lineEpoch &&
          this.currentShell === generation,
      );
    }

    reportLineEvent(generation, event) {
      const operation = generation.reportChain
        .catch(() => undefined)
        .then(async () => {
          if (!this.isCurrentShell(generation)) {
            return;
          }
          await this.request("POST", "/browser/event", {
            sessionId: generation.sessionId,
            requestId: generation.requestId,
            event,
          });
        })
        .catch((error) => {
          if (this.isCurrentShell(generation)) {
            this.failClosed(`Could not report browser speech: ${error.message}`);
          }
        });
      generation.reportChain = operation;
      return operation;
    }

    async finishShellLine(generation, event) {
      if (generation.started) {
        await this.reportLineEvent(generation, event);
      }
      if (this.isCurrentShell(generation)) {
        this.currentShell = null;
        this.updateControls();
      }
    }

    async handleCancelCommand(command, sessionEpoch) {
      if (
        sessionEpoch !== this.sessionEpoch ||
        command.sessionId !== this.sessionId ||
        typeof command.requestId !== "string"
      ) {
        return;
      }
      const generation = this.currentShell;
      if (generation && generation.requestId === command.requestId) {
        this.lineGeneration += 1;
        this.currentShell = null;
        this.cancelSynthesis();
      }
      if (
        this.activeLine &&
        this.activeLine.requestId === command.requestId &&
        !TERMINAL_STATES.has(this.activeLine.state)
      ) {
        this.activeLine.state = "canceled";
      }
      if (
        this.waitingLine &&
        this.waitingLine.requestId === command.requestId &&
        !TERMINAL_STATES.has(this.waitingLine.state)
      ) {
        this.waitingLine.state = "canceled";
      }
      this.renderLines();
      await this.acknowledgeCancellation(command.sessionId, command.requestId, sessionEpoch);
      if (!this.isCurrentSession(command.sessionId, sessionEpoch)) {
        return;
      }
      try {
        const status = await this.request("GET", "/status");
        if (!this.isCurrentSession(command.sessionId, sessionEpoch)) {
          return;
        }
        if (status.sessionId !== command.sessionId) {
          this.failClosed("The bridge session changed while canceling speech.");
          return;
        }
        if (!status.ready) {
          this.ready = false;
          this.readyVoiceId = null;
          this.setReadiness("Not ready — audition again before sending more lines.", false);
          this.updateControls();
        }
      } catch (error) {
        if (this.isCurrentSession(command.sessionId, sessionEpoch)) {
          this.failClosed(`Could not confirm browser readiness: ${error.message}`);
        }
      }
    }

    async acknowledgeCancellation(sessionId, requestId, sessionEpoch) {
      const key = `${sessionId}:${requestId}`;
      if (this.acknowledgedCancellations.has(key)) {
        return;
      }
      this.acknowledgedCancellations.add(key);
      try {
        if (sessionEpoch !== this.sessionEpoch || sessionId !== this.sessionId) {
          return;
        }
        await this.request("POST", "/browser/event", {
          sessionId,
          requestId,
          event: "canceled",
        });
      } catch (error) {
        this.acknowledgedCancellations.delete(key);
        if (sessionEpoch === this.sessionEpoch && sessionId === this.sessionId) {
          this.failClosed(`Could not acknowledge browser cancellation: ${error.message}`);
        }
      }
    }

    async audition() {
      if (
        !this.connected ||
        !this.sessionId ||
        !this.supported ||
        this.auditionPreparing !== null ||
        this.activeAudition ||
        this.currentShell
      ) {
        return;
      }
      const voiceId = this.elements["voice-select"]?.value || "";
      const voice = this.findVoice(voiceId);
      if (!voice) {
        this.setReadiness("Not ready — choose an available browser voice.", false);
        return;
      }
      const text = this.elements["audition-text"]?.value || "";
      if (!text.trim()) {
        this.setReadiness("Enter audition text before enabling the console.", false);
        return;
      }

      const sessionId = this.sessionId;
      const sessionEpoch = this.sessionEpoch;
      const operation = ++this.auditionSequence;
      this.auditionPreparing = operation;
      this.updateControls();
      try {
        const initial = await this.request("GET", "/status");
        if (!this.isCurrentSession(sessionId, sessionEpoch)) {
          return;
        }
        if (initial.sessionId !== sessionId) {
          this.failClosed("The bridge session changed; reconnect before speaking.");
          return;
        }
        this.applyStatusSnapshot(initial);
        if (initial.active || initial.waiting || initial.cancelPending || this.currentShell) {
          this.setReadiness("Audition unavailable while a shell line is active or queued.", false);
          return;
        }

        // Close admission before auditioning. If a speak poll raced the readiness
        // change, its cancel command is acknowledged before local audition starts.
        this.workEpoch += 1;
        this.dispatchPaused = true;
        this.ready = false;
        this.readyVoiceId = null;
        this.setReadiness("Preparing a private audition…", false);
        await this.enqueueControl(sessionId, "POST", "/browser/ready", {
          sessionId,
          ready: false,
        });
        if (!this.isCurrentSession(sessionId, sessionEpoch) || operation !== this.auditionSequence) {
          return;
        }

        let clear = false;
        for (let attempt = 0; attempt < 4; attempt += 1) {
          const snapshot = await this.request("GET", "/status");
          if (!this.isCurrentSession(sessionId, sessionEpoch)) {
            return;
          }
          if (snapshot.sessionId !== sessionId) {
            this.failClosed("The bridge session changed; reconnect before speaking.");
            return;
          }
          this.applyStatusSnapshot(snapshot);
          if (snapshot.active || snapshot.waiting) {
            this.setReadiness("Audition canceled because shell work appeared.", false);
            return;
          }
          if (!snapshot.cancelPending) {
            clear = true;
            break;
          }
          await this.forcePoll();
          if (!this.isCurrentSession(sessionId, sessionEpoch)) {
            return;
          }
        }
        if (!clear) {
          this.failClosed("Could not clear an in-flight shell command before audition.");
          return;
        }
        if (
          operation !== this.auditionSequence ||
          this.elements["voice-select"]?.value !== voiceId ||
          this.findVoice(voiceId) !== voice
        ) {
          this.setReadiness("Not ready — voice selection changed; audition again.", false);
          return;
        }

        this.dispatchPaused = false;
        this.auditionPreparing = null;
        this.startAuditionUtterance({
          operation,
          sessionId,
          sessionEpoch,
          voiceId,
          voice,
          text,
        });
      } catch (error) {
        if (this.isCurrentSession(sessionId, sessionEpoch)) {
          this.failClosed(`Audition setup failed: ${error.message}`);
        }
      } finally {
        if (this.auditionPreparing === operation) {
          this.auditionPreparing = null;
          if (this.isCurrentSession(sessionId, sessionEpoch)) {
            this.dispatchPaused = false;
            this.updateControls();
            this.schedulePoll(0);
          }
        }
      }
    }

    startAuditionUtterance({ operation, sessionId, sessionEpoch, voiceId, voice, text }) {
      const utterance = new this.Utterance(text);
      utterance.voice = voice;
      const audition = {
        operation,
        sessionId,
        sessionEpoch,
        voiceId,
        utterance,
      };
      this.activeAudition = audition;
      this.setReadiness("Audition in progress — the console is not ready yet.", false);
      this.updateControls();

      utterance.onend = () => {
        if (!this.isCurrentAudition(audition)) {
          return;
        }
        this.activeAudition = null;
        this.setReadiness("Audition complete — enabling the selected voice…", false);
        this.updateControls();
        void this.enableAfterAudition(audition);
      };
      utterance.onerror = () => {
        if (!this.isCurrentAudition(audition)) {
          return;
        }
        this.activeAudition = null;
        this.ready = false;
        this.readyVoiceId = null;
        this.setReadiness("Audition failed — the console remains unready.", false);
        this.updateControls();
      };

      try {
        this.synthesis.speak(utterance);
      } catch (_error) {
        this.activeAudition = null;
        this.setReadiness("Audition could not start — the console remains unready.", false);
        this.updateControls();
      }
    }

    isCurrentAudition(audition) {
      return Boolean(
        audition &&
          this.activeAudition === audition &&
          this.sessionId === audition.sessionId &&
          this.sessionEpoch === audition.sessionEpoch &&
          this.auditionSequence === audition.operation,
      );
    }

    async enableAfterAudition(audition) {
      try {
        if (
          !this.isCurrentSession(audition.sessionId, audition.sessionEpoch) ||
          this.elements["voice-select"]?.value !== audition.voiceId ||
          !this.findVoice(audition.voiceId)
        ) {
          return;
        }
        const response = await this.enqueueControl(
          audition.sessionId,
          "POST",
          "/browser/ready",
          {
            sessionId: audition.sessionId,
            ready: true,
            voiceId: audition.voiceId,
          },
        );
        if (
          !this.isCurrentSession(audition.sessionId, audition.sessionEpoch) ||
          this.elements["voice-select"]?.value !== audition.voiceId ||
          !this.findVoice(audition.voiceId)
        ) {
          await this.enqueueControl(audition.sessionId, "POST", "/browser/ready", {
            sessionId: audition.sessionId,
            ready: false,
          });
          return;
        }
        this.ready = Boolean(response && response.ready);
        this.readyVoiceId = this.ready ? audition.voiceId : null;
        this.setReadiness(
          this.ready
            ? `Ready — ${this.describeVoice(this.findVoice(audition.voiceId))}.`
            : "Not ready — the bridge did not confirm readiness.",
          this.ready,
        );
        this.updateControls();
      } catch (error) {
        if (this.isCurrentSession(audition.sessionId, audition.sessionEpoch)) {
          this.failClosed(`Could not enable the selected voice: ${error.message}`);
        }
      }
    }

    applyStatusSnapshot(snapshot) {
      if (snapshot.ready === false) {
        this.ready = false;
        this.readyVoiceId = null;
      }
      if (snapshot.active && typeof snapshot.active.requestId === "string") {
        const known =
          (this.activeLine && this.activeLine.requestId === snapshot.active.requestId
            ? this.activeLine
            : null) ||
          (this.waitingLine && this.waitingLine.requestId === snapshot.active.requestId
            ? this.waitingLine
            : null);
        this.activeLine = known || {
          requestId: snapshot.active.requestId,
          text: "",
          state: snapshot.active.state || "accepted",
        };
        if (this.waitingLine && this.waitingLine.requestId === snapshot.active.requestId) {
          this.waitingLine = null;
        }
      }
      if (snapshot.waiting && typeof snapshot.waiting.requestId === "string") {
        this.waitingLine = {
          ...(this.waitingLine && this.waitingLine.requestId === snapshot.waiting.requestId
            ? this.waitingLine
            : {}),
          requestId: snapshot.waiting.requestId,
          state: snapshot.waiting.state || "queued",
        };
      }
      this.renderLines();
    }

    async stop() {
      if (!this.connected || !this.sessionId) {
        return;
      }
      const sessionId = this.sessionId;
      const sessionEpoch = this.sessionEpoch;
      this.workEpoch += 1;
      this.dispatchPaused = true;
      this.auditionSequence += 1;
      this.auditionPreparing = null;
      this.ready = this.activeAudition ? false : this.ready;
      this.readyVoiceId = this.ready ? this.readyVoiceId : null;
      if (this.activeLine && !TERMINAL_STATES.has(this.activeLine.state)) {
        this.activeLine.state = "canceled";
      }
      if (this.waitingLine && !TERMINAL_STATES.has(this.waitingLine.state)) {
        this.waitingLine.state = "canceled";
      }
      this.invalidateLocalSpeech();
      this.renderLines();
      this.setReadiness(
        this.ready ? "Ready — Stop cleared outstanding work." : "Not ready — audition again to enable speech.",
        this.ready,
      );

      try {
        const response = await this.enqueueControl(sessionId, "POST", "/stop", { sessionId });
        if (!this.isCurrentSession(sessionId, sessionEpoch)) {
          return;
        }
        if (response && response.cancel) {
          await this.handleCancelCommand(response.cancel, sessionEpoch);
        }
      } catch (error) {
        if (this.isCurrentSession(sessionId, sessionEpoch)) {
          this.failClosed(`Stop could not be confirmed: ${error.message}`);
        }
      } finally {
        if (this.isCurrentSession(sessionId, sessionEpoch)) {
          this.dispatchPaused = false;
          this.updateControls();
          this.schedulePoll(0);
        }
      }
    }

    async setUnready(message) {
      const sessionId = this.sessionId;
      const sessionEpoch = this.sessionEpoch;
      this.workEpoch += 1;
      this.dispatchPaused = true;
      this.ready = false;
      this.readyVoiceId = null;
      this.auditionSequence += 1;
      this.auditionPreparing = null;
      this.invalidateLocalSpeech();
      this.setReadiness(message, false);
      this.updateControls();
      if (!this.connected || !sessionId) {
        this.dispatchPaused = false;
        return;
      }
      try {
        await this.enqueueControl(sessionId, "POST", "/browser/ready", {
          sessionId,
          ready: false,
        });
      } catch (error) {
        if (this.isCurrentSession(sessionId, sessionEpoch)) {
          this.failClosed(`Could not disarm the bridge: ${error.message}`);
        }
      } finally {
        if (this.isCurrentSession(sessionId, sessionEpoch)) {
          this.dispatchPaused = false;
          this.updateControls();
          this.schedulePoll(0);
        }
      }
    }

    onVoiceChanged() {
      const voiceId = this.elements["voice-select"]?.value || "";
      this.savedVoiceId = voiceId || null;
      try {
        if (voiceId) {
          this.storage?.setItem(VOICE_STORAGE_KEY, voiceId);
        } else {
          this.storage?.removeItem(VOICE_STORAGE_KEY);
        }
      } catch (_error) {
        // Voice choice remains usable for this page even when storage is blocked.
      }
      this.updateVoiceDetails();
      if (this.ready || this.currentShell || this.activeAudition || this.auditionPreparing !== null) {
        void this.setUnready("Voice selection changed — audition the new voice before sending lines.");
      } else {
        this.setReadiness("Not ready — audition the selected voice to enable speech.", false);
      }
      this.updateControls();
    }

    refreshVoices() {
      const select = this.elements["voice-select"];
      if (!select) {
        return;
      }
      const previous = select.value || this.savedVoiceId || "";
      try {
        this.voices = this.supported ? this.synthesis.getVoices() : [];
      } catch (_error) {
        this.voices = [];
      }
      this.voices = this.voices.filter(
        (voice) => voice && typeof voice.voiceURI === "string" && voice.voiceURI.length > 0,
      );

      const options = [];
      const placeholder = this.document.createElement("option");
      placeholder.value = "";
      placeholder.textContent = this.voices.length
        ? "Select an available voice"
        : "Waiting for browser voices…";
      options.push(placeholder);
      for (const voice of this.voices) {
        const option = this.document.createElement("option");
        option.value = voice.voiceURI;
        option.textContent = `${this.voiceKind(voice)} — ${voice.name || voice.voiceURI}${
          voice.lang ? ` (${voice.lang})` : ""
        }`;
        options.push(option);
      }
      const rememberedPresent = this.voices.some((voice) => voice.voiceURI === previous);
      if (previous && !rememberedPresent) {
        const missing = this.document.createElement("option");
        missing.value = previous;
        missing.disabled = true;
        missing.textContent = `Missing saved voice: ${previous}`;
        options.push(missing);
      }
      if (typeof select.replaceChildren === "function") {
        select.replaceChildren(...options);
      } else {
        while (select.firstChild) {
          select.removeChild(select.firstChild);
        }
        options.forEach((option) => select.appendChild(option));
      }
      select.value = previous && (rememberedPresent || !this.voices.length || !this.findVoice(previous))
        ? previous
        : "";

      this.updateVoiceDetails();
      if (
        this.readyVoiceId &&
        !this.findVoice(this.readyVoiceId)
      ) {
        void this.setUnready("Selected browser voice disappeared — audition another voice.");
      }
      this.updateControls();
    }

    findVoice(voiceId) {
      if (!voiceId) {
        return null;
      }
      return this.voices.find((voice) => voice.voiceURI === voiceId) || null;
    }

    voiceKind(voice) {
      if (voice.localService === true) {
        return "Local";
      }
      if (voice.localService === false) {
        return "Remote";
      }
      return "Type unknown";
    }

    describeVoice(voice) {
      if (!voice) {
        return "voice unavailable";
      }
      return `${voice.name || voice.voiceURI} · ${this.voiceKind(voice)}${
        voice.lang ? ` · ${voice.lang}` : ""
      }`;
    }

    updateVoiceDetails() {
      const id = this.elements["voice-select"]?.value || "";
      const voice = this.findVoice(id);
      const details = this.elements["voice-details"];
      if (!details) {
        return;
      }
      if (voice) {
        details.textContent = `${this.describeVoice(voice)}. This exact voice URI will be used.`;
      } else if (id) {
        details.textContent = `Saved voice unavailable: ${id}. Choose another voice; no fallback is used.`;
      } else if (!this.voices.length) {
        details.textContent = "Waiting for the browser voice list. The console remains unready.";
      } else {
        details.textContent = "Select an available voice. The bridge never substitutes another voice.";
      }
    }

    invalidateLocalSpeech() {
      this.lineGeneration += 1;
      this.currentShell = null;
      this.auditionSequence += 1;
      this.auditionPreparing = null;
      this.activeAudition = null;
      this.cancelSynthesis();
    }

    cancelSynthesis() {
      if (this.synthesis && typeof this.synthesis.cancel === "function") {
        try {
          this.synthesis.cancel();
        } catch (_error) {
          // Local invalidation still fences late callbacks.
        }
      }
    }

    failClosed(message) {
      this.sessionEpoch += 1;
      this.workEpoch += 1;
      this.clearPollTimer();
      this.invalidateLocalSpeech();
      this.connected = false;
      this.ready = false;
      this.readyVoiceId = null;
      this.dispatchPaused = true;
      this.setConnectionStatus(message);
      this.setReadiness("Not ready — reconnect and audition again before sending speech.", false);
      this.updateControls();
    }

    isCurrentSession(sessionId, sessionEpoch) {
      return Boolean(
        this.connected &&
          this.sessionId === sessionId &&
          this.sessionEpoch === sessionEpoch,
      );
    }

    setConnectionStatus(message) {
      if (this.elements["connection-status"]) {
        this.elements["connection-status"].textContent = message;
      }
    }

    setReadiness(message, ready) {
      this.ready = Boolean(ready);
      if (this.elements["readiness-status"]) {
        this.elements["readiness-status"].textContent = message;
      }
      const indicator = this.elements["readiness-indicator"];
      if (indicator) {
        indicator.classList?.toggle("is-ready", this.ready);
      }
    }

    renderLines() {
      const current = this.elements["current-status"];
      const currentText = this.elements["current-text"];
      const queued = this.elements["queued-status"];
      if (current) {
        current.textContent = this.activeLine
          ? `${this.activeLine.state} · ${this.activeLine.requestId}`
          : "Idle";
      }
      if (currentText) {
        currentText.textContent = this.activeLine ? this.activeLine.text || "" : "";
      }
      if (queued) {
        queued.textContent = this.waitingLine
          ? `${this.waitingLine.state} · ${this.waitingLine.requestId}`
          : "No line queued";
      }
    }

    updateControls() {
      const audition = this.elements["audition-button"];
      const voiceSelect = this.elements["voice-select"];
      const stop = this.elements["stop-button"];
      const shellWorkPending =
        Boolean(this.currentShell) ||
        Boolean(this.activeLine && !TERMINAL_STATES.has(this.activeLine.state)) ||
        Boolean(this.waitingLine && !TERMINAL_STATES.has(this.waitingLine.state));
      const canAudition =
        this.connected &&
        this.supported &&
        Boolean(this.findVoice(voiceSelect?.value || "")) &&
        !shellWorkPending &&
        !this.activeAudition &&
        this.auditionPreparing === null;
      if (audition) {
        audition.disabled = !canAudition;
      }
      if (voiceSelect) {
        voiceSelect.disabled = !this.supported;
      }
      if (stop) {
        stop.disabled = !this.connected;
      }
    }
  }

  return { BridgeRequestError, VoiceBridgeConsole, VOICE_STORAGE_KEY };
});
