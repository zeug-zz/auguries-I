"use strict";

const assert = require("node:assert/strict");
const { test } = require("node:test");

const {
  VOICE_STORAGE_KEY,
  VoiceBridgeConsole,
} = require("../assets/browser_voice_bridge.js");

const SESSION_ID = "browser_session_00000001";
const VOICE = {
  voiceURI: "voice-uri:operator-choice",
  name: "Operator Voice",
  lang: "en-US",
  localService: true,
};

class FakeElement {
  constructor(tagName = "div") {
    this.tagName = tagName;
    this.value = "";
    this.textContent = "";
    this.disabled = false;
    this.children = [];
    this.listeners = new Map();
    this.classList = {
      values: new Set(),
      toggle: (name, enabled) => {
        if (enabled) {
          this.classList.values.add(name);
        } else {
          this.classList.values.delete(name);
        }
      },
    };
  }

  addEventListener(type, callback) {
    const callbacks = this.listeners.get(type) || [];
    callbacks.push(callback);
    this.listeners.set(type, callbacks);
  }

  dispatch(type) {
    for (const callback of this.listeners.get(type) || []) {
      callback({ target: this, currentTarget: this });
    }
  }

  replaceChildren(...children) {
    this.children = children;
  }

  appendChild(child) {
    this.children.push(child);
    return child;
  }

  removeChild(child) {
    this.children = this.children.filter((candidate) => candidate !== child);
    return child;
  }

  get firstChild() {
    return this.children[0] || null;
  }
}

class FakeDocument {
  constructor() {
    this.readyState = "complete";
    this.elements = new Map();
    for (const id of [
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
    ]) {
      this.elements.set(id, new FakeElement(id === "voice-select" ? "select" : "div"));
    }
    this.elements.get("audition-text").value = "This is a voice audition.";
  }

  getElementById(id) {
    return this.elements.get(id) || null;
  }

  createElement(tagName) {
    return new FakeElement(tagName);
  }
}

class FakeStorage {
  constructor(initial = {}) {
    this.values = new Map(Object.entries(initial));
  }

  getItem(key) {
    return this.values.has(key) ? this.values.get(key) : null;
  }

  setItem(key, value) {
    this.values.set(key, String(value));
  }

  removeItem(key) {
    this.values.delete(key);
  }
}

class FakeUtterance {
  constructor(text) {
    this.text = text;
    this.voice = null;
    this.onstart = null;
    this.onend = null;
    this.onerror = null;
  }
}

class FakeSpeechSynthesis {
  constructor(voices = [VOICE]) {
    this.voices = voices;
    this.spoken = [];
    this.cancelCount = 0;
    this.listeners = new Map();
  }

  getVoices() {
    return [...this.voices];
  }

  speak(utterance) {
    this.spoken.push(utterance);
  }

  cancel() {
    this.cancelCount += 1;
  }

  addEventListener(type, callback) {
    this.listeners.set(type, callback);
  }

  voicesChanged(voices) {
    this.voices = voices;
    this.listeners.get("voiceschanged")?.();
  }
}

function ok(body, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  };
}

function deferred() {
  let resolve;
  const promise = new Promise((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

class BridgeStub {
  constructor() {
    this.sessionId = SESSION_ID;
    this.ready = false;
    this.voiceId = null;
    this.active = null;
    this.waiting = null;
    this.cancelPendingId = null;
    this.events = [];
    this.eventSequence = 0;
    this.pollResponses = [];
    this.pollHandler = null;
    this.calls = [];
  }

  status() {
    return {
      status: this.ready ? "ready" : "unready",
      sessionId: this.sessionId,
      ready: this.ready,
      active: this.active,
      waiting: this.waiting,
      gapPending: false,
      cancelPending: Boolean(this.cancelPendingId),
    };
  }

  snapshot(events = []) {
    return {
      sessionId: this.sessionId,
      command: null,
      events,
      eventsLost: false,
      eventSequence: this.eventSequence,
      active: this.active,
      waiting: this.waiting,
      gapPending: false,
    };
  }

  async fetch(path, init) {
    const method = init.method;
    const payload = init.body ? JSON.parse(init.body) : undefined;
    this.calls.push({ method, path, payload });

    if (method === "GET" && path === "/status") {
      return ok(this.status());
    }
    if (method !== "POST") {
      return ok({ status: "not_found" }, 404);
    }
    if (path === "/browser/connect") {
      this.ready = false;
      this.voiceId = null;
      this.active = null;
      this.waiting = null;
      this.cancelPendingId = null;
      return ok({ status: "connected", sessionId: this.sessionId, ready: false }, 201);
    }
    if (path === "/browser/ready") {
      if (payload.ready) {
        this.ready = true;
        this.voiceId = payload.voiceId;
      } else {
        if (this.active && this.active.dispatched) {
          this.cancelPendingId = this.active.requestId;
        }
        this.active = null;
        this.waiting = null;
        this.ready = false;
        this.voiceId = null;
      }
      return ok({
        status: this.ready ? "ready" : "unready",
        sessionId: this.sessionId,
        ready: this.ready,
      });
    }
    if (path === "/browser/poll") {
      if (this.pollHandler) {
        return this.pollHandler(payload);
      }
      if (this.cancelPendingId) {
        return ok({
          ...this.snapshot(),
          command: {
            type: "cancel",
            sessionId: this.sessionId,
            requestId: this.cancelPendingId,
          },
        });
      }
      const response = this.pollResponses.shift();
      if (!response) {
        return ok(this.snapshot());
      }
      if (response.command?.type === "speak") {
        this.active = {
          requestId: response.command.requestId,
          state: "accepted",
          dispatched: true,
        };
      }
      if (response.active !== undefined) {
        const dispatched =
          this.active?.requestId === response.active?.requestId &&
          this.active?.dispatched;
        this.active = response.active
          ? { ...response.active, ...(dispatched ? { dispatched: true } : {}) }
          : null;
      }
      if (response.waiting !== undefined) {
        this.waiting = response.waiting;
      }
      return ok(response);
    }
    if (path === "/browser/event") {
      this.calls.push({ method: "EVENT", payload });
      if (payload.event === "canceled" && this.cancelPendingId === payload.requestId) {
        this.cancelPendingId = null;
      }
      if (payload.event === "started" && this.active?.requestId === payload.requestId) {
        this.active.state = "started";
      }
      if (
        ["finished", "failed"].includes(payload.event) &&
        this.active?.requestId === payload.requestId
      ) {
        this.active = null;
      }
      return ok({ status: payload.event });
    }
    if (path === "/stop") {
      const active = this.active;
      if (active?.dispatched) {
        this.cancelPendingId = active.requestId;
      }
      this.active = null;
      this.waiting = null;
      return ok({
        status: "stopped",
        cancelPending: Boolean(this.cancelPendingId),
        cancel: this.cancelPendingId
          ? {
              type: "cancel",
              sessionId: this.sessionId,
              requestId: this.cancelPendingId,
            }
          : null,
      });
    }
    return ok({ status: "not_found" }, 404);
  }
}

async function settle() {
  for (let index = 0; index < 12; index += 1) {
    await Promise.resolve();
  }
}

async function makeConsole({ savedVoiceId = VOICE.voiceURI, now = () => 10_000 } = {}) {
  const document = new FakeDocument();
  const storage = new FakeStorage(
    savedVoiceId ? { [VOICE_STORAGE_KEY]: savedVoiceId } : {},
  );
  const synthesis = new FakeSpeechSynthesis();
  const bridge = new BridgeStub();
  const window = {
    document,
    fetch: bridge.fetch.bind(bridge),
    localStorage: storage,
    speechSynthesis: synthesis,
    SpeechSynthesisUtterance: FakeUtterance,
  };
  const voiceConsole = new VoiceBridgeConsole({
    window,
    document,
    fetch: window.fetch,
    storage,
    speechSynthesis: synthesis,
    SpeechSynthesisUtterance: FakeUtterance,
    now,
    autoPoll: false,
  });
  await voiceConsole.start();
  return { voiceConsole, document, storage, synthesis, bridge };
}

async function auditionAndEnable(fixture, text = "Audition me exactly.") {
  const { voiceConsole, document, synthesis, bridge } = fixture;
  document.getElementById("audition-text").value = text;
  await voiceConsole.audition();
  const audition = synthesis.spoken.at(-1);
  assert.ok(audition, "an explicit audition should reach speechSynthesis");
  assert.equal(audition.text, text);
  assert.equal(audition.voice, VOICE);
  audition.onend();
  await settle();
  assert.equal(bridge.ready, true);
  assert.equal(bridge.voiceId, VOICE.voiceURI);
  assert.equal(voiceConsole.ready, true);
}

function speakResponse(sessionId, {
  requestId = "shell_line_00000001",
  text = "A shell line.",
  voiceId = VOICE.voiceURI,
  expiresAt = 20_000,
  events = [],
  eventSequence = 0,
  active = { requestId, state: "accepted" },
  waiting = null,
} = {}) {
  return {
    sessionId,
    command: { type: "speak", sessionId, requestId, text, voiceId, expiresAt },
    events,
    eventsLost: false,
    eventSequence,
    active,
    waiting,
    gapPending: false,
  };
}

test("saved voice is auditioned with exact text and only then marks the session ready", async () => {
  const fixture = await makeConsole();
  const { voiceConsole, document, storage, synthesis, bridge } = fixture;

  assert.equal(document.getElementById("voice-select").value, VOICE.voiceURI);
  assert.match(document.getElementById("voice-details").textContent, /Local/);
  assert.equal(voiceConsole.ready, false);

  await auditionAndEnable(fixture, "  A precise audition line.  ");
  assert.equal(synthesis.spoken[0].text, "  A precise audition line.  ");
  assert.equal(synthesis.spoken[0].voice, VOICE);
  assert.equal(storage.getItem(VOICE_STORAGE_KEY), VOICE.voiceURI);
  assert.match(document.getElementById("readiness-status").textContent, /^Ready/);

  const readyCall = bridge.calls.find(
    (call) => call.path === "/browser/ready" && call.payload?.ready === true,
  );
  assert.deepEqual(readyCall.payload, {
    sessionId: SESSION_ID,
    ready: true,
    voiceId: VOICE.voiceURI,
  });

  synthesis.voicesChanged([{ ...VOICE, localService: false }]);
  assert.equal(document.getElementById("voice-select").value, VOICE.voiceURI);
  assert.match(document.getElementById("voice-details").textContent, /Remote/);
});

test("a missing saved voice remains visible and never falls back to an available voice", async () => {
  const fixture = await makeConsole({ savedVoiceId: "missing-voice-uri" });
  const { voiceConsole, document, synthesis, bridge } = fixture;

  assert.equal(document.getElementById("voice-select").value, "missing-voice-uri");
  assert.match(document.getElementById("voice-details").textContent, /no fallback/i);
  assert.equal(document.getElementById("audition-button").disabled, true);
  await voiceConsole.audition();
  assert.equal(synthesis.spoken.length, 0);
  assert.equal(bridge.ready, false);

  document.getElementById("voice-select").value = VOICE.voiceURI;
  document.getElementById("voice-select").dispatch("change");
  await auditionAndEnable(fixture);
  const countAfterAudition = synthesis.spoken.length;
  bridge.pollResponses.push(
    speakResponse(SESSION_ID, {
      requestId: "missing_voice_line_0001",
      text: "Must not use a fallback.",
      voiceId: "voice-uri:no-longer-installed",
    }),
  );
  await voiceConsole.pollOnce();
  await settle();

  assert.equal(synthesis.spoken.length, countAfterAudition);
  assert.equal(bridge.ready, false);
  assert.match(document.getElementById("readiness-status").textContent, /no replacement voice/i);
});

test("manual audition refuses to overlap an active or queued shell line", async () => {
  const fixture = await makeConsole();
  const { voiceConsole, synthesis, bridge, document } = fixture;
  bridge.ready = true;
  bridge.voiceId = VOICE.voiceURI;
  bridge.active = { requestId: "already_speaking_0001", state: "started" };
  bridge.waiting = { requestId: "waiting_line_000001", state: "queued" };

  await voiceConsole.audition();

  assert.equal(synthesis.spoken.length, 0);
  assert.equal(bridge.ready, true);
  assert.match(document.getElementById("readiness-status").textContent, /unavailable while a shell line/i);
});

test("audition closes server admission and acknowledges a speech command racing the readiness change", async () => {
  const fixture = await makeConsole();
  const { voiceConsole, synthesis, bridge, document } = fixture;
  const originalFetch = voiceConsole.fetch;
  voiceConsole.fetch = async (path, init) => {
    if (
      path === "/browser/ready" &&
      init.method === "POST" &&
      JSON.parse(init.body).ready === false
    ) {
      bridge.active = {
        requestId: "raced_shell_line_0001",
        state: "accepted",
        dispatched: true,
      };
    }
    return originalFetch(path, init);
  };

  await voiceConsole.audition();
  assert.equal(synthesis.spoken.length, 1);
  assert.equal(synthesis.spoken[0].text, "This is a voice audition.");
  assert.ok(
    bridge.calls.some(
      (call) =>
        call.method === "EVENT" &&
        call.payload.requestId === "raced_shell_line_0001" &&
        call.payload.event === "canceled",
    ),
    "audition must wait for the server cancellation barrier before speaking",
  );
  assert.equal(bridge.ready, false);
  assert.match(document.getElementById("readiness-status").textContent, /audition in progress/i);
});

test("text and pinned voice reach speech synthesis; lifecycle events and queue status stay line-scoped", async () => {
  const fixture = await makeConsole();
  const { voiceConsole, document, synthesis, bridge } = fixture;
  await auditionAndEnable(fixture);
  const unsafeLookingText = '<img src=x onerror="alert(1)"> exact shell text';

  bridge.pollResponses.push(
    speakResponse(SESSION_ID, {
      requestId: "active_line_0000001",
      text: unsafeLookingText,
    }),
  );
  await voiceConsole.pollOnce();
  const activeUtterance = synthesis.spoken.at(-1);
  assert.equal(activeUtterance.text, unsafeLookingText);
  assert.equal(activeUtterance.voice, VOICE);
  assert.equal(document.getElementById("current-text").textContent, unsafeLookingText);
  assert.equal(document.getElementById("current-text").innerHTML, undefined);

  activeUtterance.onstart();
  await settle();
  assert.ok(
    bridge.calls.some(
      (call) =>
        call.method === "EVENT" &&
        call.payload.sessionId === SESSION_ID &&
        call.payload.requestId === "active_line_0000001" &&
        call.payload.event === "started",
    ),
  );

  bridge.pollResponses.push({
    sessionId: SESSION_ID,
    command: null,
    events: [
      {
        sequence: 1,
        sessionId: SESSION_ID,
        requestId: "waiting_line_0000001",
        state: "queued",
      },
    ],
    eventsLost: false,
    eventSequence: 1,
    active: { requestId: "active_line_0000001", state: "started" },
    waiting: { requestId: "waiting_line_0000001", state: "queued" },
    gapPending: false,
  });
  await voiceConsole.pollOnce();
  assert.match(document.getElementById("queued-status").textContent, /^queued/);
  assert.match(document.getElementById("current-status").textContent, /active_line_0000001/);

  activeUtterance.onend();
  await settle();
  assert.ok(
    bridge.calls.some(
      (call) =>
        call.method === "EVENT" &&
        call.payload.requestId === "active_line_0000001" &&
        call.payload.event === "finished",
    ),
  );

  bridge.pollResponses.push(
    speakResponse(SESSION_ID, {
      requestId: "next_active_line_0001",
      text: "New current line.",
      events: [
        {
          sequence: 2,
          sessionId: SESSION_ID,
          requestId: "active_line_0000001",
          state: "failed",
        },
      ],
      eventSequence: 2,
    }),
  );
  await voiceConsole.pollOnce();
  assert.match(document.getElementById("current-status").textContent, /next_active_line_0001/);
  assert.match(document.getElementById("current-status").textContent, /^accepted/);
  assert.notEqual(document.getElementById("current-status").textContent, "failed");
});

test("an expired speak command is rejected at the immediate browser dispatch boundary", async () => {
  let clock = 10_000;
  const fixture = await makeConsole({ now: () => clock });
  const { voiceConsole, synthesis, bridge, document } = fixture;
  await auditionAndEnable(fixture);
  const before = synthesis.spoken.length;

  bridge.pollResponses.push(
    speakResponse(SESSION_ID, {
      requestId: "already_expired_000001",
      text: "Do not speak after expiry.",
      expiresAt: clock,
    }),
  );
  await voiceConsole.pollOnce();
  await settle();

  assert.equal(synthesis.spoken.length, before);
  assert.equal(bridge.ready, false);
  assert.match(document.getElementById("readiness-status").textContent, /expired before browser playback/i);
  clock += 1;
});

test("Stop fences an in-flight poll, cancels the exact active generation, and ignores its late callback", async () => {
  const fixture = await makeConsole();
  const { voiceConsole, synthesis, bridge, document } = fixture;
  await auditionAndEnable(fixture);

  bridge.pollResponses.push(
    speakResponse(SESSION_ID, {
      requestId: "stopped_line_0000001",
      text: "Stop this line.",
    }),
  );
  await voiceConsole.pollOnce();
  const utterance = synthesis.spoken.at(-1);
  utterance.onstart();
  await settle();

  const finishBeforeStop = bridge.calls.filter(
    (call) => call.method === "EVENT" && call.payload.event === "finished",
  ).length;
  const cancelBeforeStop = synthesis.cancelCount;
  await voiceConsole.stop();
  const canceledReport = bridge.calls.find(
    (call) =>
      call.method === "EVENT" &&
      call.payload.requestId === "stopped_line_0000001" &&
      call.payload.event === "canceled",
  );
  assert.ok(canceledReport, "Stop must acknowledge cancellation for the exact request ID");
  assert.equal(synthesis.cancelCount, cancelBeforeStop + 1);

  utterance.onend();
  await settle();
  const finishAfterStop = bridge.calls.filter(
    (call) => call.method === "EVENT" && call.payload.event === "finished",
  ).length;
  assert.equal(finishAfterStop, finishBeforeStop);
  assert.equal(document.getElementById("current-status").textContent, "canceled · stopped_line_0000001");

  bridge.pollResponses.push({
    sessionId: SESSION_ID,
    command: null,
    events: [
      {
        sequence: 8,
        sessionId: SESSION_ID,
        requestId: "stopped_line_0000001",
        state: "started",
      },
    ],
    eventsLost: false,
    eventSequence: 8,
    active: null,
    waiting: null,
    gapPending: false,
  });
  await voiceConsole.pollOnce();
  assert.equal(
    document.getElementById("current-status").textContent,
    "canceled · stopped_line_0000001",
    "a delayed nonterminal event must not revive a canceled line",
  );

  const latePoll = deferred();
  bridge.pollHandler = () => latePoll.promise;
  const pollPromise = voiceConsole.pollOnce();
  await settle();
  const stopPromise = voiceConsole.stop();
  await stopPromise;
  latePoll.resolve(
    ok(
      speakResponse(SESSION_ID, {
        requestId: "late_line_00000001",
        text: "This stale response must not revive.",
      }),
    ),
  );
  await pollPromise;
  await settle();
  assert.equal(synthesis.spoken.some((item) => item.text === "This stale response must not revive."), false);
});

test("voiceschanged loss of the pinned voice disarms the session", async () => {
  const fixture = await makeConsole();
  const { voiceConsole, synthesis, bridge, document } = fixture;
  await auditionAndEnable(fixture);

  synthesis.voicesChanged([]);
  await settle();

  assert.equal(bridge.ready, false);
  assert.equal(voiceConsole.ready, false);
  assert.match(document.getElementById("readiness-status").textContent, /disappeared/i);
  assert.equal(document.getElementById("voice-select").value, VOICE.voiceURI);
});

test("poll requests are non-overlapping", async () => {
  const fixture = await makeConsole();
  const { voiceConsole, bridge } = fixture;
  const delayed = deferred();
  bridge.pollHandler = () => delayed.promise;

  const first = voiceConsole.pollOnce();
  const second = voiceConsole.pollOnce();
  await settle();
  assert.equal(
    bridge.calls.filter((call) => call.path === "/browser/poll").length,
    1,
  );
  delayed.resolve(ok(bridge.snapshot()));
  await Promise.all([first, second]);
});
