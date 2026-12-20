const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const buffers = new Map();
function writeUInt16BE(buffer, value, offset) {
    buffer.writeUInt16BE(value, offset);
}

function writeUInt32BE(buffer, value, offset) {
    buffer.writeUInt32BE(value, offset);
}

function extended80(value) {
    let exponent = Math.floor(Math.log2(value));
    let mantissa = value / Math.pow(2, exponent);
    while (mantissa < 1) {
        mantissa *= 2;
        exponent -= 1;
    }
    while (mantissa >= 2) {
        mantissa /= 2;
        exponent += 1;
    }
    const biasedExponent = exponent + 16383;
    const significand = BigInt(Math.round(mantissa * Math.pow(2, 63)));
    const bytes = Buffer.alloc(10);
    bytes.writeUInt16BE(biasedExponent, 0);
    bytes.writeUInt32BE(Number(significand >> 32n), 2);
    bytes.writeUInt32BE(Number(significand & 0xffffffffn), 6);
    return bytes;
}

function makeAiff({channels = 2, frames = 48000, sampleRate = 48000} = {}) {
    const dataBytes = frames * channels * 2;
    const comm = Buffer.alloc(18);
    writeUInt16BE(comm, channels, 0);
    writeUInt32BE(comm, frames, 2);
    writeUInt16BE(comm, 16, 6);
    extended80(sampleRate).copy(comm, 8);
    const sound = Buffer.alloc(8 + dataBytes);
    writeUInt32BE(sound, 0, 0);
    writeUInt32BE(sound, 0, 4);
    const commChunk = Buffer.concat([
        Buffer.from("COMM"),
        Buffer.from([0, 0, 0, comm.length]),
        comm
    ]);
    const soundChunkSize = Buffer.alloc(4);
    writeUInt32BE(soundChunkSize, sound.length, 0);
    const soundChunk = Buffer.concat([
        Buffer.from("SSND"),
        soundChunkSize,
        sound
    ]);
    const formSize = Buffer.alloc(4);
    writeUInt32BE(formSize, 4 + commChunk.length + soundChunk.length, 0);
    return Buffer.concat([
        Buffer.from("FORM"),
        formSize,
        Buffer.from("AIFF"),
        commChunk,
        soundChunk
    ]);
}

function makeWav({
    channels = 2,
    frames = 48000,
    sampleRate = 48000,
    bitsPerSample = 16,
    junkBytes = 0,
    includePayload = true
} = {}) {
    const blockAlign = channels * bitsPerSample / 8;
    const dataBytes = frames * blockAlign;
    const junkChunkBytes = junkBytes > 0
        ? 8 + junkBytes + (junkBytes % 2)
        : 0;
    const formatOffset = 12 + junkChunkBytes;
    const dataOffset = formatOffset + 24;
    const bytes = Buffer.alloc(
        includePayload ? dataOffset + 8 + dataBytes : dataOffset + 8
    );
    bytes.write("RIFF", 0, "ascii");
    bytes.writeUInt32LE(dataOffset + 8 + dataBytes - 8, 4);
    bytes.write("WAVE", 8, "ascii");
    if (junkChunkBytes > 0) {
        bytes.write("JUNK", 12, "ascii");
        bytes.writeUInt32LE(junkBytes, 16);
    }
    bytes.write("fmt ", formatOffset, "ascii");
    bytes.writeUInt32LE(16, formatOffset + 4);
    bytes.writeUInt16LE(1, formatOffset + 8);
    bytes.writeUInt16LE(channels, formatOffset + 10);
    bytes.writeUInt32LE(sampleRate, formatOffset + 12);
    bytes.writeUInt32LE(sampleRate * blockAlign, formatOffset + 16);
    bytes.writeUInt16LE(blockAlign, formatOffset + 20);
    bytes.writeUInt16LE(bitsPerSample, formatOffset + 22);
    bytes.write("data", dataOffset, "ascii");
    bytes.writeUInt32LE(dataBytes, dataOffset + 4);
    return bytes;
}

const capturedFragmentPath =
    "/euterpe/tmp/dissolution/fragments/frag-captured.wav";
const capturedFragmentFrames = 48000 * 6;
const capturedFragmentHeader = makeWav({
    frames: capturedFragmentFrames,
    bitsPerSample: 24,
    junkBytes: 52,
    includePayload: false
});
const files = new Map([
    ["/euterpe/tmp/dissolution/renders/line.aiff", makeAiff()],
    ["/euterpe/tmp/dissolution/renders/oversized.wav", makeWav()],
    ["/euterpe/tmp/dissolution/fragments/frag-1.wav", makeWav()],
    [capturedFragmentPath, capturedFragmentHeader],
    [
        "/euterpe/tmp/dissolution/fragments/read-fail.wav",
        makeWav()
    ],
    ["/euterpe/tmp/dissolution/fragments/too-long.wav", makeWav({
        frames: 48000 * 10,
        includePayload: false
    })],
    [
        "/euterpe/tmp/dissolution/fragments/bad.wav",
        Buffer.from("not-a-wave-1234")
    ]
]);
const reportedFileSizes = new Map([
    [
        "/euterpe/tmp/dissolution/renders/oversized.wav",
        16 * 1024 * 1024 + 1
    ],
    [
        "/euterpe/tmp/dissolution/fragments/too-long.wav",
        44 + 48000 * 10 * 4
    ],
    [
        capturedFragmentPath,
        capturedFragmentHeader.length + capturedFragmentFrames * 2 * 3
    ]
]);
const readFailures = new Set([
    "/euterpe/tmp/dissolution/fragments/read-fail.wav"
]);
class MockBuffer {
    constructor(name) {
        this.name = name;
        this.messages = [];
        this.frames = 48000;
        this.duration = 1000;
        this.channels = 2;
        this.sampleRate = 48000;
        this.failMessage = null;
        buffers.set(name, this);
    }

    send(...message) {
        if (this.failMessage === message[0]) {
            throw new Error("mock buffer call failure");
        }
        this.messages.push(message);
        if (message[0] === "sizeinsamps") {
            this.frames = message[1];
            this.channels = message[2];
        }
    }

    setattr(name, value) {
        assert.equal(name, "sr");
        this.sampleRate = value;
    }

    framecount() {
        return this.frames;
    }

    length() {
        return this.frames * 1000 / this.sampleRate;
    }

    channelcount() {
        return this.channels;
    }
}

class MockFile {
    constructor(path) {
        this.path = path;
        this.isopen = files.has(path);
        this.bytes = files.get(path) || Buffer.alloc(0);
        this.eof = reportedFileSizes.get(path) || this.bytes.length;
        this.position = 0;
    }

    readbytes(count) {
        if (readFailures.has(this.path)) {
            throw new Error("mock file read failure");
        }
        const bytes = this.bytes.subarray(this.position, this.position + count);
        this.position += bytes.length;
        return [...bytes];
    }

    close() {}
}

let nextTimerId = 1;
const timers = new Map();
const namedMessages = [];
const samplerOutlets = [];
const samplerConsole = [];
const samplerContext = vm.createContext({
    Buffer: MockBuffer,
    File: MockFile,
    Number,
    Math,
    Object,
    Array,
    setTimeout(callback, delay) {
        const id = nextTimerId++;
        timers.set(id, {callback, delay});
        return id;
    },
    clearTimeout(id) {
        timers.delete(id);
    },
    messnamed(...values) {
        namedMessages.push(values);
    },
    outlet(...values) {
        samplerOutlets.push(values);
    },
    post(message) {
        const record = String(message);
        assert.equal(record.endsWith("\n"), true);
        assert.equal(record.endsWith("\n\n"), false);
        assert.equal((record.match(/\n/g) || []).length, 1);
        samplerConsole.push(record.slice(0, -1));
    }
});
vm.runInContext(
    fs.readFileSync("max/euterpe_sampler.js", "utf8"),
    samplerContext,
    {filename: "max/euterpe_sampler.js"}
);

function runTimersThrough(maxDelay) {
    let count = 0;
    while (count < 1000) {
        const next = [...timers.entries()]
            .filter(([, timer]) => timer.delay <= maxDelay)
            .sort(([leftId], [rightId]) => leftId - rightId)[0];
        if (!next) {
            return;
        }
        const [id, timer] = next;
        timers.delete(id);
        timer.callback();
        count += 1;
    }
    throw new Error("timer harness exceeded its bounded callback count");
}

function slotState(slot) {
    return vm.runInContext(`slots[${JSON.stringify(slot)}]`, samplerContext);
}

samplerContext.patchdir("/euterpe/max");
samplerContext.master(1);
samplerContext.slice(4, "blake-a", 0.1, 0.2, 0, 0, 0.5);
assert.equal(slotState("blake-a").ready, false);
assert.equal(
    samplerConsole.includes("[euterpe sampler] slice slot=blake-a reason=not_ready"),
    true
);
assert.equal(
    samplerOutlets.at(-1)[1],
    "blake-a"
);
assert.equal(samplerOutlets.at(-1)[2], 0);
assert.equal(
    namedMessages.some((message) => message[0] === "euterpe_sampler_blake_a_rate"),
    false
);

samplerContext.load("blake-a", "tmp/dissolution/renders/../outside.aiff");
assert.equal(samplerOutlets.at(-1)[2], 0);
assert.equal(
    samplerConsole.filter(
        (line) =>
            line === "[euterpe sampler] load_failed slot=blake-a reason=invalid_path"
    ).length,
    1
);
samplerContext.load("blake-a", "tmp/dissolution/renders/../outside.aiff");
assert.equal(
    samplerConsole.filter(
        (line) =>
            line === "[euterpe sampler] load_failed slot=blake-a reason=invalid_path"
    ).length,
    1
);
assert.equal(
    buffers.get("euterpe_sampler_blake_a").messages.some(
        (message) => message[0] === "read"
    ),
    false
);

samplerContext.load("fragment-1", "tmp/dissolution/fragments/bad.wav");
assert.equal(samplerOutlets.at(-1)[2], 0);
assert.equal(slotState("fragment-1").pending, null);
assert.equal(
    samplerConsole.includes(
        "[euterpe sampler] load_failed slot=fragment-1 reason=preflight_header_invalid"
    ),
    true
);
assert.equal(
    buffers.get("euterpe_sampler_fragment_1").messages.some(
        (message) => message[0] === "read"
    ),
    false
);
samplerContext.load("blake-b", "tmp/dissolution/renders/oversized.wav");
assert.equal(samplerOutlets.at(-1)[2], 0);
assert.equal(slotState("blake-b").pending, null);
assert.equal(
    samplerConsole.includes(
        "[euterpe sampler] load_failed slot=blake-b reason=preflight_size_invalid"
    ),
    true
);
assert.equal(
    buffers.get("euterpe_sampler_blake_b").messages.some(
        (message) => message[0] === "read"
    ),
    false
);
samplerContext.load("fragment-2", "tmp/dissolution/fragments/too-long.wav");
assert.equal(samplerOutlets.at(-1)[2], 0);
assert.equal(slotState("fragment-2").pending, null);
assert.equal(
    samplerConsole.includes(
        "[euterpe sampler] load_failed slot=fragment-2 reason=preflight_duration_exceeded"
    ),
    true
);
assert.equal(
    buffers.get("euterpe_sampler_fragment_2").messages.some(
        (message) => message[0] === "read"
    ),
    false
);

samplerContext.patchdir("/euterpe/not-max");
samplerContext.load("fragment-3", "tmp/dissolution/fragments/frag-1.wav");
assert.equal(samplerOutlets.at(-1)[2], 0);
assert.equal(
    samplerConsole.includes(
        "[euterpe sampler] load_failed slot=fragment-3 reason=patchdir_unavailable"
    ),
    true
);
samplerContext.patchdir("/euterpe/max");

samplerContext.load("fragment-3", "tmp/dissolution/fragments/read-fail.wav");
assert.equal(samplerOutlets.at(-1)[2], 0);
assert.equal(
    samplerConsole.includes(
        "[euterpe sampler] load_failed slot=fragment-3 reason=preflight_read_failed"
    ),
    true
);

samplerContext.load("blake-a", "tmp/dissolution/renders/line.aiff");
assert.equal(slotState("blake-a").ready, false);
runTimersThrough(6);
assert.equal(
    buffers.get("euterpe_sampler_blake_a").messages.some(
        (message) => message[0] === "read"
    ),
    true
);
assert.deepEqual(
    buffers.get("euterpe_sampler_blake_a").messages.slice(-2).map((message) => message[0]),
    ["sizeinsamps", "read"]
);
assert.equal(slotState("blake-a").ready, false);
samplerContext.bufferdone("blake-a");
assert.equal(slotState("blake-a").ready, true);
assert.equal(slotState("blake-a").diagnosticReasons.invalid_path, undefined);
assert.deepEqual(samplerOutlets.at(-1), [0, "blake-a", 1]);

samplerContext.load(
    "fragment-3",
    "tmp/dissolution/fragments/frag-captured.wav"
);
runTimersThrough(6);
assert.equal(
    buffers.get("euterpe_sampler_fragment_3").messages.some(
        (message) => message[0] === "read"
    ),
    true
);
samplerContext.bufferdone("fragment-3");
assert.equal(slotState("fragment-3").ready, true);
assert.equal(
    samplerConsole.includes(
        "[euterpe sampler] load_failed slot=fragment-3 reason=preflight_header_invalid"
    ),
    false
);

const startedBeforeValidSlice = samplerConsole.filter(
    (line) => line === "[euterpe sampler] slice slot=blake-a reason=slice_started"
).length;
samplerContext.slice(4, "blake-a", 0.1, 0.2, -12, 1, 0.5);
assert.equal(
    samplerConsole.filter(
        (line) => line === "[euterpe sampler] slice slot=blake-a reason=slice_started"
    ).length,
    startedBeforeValidSlice
);
runTimersThrough(5);
assert.equal(
    samplerConsole.filter(
        (line) => line === "[euterpe sampler] slice slot=blake-a reason=slice_started"
    ).length,
    startedBeforeValidSlice + 1
);
assert.equal(
    namedMessages.some(
        (message) =>
            message[0] === "euterpe_sampler_blake_a_rate"
            && message[1] === "float"
            && message[2] === -0.5
    ),
    true
);
assert.equal(
    namedMessages.some(
        (message) =>
            message[0] === "euterpe_sampler_blake_a_position"
            && message[1] === "float"
            && Math.abs(message[2] - 299.99) < 0.001
    ),
    true
);
samplerContext.slice(4, "blake-a", 0.9, 0.2, 0, 0, 0.5);
assert.equal(samplerOutlets.at(-1)[2], 0);
for (const invalidSlice of [
    [3, "blake-a", 0.1, 0.2, 0, 0, 0.5],
    [4, "blake-a", 0.1, 0.2, 25, 0, 0.5],
    [4, "blake-a", 0.1, 0.2, 0, 2, 0.5],
    [4, "blake-a", 0.1, 0.2, 0, 0, 1.1]
]) {
    const playbackMessagesBeforeInvalidSlice = namedMessages.length;
    samplerContext.slice(...invalidSlice);
    assert.equal(namedMessages.length, playbackMessagesBeforeInvalidSlice);
}
assert.equal(
    samplerConsole.filter(
        (line) => line === "[euterpe sampler] slice slot=blake-a reason=invalid_request"
    ).length,
    1
);
samplerContext.master(0);
const playbackMessagesBeforeMasterOff = namedMessages.length;
samplerContext.slice(4, "blake-a", 0.1, 0.2, 0, 0, 0.5);
assert.equal(namedMessages.length, playbackMessagesBeforeMasterOff);
assert.equal(
    samplerConsole.includes("[euterpe sampler] slice slot=blake-a reason=master_off"),
    true
);
samplerContext.alloff();
samplerContext.master(1);
const playbackMessagesAfterAlloff = namedMessages.length;
samplerContext.slice(4, "blake-a", 0.1, 0.2, 0, 0, 0.5);
assert.equal(namedMessages.length, playbackMessagesAfterAlloff);
assert.equal(
    samplerConsole.includes("[euterpe sampler] slice slot=blake-a reason=silenced"),
    true
);
assert.equal(
    samplerConsole.every(
        (line) =>
            /^\[euterpe sampler\] (?:load_failed|slice) slot=[a-z0-9-]+ reason=[a-z_]+$/.test(line)
            && !line.includes("tmp/")
            && !line.includes(".wav")
            && !line.includes(".aiff")
    ),
    true
);
assert.equal(
    namedMessages.some(
        (message) =>
            message[0] === "euterpe_sampler_master_gain"
            && message[1] === "list"
            && message[2] === 0
    ),
    true
);

samplerContext.load("blake-b", "tmp/dissolution/renders/missing.aiff");
assert.equal(slotState("blake-b").ready, false);
assert.equal(samplerOutlets.at(-1)[2], 0);
assert.equal(
    samplerConsole.includes(
        "[euterpe sampler] load_failed slot=blake-b reason=preflight_open_failed"
    ),
    true
);
assert.equal(
    buffers.get("euterpe_sampler_blake_b").messages.some(
        (message) => message[0] === "read"
    ),
    false
);

samplerContext.load("fragment-0", "tmp/dissolution/fragments/frag-1.wav");
runTimersThrough(6);
assert.equal(slotState("fragment-0").ready, false);
runTimersThrough(5000);
assert.equal(slotState("fragment-0").quarantined, true);
assert.equal(samplerOutlets.at(-1)[2], 0);
assert.equal(
    samplerConsole.includes(
        "[euterpe sampler] load_failed slot=fragment-0 reason=load_timeout"
    ),
    true
);
samplerContext.load("fragment-0", "tmp/dissolution/fragments/frag-1.wav");
assert.equal(slotState("fragment-0").quarantined, true);
assert.equal(samplerOutlets.at(-1)[2], 0);
samplerContext.bufferdone("fragment-0");
assert.equal(slotState("fragment-0").quarantined, false);
samplerContext.load("fragment-0", "tmp/dissolution/fragments/frag-1.wav");
runTimersThrough(6);
samplerContext.bufferdone("fragment-0");
assert.equal(slotState("fragment-0").ready, true);

const fragmentFourBuffer = buffers.get("euterpe_sampler_fragment_4");
fragmentFourBuffer.failMessage = "read";
samplerContext.load("fragment-4", "tmp/dissolution/fragments/frag-1.wav");
runTimersThrough(6);
assert.equal(slotState("fragment-4").quarantined, true);
assert.equal(
    samplerConsole.filter(
        (line) =>
            line === "[euterpe sampler] load_failed slot=fragment-4 reason=buffer_call_failed"
    ).length,
    1
);
samplerContext.bufferdone("fragment-4");
samplerContext.load("fragment-4", "tmp/dissolution/fragments/frag-1.wav");
runTimersThrough(6);
assert.equal(
    samplerConsole.filter(
        (line) =>
            line === "[euterpe sampler] load_failed slot=fragment-4 reason=buffer_call_failed"
    ).length,
    1
);
fragmentFourBuffer.failMessage = null;
samplerContext.bufferdone("fragment-4");
samplerContext.load("fragment-4", "tmp/dissolution/fragments/frag-1.wav");
runTimersThrough(6);
fragmentFourBuffer.frames += 1;
samplerContext.bufferdone("fragment-4");
assert.equal(slotState("fragment-4").ready, false);
assert.equal(
    samplerConsole.includes(
        "[euterpe sampler] load_failed slot=fragment-4 reason=metadata_mismatch"
    ),
    true
);

samplerContext.load("fragment-5", "tmp/dissolution/fragments/frag-1.wav");
runTimersThrough(6);
const fragmentFiveBuffer = buffers.get("euterpe_sampler_fragment_5");
fragmentFiveBuffer.framecount = () => {
    throw new Error("mock metadata read failure");
};
samplerContext.bufferdone("fragment-5");
assert.equal(
    samplerConsole.includes(
        "[euterpe sampler] load_failed slot=fragment-5 reason=buffer_metadata_failed"
    ),
    true
);

assert.equal(
    samplerConsole.every(
        (line) =>
            /^\[euterpe sampler\] (?:load_failed|slice) slot=[a-z0-9-]+ reason=[a-z_]+$/.test(line)
            && !line.includes("tmp/")
            && !line.includes(".wav")
            && !line.includes(".aiff")
    ),
    true
);

console.log("Max V8 sampler harness passed");
