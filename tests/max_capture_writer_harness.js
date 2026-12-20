const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const SOURCE = fs.readFileSync("max/euterpe_capture.js", "utf8");
const MAX_BYTES = 4 * 1024 * 1024;
const HEADER_BUDGET = 1024;
const FRAME_BYTES = 6;
const RATE = 10;
const CAPACITY = 12 * RATE;

class MockBuffer {
    constructor(name) {
        this.name = name;
        this.frames = CAPACITY;
        this.sampleRate = RATE;
        this.pokes = new Map();
        this.messages = [];
        this.peekCalls = [];
        this.writePath = null;
    }

    framecount() {
        return this.frames;
    }

    length() {
        return this.frames * 1000 / this.sampleRate;
    }

    setattr(name, value) {
        assert.equal(name, "sr");
        this.sampleRate = value;
    }

    send(...message) {
        this.messages.push(message);
        if (message[0] === "sizeinsamps") {
            this.frames = message[1];
        } else if (message[0] === "writewave") {
            this.writePath = message[1];
        }
    }

    peek(channel, start, count) {
        this.peekCalls.push([channel, start, count]);
        if (count > 10_000) {
            return new Array(count);
        }
        const channelBase = channel * 10_000;
        return Array.from(
            {length: count},
            (_, index) => channelBase + ((start + index) % CAPACITY)
        );
    }

    poke(channel, start, samples) {
        assert.equal(start, 0);
        this.pokes.set(channel, samples);
    }
}

function makeContext({mode, rate = RATE} = {}) {
    const buffers = new Map();
    const outlets = [];
    const timers = new Map();
    let nextTimer = 1;
    class RateBuffer extends MockBuffer {
        constructor(name) {
            super(name);
            this.frames = 12 * rate;
            this.sampleRate = rate;
            buffers.set(name, this);
        }

        peek(channel, start, count) {
            this.peekCalls.push([channel, start, count]);
            if (count > 10_000) {
                return new Array(count);
            }
            const channelBase = channel * 10_000;
            return Array.from(
                {length: count},
                (_, index) => channelBase + ((start + index) % this.frames)
            );
        }
    }
    const globals = {
        Buffer: RateBuffer,
        Number,
        Math,
        Date: {now: () => 1_730_000_000_000},
        setTimeout(callback, delay) {
            const id = nextTimer++;
            timers.set(id, {callback, delay});
            return id;
        },
        clearTimeout(id) {
            timers.delete(id);
        },
        outlet(...values) {
            outlets.push(values);
        }
    };
    if (mode !== undefined) {
        globals.jsarguments = mode === null
            ? ["euterpe_capture.js"]
            : ["euterpe_capture.js", mode];
    }
    const context = vm.createContext(globals);
    vm.runInContext(SOURCE, context, {filename: "max/euterpe_capture.js"});
    context.patchdir("/euterpe/max");
    context.samplerate(rate);
    context.recording(1);
    return {context, buffers, outlets, timers};
}

function selectedFacts({
    requestId,
    seconds,
    rate = RATE,
    epoch = "dsp-session-a",
    generation = 0,
    cue = 220,
    delay = 5,
    origin = 100,
    latest = 225,
    validStart = 200,
    validEnd = latest,
    referenceHealthy = 1,
    processorOutputValid = 1,
    inhibited = []
}) {
    const capacity = 12 * rate;
    const requestedFrames = Math.floor(seconds * rate);
    const sizeLimit = Math.floor((MAX_BYTES - HEADER_BUDGET) / FRAME_BYTES);
    const frameCount = Math.min(requestedFrames, 9 * rate, sizeLimit);
    const end = cue + delay;
    const start = end - frameCount;
    const ringStart = ((start - origin) % capacity + capacity) % capacity;
    const ringHead = ((latest - origin) % capacity + capacity) % capacity;
    return [
        1,
        requestId,
        epoch,
        generation,
        cue,
        delay,
        rate,
        origin,
        latest,
        validStart,
        validEnd,
        referenceHealthy,
        processorOutputValid,
        start,
        end,
        frameCount,
        capacity,
        ringStart,
        ringHead,
        inhibited.length,
        ...inhibited.flatMap(({start: left, end: right}) => [left, right])
    ];
}

function lastOutcome(outlets, name) {
    return outlets
        .filter((message) => message[1] === name)
        .at(-1);
}

function requestClean(context, outlets, seconds = 2) {
    context.duration(seconds);
    const request = lastOutcome(outlets, "cleaned_request");
    assert.ok(request, "cleaned writer should request producer facts");
    return request[2];
}

function finishClean(context, requestId, facts, capacity = CAPACITY) {
    context.cleanwindow(...facts);
    context.phase(facts[18] / capacity);
    context.recording(0);
    context.begin();
}

{
    const {context, buffers, outlets} = makeContext({
        mode: "cleaned_ortf_residual"
    });
    const requestId = requestClean(context, outlets);
    const facts = selectedFacts({requestId, seconds: 2});

    // A healthy silent reference is valid: validity comes from explicit
    // producer facts, never from the reference's amplitude.
    finishClean(context, requestId, facts);
    const ring = buffers.get("euterpe_capture_preroll");
    const exportBuffer = buffers.get("euterpe_capture_export");
    assert.deepEqual(ring.peekCalls, [
        [1, 105, 15],
        [1, 0, 5],
        [2, 105, 15],
        [2, 0, 5]
    ]);
    assert.deepEqual(exportBuffer.pokes.get(1), [
        ...Array.from({length: 15}, (_, i) => 10_105 + i),
        ...Array.from({length: 5}, (_, i) => 10_000 + i)
    ]);
    assert.deepEqual(exportBuffer.pokes.get(2), [
        ...Array.from({length: 15}, (_, i) => 20_105 + i),
        ...Array.from({length: 5}, (_, i) => 20_000 + i)
    ]);
    assert.equal(exportBuffer.sampleRate, RATE);
    assert.equal(exportBuffer.framecount(), 20);
    assert.equal(
        exportBuffer.writePath,
        "/euterpe/tmp/dissolution/fragments/frag-1730000000000-cleaned-1.wav"
    );
    assert.ok(lastOutcome(outlets, "capture"));
    assert.ok(lastOutcome(outlets, "resume"));
    context.written();
    const ack = lastOutcome(outlets, "ack");
    assert.equal(ack[2], "frag-1730000000000-cleaned-1.wav");
    assert.equal(ack[3], 2);
}

{
    const {context, outlets} = makeContext({mode: "raw"});
    context.duration(2);
    assert.equal(lastOutcome(outlets, "capture"), undefined);
    assert.equal(lastOutcome(outlets, "capture_rejected")[2], "unconfigured");
    context.cleanwindow();
    assert.equal(
        lastOutcome(outlets, "capture_rejected")[2],
        "unconfigured"
    );
}

{
    const {context, outlets, timers} = makeContext({
        mode: "cleaned_ortf_residual"
    });
    requestClean(context, outlets);
    assert.equal(timers.size, 1);
    const [timerId, timer] = [...timers.entries()][0];
    timers.delete(timerId);
    timer.callback();
    assert.equal(lastOutcome(outlets, "capture"), undefined);
    assert.equal(
        lastOutcome(outlets, "capture_rejected")[2],
        "producer_timeout"
    );
    assert.equal(timers.size, 0);
}

{
    const {context, outlets, timers} = makeContext({
        mode: "cleaned_ortf_residual"
    });
    requestClean(context, outlets);
    assert.equal(timers.size, 1);
    context.duration(-1);
    assert.equal(timers.size, 0);
    assert.equal(
        lastOutcome(outlets, "capture_rejected")[2],
        "invalid_duration"
    );

    const nextRequestId = requestClean(context, outlets);
    assert.ok(nextRequestId > 1);
    assert.equal(timers.size, 1);
}

for (const [name, factsOptions, expectedReason] of [
    [
        "reference failure",
        {referenceHealthy: 0},
        "reference_unavailable"
    ],
    [
        "processor failure",
        {processorOutputValid: 0},
        "processor_output_invalid"
    ],
    [
        "invalidated pre-roll",
        {validStart: 210},
        "window_outside_valid_pre_roll"
    ],
    [
        "returned tail in raw pre-roll",
        {inhibited: [{start: 199, end: 201}]},
        "pre_roll_contaminated"
    ]
]) {
    const {context, outlets} = makeContext({
        mode: "cleaned_ortf_residual"
    });
    const requestId = requestClean(context, outlets);
    const facts = selectedFacts({
        requestId,
        seconds: 2,
        ...factsOptions
    });
    context.cleanwindow(...facts);
    assert.equal(
        lastOutcome(outlets, "capture"),
        undefined,
        `${name} must not stop/export the ring`
    );
    assert.equal(
        lastOutcome(outlets, "capture_rejected")[2],
        expectedReason
    );
}

{
    const {context, outlets} = makeContext({
        mode: "cleaned_ortf_residual"
    });
    const requestId = requestClean(context, outlets);
    const facts = selectedFacts({requestId: requestId + 1, seconds: 2});
    context.cleanwindow(...facts);
    assert.equal(
        lastOutcome(outlets, "capture_rejected")[2],
        "invalid_window_facts"
    );
    assert.equal(lastOutcome(outlets, "capture"), undefined);
}

{
    const {context, outlets, buffers} = makeContext({
        mode: "cleaned_ortf_residual"
    });
    const rejectedRequestId = requestClean(context, outlets);
    context.cleanwindow(
        ...selectedFacts({
            requestId: rejectedRequestId,
            seconds: 2,
            validStart: 210
        })
    );
    assert.equal(
        lastOutcome(outlets, "capture_rejected")[2],
        "window_outside_valid_pre_roll"
    );

    const acceptedRequestId = requestClean(context, outlets);
    finishClean(
        context,
        acceptedRequestId,
        selectedFacts({requestId: acceptedRequestId, seconds: 2})
    );
    assert.equal(
        buffers.get("euterpe_capture_export").framecount(),
        20
    );
}

{
    const {context, outlets} = makeContext({
        mode: "cleaned_ortf_residual"
    });
    const firstRequestId = requestClean(context, outlets);
    finishClean(
        context,
        firstRequestId,
        selectedFacts({requestId: firstRequestId, seconds: 2})
    );
    context.written();

    context.recording(1);
    const secondRequestId = requestClean(context, outlets);
    const capturesBeforeStaleFacts = outlets.filter(
        (message) => message[1] === "capture"
    ).length;
    context.cleanwindow(
        ...selectedFacts({
            requestId: secondRequestId,
            seconds: 2
        })
    );
    assert.equal(
        lastOutcome(outlets, "capture_rejected")[2],
        "stale_window_facts"
    );
    assert.equal(
        outlets.filter((message) => message[1] === "capture").length,
        capturesBeforeStaleFacts
    );
}

{
    const {context, buffers, outlets} = makeContext({
        mode: "cleaned_ortf_residual",
        rate: 192_000
    });
    const requestId = requestClean(context, outlets, 9);
    const rate = 192_000;
    const capacity = rate * 12;
    const facts = selectedFacts({
        requestId,
        seconds: 9,
        rate,
        epoch: "dsp-192k",
        cue: capacity,
        delay: 0,
        origin: 0,
        latest: capacity,
        validStart: 0,
        validEnd: capacity
    });
    finishClean(context, requestId, facts, capacity);
    const exportBuffer = buffers.get("euterpe_capture_export");
    assert.equal(
        exportBuffer.framecount(),
        Math.floor((MAX_BYTES - HEADER_BUDGET) / FRAME_BYTES)
    );
    assert.ok(exportBuffer.framecount() / rate <= 9);
    assert.ok(
        exportBuffer.framecount() * FRAME_BYTES + HEADER_BUDGET
            <= MAX_BYTES
    );
    assert.equal(exportBuffer.sampleRate, rate);
    context.written();
    assert.ok(lastOutcome(outlets, "ack"));
}

{
    const {context, buffers, outlets} = makeContext({mode: null});
    context.duration(0.15);
    assert.ok(lastOutcome(outlets, "capture"));
    context.phase(0.5);
    context.recording(0);
    context.begin();
    assert.equal(
        buffers.get("euterpe_capture_export").framecount(),
        2
    );
    context.written();
    assert.equal(
        buffers.get("euterpe_capture_export").writePath,
        "/euterpe/tmp/dissolution/fragments/frag-1730000000000-1.wav"
    );
    assert.equal(lastOutcome(outlets, "ack")[3], 0.2);
}

console.log("Max cleaned capture writer harness passed");
