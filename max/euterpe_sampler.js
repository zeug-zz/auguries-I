// Bounded Max V8 sample loader and slice trigger for euterpe-listen.maxpat.
// OSC messages reach these methods only through the patch's loopback score
// receiver. Project-relative paths are resolved from the saved max/ folder.

const MAX_LOAD_WAIT_MS = 5000;
const MAX_SAMPLER_PATH_BYTES = 400;
const MAX_AUDIO_HEADER_BYTES = 65536;
const LOAD_FADE_MS = 5;
const SLICE_FADE_MS = 5;
const LOAD_DIAGNOSTIC_REASONS = Object.freeze([
    "patchdir_unavailable",
    "invalid_path",
    "preflight_open_failed",
    "preflight_size_invalid",
    "preflight_read_failed",
    "preflight_header_invalid",
    "preflight_duration_exceeded",
    "buffer_call_failed",
    "load_timeout",
    "buffer_metadata_failed",
    "metadata_mismatch"
]);

const SLOT_CONFIG = Object.freeze({
    "blake-a": {
        bufferName: "euterpe_sampler_blake_a",
        root: "tmp/dissolution/renders/",
        extensions: [".aiff", ".wav"],
        maxBytes: 16 * 1024 * 1024,
        maxDurationMs: 60000
    },
    "blake-b": {
        bufferName: "euterpe_sampler_blake_b",
        root: "tmp/dissolution/renders/",
        extensions: [".aiff", ".wav"],
        maxBytes: 16 * 1024 * 1024,
        maxDurationMs: 60000
    },
    "fragment-0": {
        bufferName: "euterpe_sampler_fragment_0",
        root: "tmp/dissolution/fragments/",
        extensions: [".wav"],
        maxBytes: 4 * 1024 * 1024,
        maxDurationMs: 9000
    },
    "fragment-1": {
        bufferName: "euterpe_sampler_fragment_1",
        root: "tmp/dissolution/fragments/",
        extensions: [".wav"],
        maxBytes: 4 * 1024 * 1024,
        maxDurationMs: 9000
    },
    "fragment-2": {
        bufferName: "euterpe_sampler_fragment_2",
        root: "tmp/dissolution/fragments/",
        extensions: [".wav"],
        maxBytes: 4 * 1024 * 1024,
        maxDurationMs: 9000
    },
    "fragment-3": {
        bufferName: "euterpe_sampler_fragment_3",
        root: "tmp/dissolution/fragments/",
        extensions: [".wav"],
        maxBytes: 4 * 1024 * 1024,
        maxDurationMs: 9000
    },
    "fragment-4": {
        bufferName: "euterpe_sampler_fragment_4",
        root: "tmp/dissolution/fragments/",
        extensions: [".wav"],
        maxBytes: 4 * 1024 * 1024,
        maxDurationMs: 9000
    },
    "fragment-5": {
        bufferName: "euterpe_sampler_fragment_5",
        root: "tmp/dissolution/fragments/",
        extensions: [".wav"],
        maxBytes: 4 * 1024 * 1024,
        maxDurationMs: 9000
    },
    "choir-ah": {
        bufferName: "euterpe_sampler_choir_ah",
        exactPath: "assets/choir/ah.wav",
        maxBytes: 4 * 1024 * 1024,
        maxDurationMs: 10000
    },
    "choir-ee": {
        bufferName: "euterpe_sampler_choir_ee",
        exactPath: "assets/choir/ee.wav",
        maxBytes: 4 * 1024 * 1024,
        maxDurationMs: 10000
    },
    "choir-oo": {
        bufferName: "euterpe_sampler_choir_oo",
        exactPath: "assets/choir/oo.wav",
        maxBytes: 4 * 1024 * 1024,
        maxDurationMs: 10000
    }
});

const slots = Object.create(null);
Object.keys(SLOT_CONFIG).forEach((slot) => {
    const config = SLOT_CONFIG[slot];
    const buffer = new Buffer(config.bufferName);
    slots[slot] = {
        config,
        buffer,
        ready: false,
        durationMs: 0,
        pending: null,
        quarantined: false,
        loadTimer: null,
        readTimer: null,
        diagnosticReasons: Object.create(null),
        sliceDiagnosticReasons: Object.create(null),
        voiceToken: 0,
        voiceTimers: []
    };
});

let projectRoot = null;
let masterEnabled = false;
let silenced = false;

function validAckSlot(slot) {
    return typeof slot === "string"
        && slot.length > 0
        && slot.length <= 64
        && /^[A-Za-z0-9][A-Za-z0-9-]*$/.test(slot);
}

function report(slot, ready) {
    if (!validAckSlot(slot) || (ready !== 0 && ready !== 1)) {
        return;
    }
    outlet(0, slot, ready);
}

function diagnoseLoadFailure(slot, reason) {
    const state = slots[slot];
    if (
        state === undefined
        || LOAD_DIAGNOSTIC_REASONS.indexOf(reason) === -1
        || Object.prototype.hasOwnProperty.call(state.diagnosticReasons, reason)
    ) {
        return;
    }
    state.diagnosticReasons[reason] = true;
    if (typeof post !== "function") {
        return;
    }
    try {
        post(`[euterpe sampler] load_failed slot=${slot} reason=${reason}\n`);
    } catch (_error) {
        // Diagnostics must not alter the fail-closed load or readiness state.
    }
}

function clearLoadDiagnostics(state) {
    state.diagnosticReasons = Object.create(null);
}

function diagnoseSlice(slot, reason) {
    const state = slots[slot];
    if (
        state === undefined
        || Object.prototype.hasOwnProperty.call(state.sliceDiagnosticReasons, reason)
    ) {
        return;
    }
    state.sliceDiagnosticReasons[reason] = true;
    if (typeof post !== "function") {
        return;
    }
    try {
        post(`[euterpe sampler] slice slot=${slot} reason=${reason}\n`);
    } catch (_error) {
        // Diagnostics must not alter slice dispatch.
    }
}

function validRelativePath(slot, relativePath) {
    if (
        typeof relativePath !== "string"
        || relativePath.length === 0
        || relativePath.length > MAX_SAMPLER_PATH_BYTES
        || relativePath.startsWith("/")
        || relativePath.indexOf("\\") !== -1
        || relativePath.indexOf(":") !== -1
        || /[^!-~]/.test(relativePath)
    ) {
        return false;
    }
    const segments = relativePath.split("/");
    if (
        segments.some((segment) =>
            !segment
            || segment === "."
            || segment === ".."
            || segment.length > 132
            || !/^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(segment)
        )
    ) {
        return false;
    }

    if (!Object.prototype.hasOwnProperty.call(SLOT_CONFIG, slot)) {
        return false;
    }
    const config = SLOT_CONFIG[slot];
    if (!config) {
        return false;
    }
    if (config.exactPath) {
        return relativePath === config.exactPath;
    }
    if (!relativePath.startsWith(config.root)) {
        return false;
    }
    const filename = relativePath.slice(config.root.length);
    if (!filename || filename.indexOf("/") !== -1) {
        return false;
    }
    const lowerFilename = filename.toLowerCase();
    return config.extensions.some((extension) => lowerFilename.endsWith(extension));
}

function absoluteProjectPath(relativePath) {
    if (projectRoot === null) {
        return null;
    }
    return `${projectRoot}/${relativePath}`;
}

function asciiAt(bytes, offset, length) {
    if (offset < 0 || offset + length > bytes.length) {
        return null;
    }
    let value = "";
    for (let index = offset; index < offset + length; index += 1) {
        if (bytes[index] < 0x20 || bytes[index] > 0x7e) {
            return null;
        }
        value += String.fromCharCode(bytes[index]);
    }
    return value;
}

function uint16le(bytes, offset) {
    if (offset < 0 || offset + 2 > bytes.length) {
        return null;
    }
    return bytes[offset] | (bytes[offset + 1] << 8);
}

function uint32le(bytes, offset) {
    if (offset < 0 || offset + 4 > bytes.length) {
        return null;
    }
    return (
        bytes[offset]
        + bytes[offset + 1] * 256
        + bytes[offset + 2] * 65536
        + bytes[offset + 3] * 16777216
    );
}

function uint16be(bytes, offset) {
    if (offset < 0 || offset + 2 > bytes.length) {
        return null;
    }
    return (bytes[offset] << 8) | bytes[offset + 1];
}

function uint32be(bytes, offset) {
    if (offset < 0 || offset + 4 > bytes.length) {
        return null;
    }
    return (
        bytes[offset] * 16777216
        + bytes[offset + 1] * 65536
        + bytes[offset + 2] * 256
        + bytes[offset + 3]
    );
}

function parseWavMetadata(bytes, fileSize) {
    if (
        asciiAt(bytes, 0, 4) !== "RIFF"
        || asciiAt(bytes, 8, 4) !== "WAVE"
    ) {
        return null;
    }
    const riffSize = uint32le(bytes, 4);
    if (riffSize === null || riffSize < 4 || riffSize + 8 > fileSize) {
        return null;
    }

    let format = null;
    let channels = null;
    let sampleRate = null;
    let byteRate = null;
    let blockAlign = null;
    let bitsPerSample = null;
    let dataBytes = null;
    let offset = 12;
    while (offset + 8 <= bytes.length) {
        const chunkId = asciiAt(bytes, offset, 4);
        const chunkSize = uint32le(bytes, offset + 4);
        if (
            chunkId === null
            || chunkSize === null
            || chunkSize > fileSize - offset - 8
        ) {
            return null;
        }
        const chunkStart = offset + 8;
        if (chunkId === "fmt ") {
            if (format !== null || chunkSize < 16 || chunkStart + 16 > bytes.length) {
                return null;
            }
            format = uint16le(bytes, chunkStart);
            channels = uint16le(bytes, chunkStart + 2);
            sampleRate = uint32le(bytes, chunkStart + 4);
            byteRate = uint32le(bytes, chunkStart + 8);
            blockAlign = uint16le(bytes, chunkStart + 12);
            bitsPerSample = uint16le(bytes, chunkStart + 14);
        } else if (chunkId === "data") {
            if (dataBytes !== null) {
                return null;
            }
            dataBytes = chunkSize;
        }
        if (format !== null && dataBytes !== null) {
            break;
        }
        offset = chunkStart + chunkSize + (chunkSize % 2);
    }
    if (
        (format !== 1 && format !== 3)
        || !Number.isInteger(channels)
        || channels < 1
        || channels > 2
        || !Number.isInteger(sampleRate)
        || sampleRate < 8000
        || sampleRate > 192000
        || !Number.isInteger(bitsPerSample)
        || (format === 1 && [8, 16, 24, 32].indexOf(bitsPerSample) === -1)
        || (format === 3 && bitsPerSample !== 32)
    ) {
        return null;
    }
    const bytesPerSample = bitsPerSample / 8;
    if (
        blockAlign !== channels * bytesPerSample
        || byteRate !== sampleRate * blockAlign
        || !Number.isInteger(dataBytes)
        || dataBytes <= 0
        || dataBytes % blockAlign !== 0
    ) {
        return null;
    }
    const frames = dataBytes / blockAlign;
    const durationMs = frames * 1000 / sampleRate;
    return Number.isFinite(durationMs) && durationMs > 0
        ? {frames, durationMs, sampleRate, channels}
        : null;
}

function extended80(bytes, offset) {
    const signExponent = uint16be(bytes, offset);
    const mantissaHigh = uint32be(bytes, offset + 2);
    const mantissaLow = uint32be(bytes, offset + 6);
    if (
        signExponent === null
        || mantissaHigh === null
        || mantissaLow === null
        || (signExponent & 0x8000) !== 0
        || (signExponent & 0x7fff) === 0
        || (signExponent & 0x7fff) === 0x7fff
    ) {
        return null;
    }
    const mantissa = mantissaHigh * 4294967296 + mantissaLow;
    const value = mantissa * Math.pow(2, (signExponent & 0x7fff) - 16383 - 63);
    return Number.isFinite(value) && value > 0 ? value : null;
}

function parseAiffMetadata(bytes, fileSize) {
    if (
        asciiAt(bytes, 0, 4) !== "FORM"
        || asciiAt(bytes, 8, 4) !== "AIFF"
    ) {
        return null;
    }
    const formSize = uint32be(bytes, 4);
    if (formSize === null || formSize < 4 || formSize + 8 > fileSize) {
        return null;
    }

    let channels = null;
    let frames = null;
    let bitsPerSample = null;
    let sampleRate = null;
    let sampleBytes = null;
    let offset = 12;
    while (offset + 8 <= bytes.length) {
        const chunkId = asciiAt(bytes, offset, 4);
        const chunkSize = uint32be(bytes, offset + 4);
        if (
            chunkId === null
            || chunkSize === null
            || chunkSize > fileSize - offset - 8
        ) {
            return null;
        }
        const chunkStart = offset + 8;
        if (chunkId === "COMM") {
            if (
                channels !== null
                || chunkSize < 18
                || chunkStart + 18 > bytes.length
            ) {
                return null;
            }
            channels = uint16be(bytes, chunkStart);
            frames = uint32be(bytes, chunkStart + 2);
            bitsPerSample = uint16be(bytes, chunkStart + 6);
            sampleRate = extended80(bytes, chunkStart + 8);
        } else if (chunkId === "SSND") {
            if (sampleBytes !== null || chunkSize < 8 || chunkStart + 8 > bytes.length) {
                return null;
            }
            const soundOffset = uint32be(bytes, chunkStart);
            if (soundOffset === null || soundOffset > chunkSize - 8) {
                return null;
            }
            sampleBytes = chunkSize - 8 - soundOffset;
        }
        if (channels !== null && sampleBytes !== null) {
            break;
        }
        offset = chunkStart + chunkSize + (chunkSize % 2);
    }
    if (
        !Number.isInteger(channels)
        || channels < 1
        || channels > 2
        || !Number.isInteger(frames)
        || frames <= 0
        || !Number.isInteger(bitsPerSample)
        || [8, 16, 24, 32].indexOf(bitsPerSample) === -1
        || !Number.isFinite(sampleRate)
        || sampleRate < 8000
        || sampleRate > 192000
        || !Number.isInteger(sampleBytes)
        || sampleBytes < frames * channels * bitsPerSample / 8
    ) {
        return null;
    }
    const durationMs = frames * 1000 / sampleRate;
    return Number.isFinite(durationMs) && durationMs > 0
        ? {frames, durationMs, sampleRate, channels}
        : null;
}

function preflightFile(filePath, relativePath, maxBytes, maxDurationMs) {
    let file = null;
    let failureReason = "preflight_open_failed";
    try {
        file = new File(filePath, "read");
        if (!file.isopen) {
            return {metadata: null, reason: "preflight_open_failed"};
        }
        failureReason = "preflight_size_invalid";
        const size = Number(file.eof);
        if (!Number.isFinite(size) || size < 12 || size > maxBytes) {
            return {metadata: null, reason: "preflight_size_invalid"};
        }
        failureReason = "preflight_read_failed";
        const header = Uint8Array.from(
            file.readbytes(Math.min(size, MAX_AUDIO_HEADER_BYTES))
        );
        failureReason = "preflight_header_invalid";
        const metadata = relativePath.toLowerCase().endsWith(".wav")
            ? parseWavMetadata(header, size)
            : parseAiffMetadata(header, size);
        if (metadata === null) {
            return {metadata: null, reason: "preflight_header_invalid"};
        }
        if (metadata.durationMs > maxDurationMs) {
            return {metadata: null, reason: "preflight_duration_exceeded"};
        }
        return {metadata, reason: null};
    } catch (_error) {
        return {metadata: null, reason: failureReason};
    } finally {
        if (file !== null) {
            try {
                file.close();
            } catch (_error) {
                // A failed close does not make the file eligible for playback.
            }
        }
    }
}

function clearLoadTimers(state) {
    if (state.loadTimer !== null) {
        clearTimeout(state.loadTimer);
        state.loadTimer = null;
    }
    if (state.readTimer !== null) {
        clearTimeout(state.readTimer);
        state.readTimer = null;
    }
}

function clearVoiceTimers(state) {
    state.voiceTimers.forEach((timer) => clearTimeout(timer));
    state.voiceTimers = [];
}

function scheduleVoiceTimer(state, callback, delayMs, token) {
    let timer = null;
    timer = setTimeout(() => {
        state.voiceTimers = state.voiceTimers.filter((item) => item !== timer);
        callback(token);
    }, delayMs);
    state.voiceTimers.push(timer);
}

function stopVoice(state, fadeMs) {
    state.voiceToken += 1;
    const token = state.voiceToken;
    clearVoiceTimers(state);
    const safeFadeMs = Math.max(0.1, Math.min(SLICE_FADE_MS, fadeMs || SLICE_FADE_MS));
    const stem = state.config.bufferName;
    messnamed(`${stem}_gain`, "list", 0, safeFadeMs);
    scheduleVoiceTimer(state, (scheduledToken) => {
        if (state.voiceToken !== scheduledToken) {
            return;
        }
        messnamed(`${stem}_rate`, "float", 0);
        messnamed(`${stem}_position`, "stop");
    }, safeFadeMs, token);
}

function stopAll() {
    Object.keys(slots).forEach((slot) => stopVoice(slots[slot], SLICE_FADE_MS));
}

function applyMasterGate() {
    const value = masterEnabled && !silenced ? 1 : 0;
    messnamed("euterpe_sampler_master_gain", "list", value, SLICE_FADE_MS);
}

function failLoad(slot, token, quarantineLateRead, reason) {
    const state = slots[slot];
    if (!state || state.pending === null || state.pending.token !== token) {
        return;
    }
    diagnoseLoadFailure(slot, reason);
    const readStarted = state.pending.readStarted;
    clearLoadTimers(state);
    state.pending = null;
    if (quarantineLateRead && readStarted) {
        state.quarantined = true;
    }
    state.ready = false;
    state.durationMs = 0;
    report(slot, 0);
    try {
        state.buffer.send("clear");
    } catch (_error) {
        // The readiness gate remains closed even if buffer cleanup fails.
    }
}

function load(slot, relativePath) {
    if (arguments.length !== 2 || typeof slot !== "string") {
        return;
    }
    const state = slots[slot];
    if (!state) {
        report(slot, 0);
        return;
    }
    if (state.pending !== null) {
        report(slot, 0);
        return;
    }
    if (state.quarantined) {
        report(slot, 0);
        return;
    }

    state.ready = false;
    state.durationMs = 0;
    stopVoice(state, LOAD_FADE_MS);
    if (!validRelativePath(slot, relativePath)) {
        diagnoseLoadFailure(slot, "invalid_path");
        report(slot, 0);
        return;
    }
    const absolutePath = absoluteProjectPath(relativePath);
    if (absolutePath === null) {
        diagnoseLoadFailure(slot, "patchdir_unavailable");
        report(slot, 0);
        return;
    }
    const preflight = preflightFile(
        absolutePath,
        relativePath,
        state.config.maxBytes,
        state.config.maxDurationMs
    );
    if (preflight.metadata === null) {
        diagnoseLoadFailure(slot, preflight.reason);
        report(slot, 0);
        return;
    }
    const metadata = preflight.metadata;

    const token = state.voiceToken + 1;
    const pending = {token, absolutePath, metadata, readStarted: false};
    state.pending = pending;
    state.loadTimer = setTimeout(
        () => failLoad(slot, token, true, "load_timeout"),
        MAX_LOAD_WAIT_MS
    );
    state.readTimer = setTimeout(() => {
        if (state.pending !== pending) {
            return;
        }
        state.readTimer = null;
        try {
            state.buffer.setattr("sr", metadata.sampleRate);
            state.buffer.send("sizeinsamps", metadata.frames, 2);
            pending.readStarted = true;
            state.buffer.send(
                "read",
                absolutePath,
                0,
                metadata.durationMs,
                2
            );
        } catch (_error) {
            failLoad(slot, token, true, "buffer_call_failed");
        }
    }, LOAD_FADE_MS + 1);
}

function bufferdone(slot) {
    if (arguments.length !== 1 || typeof slot !== "string") {
        return;
    }
    const state = slots[slot];
    if (state !== undefined && state.quarantined && state.pending === null) {
        state.quarantined = false;
        try {
            state.buffer.send("clear");
        } catch (_error) {
            // The sample remains unavailable until a future successful load.
        }
        return;
    }
    if (state === undefined || state.pending === null || !state.pending.readStarted) {
        return;
    }
    let frames;
    let durationMs;
    let channels;
    try {
        frames = state.buffer.framecount();
        durationMs = state.buffer.length();
        channels = state.buffer.channelcount();
    } catch (_error) {
        failLoad(slot, state.pending.token, false, "buffer_metadata_failed");
        return;
    }
    if (
        !Number.isInteger(frames)
        || frames <= 0
        || !Number.isFinite(durationMs)
        || durationMs <= 0
        || durationMs > state.config.maxDurationMs
        || !Number.isInteger(channels)
        || channels < 1
        || channels > 2
        || frames !== state.pending.metadata.frames
        || Math.abs(durationMs - state.pending.metadata.durationMs)
            > 1000 / state.pending.metadata.sampleRate
    ) {
        failLoad(slot, state.pending.token, false, "metadata_mismatch");
        return;
    }

    clearLoadTimers(state);
    state.pending = null;
    state.durationMs = durationMs;
    clearLoadDiagnostics(state);
    state.ready = true;
    report(slot, 1);
}

function validSlice(channel, slot, start, length, transpose, reverse, gain) {
    return Number.isInteger(channel)
        && [2, 4, 6].indexOf(channel) !== -1
        && typeof slot === "string"
        && slots[slot] !== undefined
        && Number.isFinite(start)
        && start >= 0
        && start < 1
        && Number.isFinite(length)
        && length > 0
        && start + length <= 1
        && Number.isFinite(transpose)
        && transpose >= -24
        && transpose <= 24
        && Number.isInteger(reverse)
        && (reverse === 0 || reverse === 1)
        && Number.isFinite(gain)
        && gain >= 0
        && gain <= 1;
}

function slice(channel, slot, start, length, transpose, reverse, gain) {
    if (
        arguments.length !== 7
        || !validSlice(channel, slot, start, length, transpose, reverse, gain)
    ) {
        if (typeof slot === "string" && slots[slot] !== undefined) {
            diagnoseSlice(slot, "invalid_request");
        }
        if (typeof slot === "string") {
            report(slot, 0);
        }
        return;
    }
    const state = slots[slot];
    if (!state.ready) {
        diagnoseSlice(slot, "not_ready");
        report(slot, 0);
        return;
    }
    if (masterEnabled !== true) {
        diagnoseSlice(slot, "master_off");
        report(slot, 0);
        return;
    }
    if (silenced) {
        diagnoseSlice(slot, "silenced");
        report(slot, 0);
        return;
    }

    const sliceMs = state.durationMs * length;
    const rateMagnitude = Math.pow(2, transpose / 12);
    const playbackMs = sliceMs / rateMagnitude;
    if (!Number.isFinite(playbackMs) || playbackMs <= 0) {
        diagnoseSlice(slot, "unusable_timing");
        report(slot, 0);
        return;
    }

    const startMs = state.durationMs * start;
    const endMs = state.durationMs * (start + length);
    const positionMs = reverse === 1
        ? Math.max(startMs, endMs - Math.min(0.01, sliceMs / 2))
        : startMs;
    const rate = reverse === 1 ? -rateMagnitude : rateMagnitude;
    const fadeMs = Math.max(0.1, Math.min(SLICE_FADE_MS, playbackMs / 4));
    stopVoice(state, fadeMs);
    const token = state.voiceToken;
    const stem = state.config.bufferName;

    scheduleVoiceTimer(state, (scheduledToken) => {
        if (
            state.voiceToken !== scheduledToken
            || !state.ready
            || !masterEnabled
            || silenced
        ) {
            return;
        }
        messnamed(`${stem}_position`, "float", positionMs);
        messnamed(`${stem}_gain`, "list", gain, fadeMs);
        messnamed(`${stem}_rate`, "float", rate);
        diagnoseSlice(slot, "slice_started");
    }, fadeMs, token);

    scheduleVoiceTimer(state, (scheduledToken) => {
        if (state.voiceToken === scheduledToken) {
            messnamed(`${stem}_gain`, "list", 0, fadeMs);
        }
    }, Math.max(fadeMs, playbackMs - fadeMs), token);
    scheduleVoiceTimer(state, (scheduledToken) => {
        if (state.voiceToken === scheduledToken) {
            messnamed(`${stem}_rate`, "float", 0);
            messnamed(`${stem}_position`, "stop");
        }
    }, Math.max(fadeMs, playbackMs), token);
}

function master(value) {
    if (arguments.length !== 1 || !Number.isInteger(value) || (value !== 0 && value !== 1)) {
        return;
    }
    masterEnabled = value === 1;
    if (!masterEnabled) {
        stopAll();
    }
    applyMasterGate();
}

function alloff() {
    if (arguments.length !== 0) {
        return;
    }
    silenced = true;
    stopAll();
    applyMasterGate();
}

function status(region, index, frozen, isSilenced, ending, stale, runaway, selfEcho, pitchClass) {
    const args = Array.from(arguments);
    if (
        args.length !== 9
        || !Number.isInteger(region)
        || region < 0
        || region > 4
        || !Number.isFinite(index)
        || index < 0
        || index > 1
        || args.slice(2, 8).some((value) => !Number.isInteger(value) || (value !== 0 && value !== 1))
        || !Number.isInteger(pitchClass)
        || pitchClass < -1
        || pitchClass > 11
    ) {
        return;
    }
    silenced = isSilenced === 1;
    if (silenced) {
        stopAll();
    }
    applyMasterGate();
}

function patchdir(value) {
    if (arguments.length !== 1 || typeof value !== "string") {
        projectRoot = null;
        return;
    }
    const patchDirectory = value.replace(/\/+$/, "");
    const parentSeparator = patchDirectory.lastIndexOf("/");
    if (
        parentSeparator < 0
        || patchDirectory.slice(parentSeparator + 1) !== "max"
    ) {
        projectRoot = null;
        return;
    }
    const root = patchDirectory.slice(0, parentSeparator);
    projectRoot = root.length > 0 ? root : null;
}
