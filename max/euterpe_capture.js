// Max V8 companion for euterpe-listen.maxpat.
// Only the local duration arrives from /eu/capture. The output directory and
// filename are derived here from the saved patch's location and a local counter.

const PRE_ROLL_SECONDS = 12;
const MAX_CAPTURE_SECONDS = 9;
const MAX_FRAGMENT_BYTES = 4 * 1024 * 1024;
const WAV_HEADER_BUDGET = 1024;
const STEREO_INT24_FRAME_BYTES = 6;
const CLEANED_CAPTURE_LABEL = "cleaned";
const CLEANED_CAPTURE_SOURCE = "cleaned_ortf_residual";
const CLEAN_WINDOW_CONTRACT_VERSION = 1;
const MAX_INHIBIT_INTERVALS = 16;
const CLEAN_REQUEST_TIMEOUT_MS = 4500;

const staticCaptureMode = (() => {
    if (typeof jsarguments === "undefined" || jsarguments.length === 1) {
        return "legacy";
    }
    if (
        jsarguments.length === 2
        && jsarguments[1] === CLEANED_CAPTURE_SOURCE
    ) {
        return "cleaned";
    }
    return "invalid";
})();

const preroll = new Buffer("euterpe_capture_preroll");
const fragment = new Buffer("euterpe_capture_export");

let fragmentDirectory = null;
let requestedSeconds = null;
let ringPhase = null;
let previousRingPhase = null;
let hasWrapped = false;
let isRecording = false;
let dspSampleRate = null;
let nextFilenameCounter = 1;
let activeWrite = null;
let nextCleanRequestId = 1;
let pendingCleanRequest = null;
let pendingCleanTimer = null;
let acceptedCleanWindow = null;
let lastCleanProducerPosition = null;

function _clearPendingCleanRequest() {
    if (pendingCleanTimer !== null) {
        clearTimeout(pendingCleanTimer);
    }
    pendingCleanTimer = null;
    pendingCleanRequest = null;
}

function rejectCleanCapture(reason, resume) {
    _clearPendingCleanRequest();
    acceptedCleanWindow = null;
    requestedSeconds = null;
    if (resume) {
        outlet(0, "resume");
    }
    outlet(0, "capture_rejected", reason);
}

function duration(value) {
    const seconds = Number(value);
    if (!Number.isFinite(seconds) || seconds <= 0 || seconds > MAX_CAPTURE_SECONDS) {
        if (staticCaptureMode !== "legacy") {
            rejectCleanCapture("invalid_duration", false);
        }
        return;
    }
    if (
        activeWrite !== null
        || requestedSeconds !== null
        || pendingCleanRequest !== null
        || acceptedCleanWindow !== null
    ) {
        outlet(0, "busy");
        return;
    }
    if (staticCaptureMode === "invalid") {
        rejectCleanCapture("unconfigured", false);
        return;
    }
    if (staticCaptureMode === "cleaned") {
        const requestId = nextCleanRequestId;
        nextCleanRequestId = nextCleanRequestId >= 2147483647
            ? 1
            : nextCleanRequestId + 1;
        pendingCleanRequest = {requestId, seconds};
        try {
            pendingCleanTimer = setTimeout(() => {
                if (
                    pendingCleanRequest !== null
                    && pendingCleanRequest.requestId === requestId
                ) {
                    pendingCleanRequest = null;
                    pendingCleanTimer = null;
                    outlet(0, "capture_rejected", "producer_timeout");
                }
            }, CLEAN_REQUEST_TIMEOUT_MS);
        } catch (_error) {
            pendingCleanRequest = null;
            pendingCleanTimer = null;
            outlet(0, "capture_rejected", "request_timer_failed");
            return;
        }
        outlet(0, "cleaned_request", requestId, seconds);
        return;
    }
    requestedSeconds = seconds;
    outlet(0, "capture");
}

function _safeInteger(value, minimum) {
    return (
        typeof value === "number"
        && Number.isSafeInteger(value)
        && value >= minimum
    );
}

function _rejectPendingWindow(reason) {
    _clearPendingCleanRequest();
    outlet(0, "capture_rejected", reason);
}

function cleanwindow(...facts) {
    if (staticCaptureMode !== "cleaned") {
        outlet(
            0,
            "capture_rejected",
            staticCaptureMode === "invalid" ? "unconfigured" : "cleaned_mode_required"
        );
        return;
    }
    if (pendingCleanRequest === null) {
        acceptedCleanWindow = null;
        requestedSeconds = null;
        outlet(0, "capture_rejected", "no_pending_request");
        return;
    }
    if (facts.length < 20) {
        _rejectPendingWindow("invalid_window_facts");
        return;
    }

    const [
        contractVersion,
        requestId,
        epoch,
        generation,
        rawCueEndpointFrame,
        measuredDelayFrames,
        sampleRateHz,
        ringOriginFrame,
        latestFrameExclusive,
        validStartFrame,
        validEndFrameExclusive,
        referenceHealthy,
        processorOutputValid,
        selectedStartFrame,
        selectedEndFrameExclusive,
        selectedFrameCount,
        ringCapacityFrames,
        ringStartIndex,
        ringHeadIndex,
        inhibitCount,
        ...inhibited
    ] = facts;

    if (contractVersion !== CLEAN_WINDOW_CONTRACT_VERSION) {
        _rejectPendingWindow("window_contract_mismatch");
        return;
    }
    if (
        !_safeInteger(requestId, 1)
        || requestId !== pendingCleanRequest.requestId
        || typeof epoch !== "string"
        || !/^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/.test(epoch)
        || !_safeInteger(generation, 0)
        || !_safeInteger(rawCueEndpointFrame, 0)
        || !_safeInteger(measuredDelayFrames, 0)
        || !_safeInteger(sampleRateHz, 1)
        || !_safeInteger(ringOriginFrame, 0)
        || !_safeInteger(latestFrameExclusive, 1)
        || !_safeInteger(validStartFrame, 0)
        || !_safeInteger(validEndFrameExclusive, 1)
        || !_safeInteger(selectedStartFrame, 0)
        || !_safeInteger(selectedEndFrameExclusive, 1)
        || !_safeInteger(selectedFrameCount, 1)
        || !_safeInteger(ringCapacityFrames, 1)
        || !_safeInteger(ringStartIndex, 0)
        || !_safeInteger(ringHeadIndex, 0)
        || !_safeInteger(inhibitCount, 0)
        || inhibitCount > MAX_INHIBIT_INTERVALS
        || inhibited.length !== inhibitCount * 2
        || inhibited.some((value) => !_safeInteger(value, 0))
    ) {
        _rejectPendingWindow("invalid_window_facts");
        return;
    }
    if (referenceHealthy !== 1) {
        _rejectPendingWindow("reference_unavailable");
        return;
    }
    if (processorOutputValid !== 1) {
        _rejectPendingWindow("processor_output_invalid");
        return;
    }
    if (
        !Number.isInteger(dspSampleRate)
        || dspSampleRate <= 0
        || sampleRateHz !== dspSampleRate
    ) {
        _rejectPendingWindow("sample_rate_mismatch");
        return;
    }
    if (
        lastCleanProducerPosition !== null
        && (
            epoch !== lastCleanProducerPosition.epoch
            || generation < lastCleanProducerPosition.generation
            || latestFrameExclusive
                <= lastCleanProducerPosition.latestFrameExclusive
        )
    ) {
        _rejectPendingWindow("stale_window_facts");
        return;
    }
    let measuredRingFrames;
    let measuredRingLengthMs;
    try {
        measuredRingFrames = preroll.framecount();
        measuredRingLengthMs = preroll.length();
    } catch (_error) {
        _rejectPendingWindow("pre_roll_metadata_failed");
        return;
    }
    if (
        !Number.isSafeInteger(measuredRingFrames)
        || measuredRingFrames !== PRE_ROLL_SECONDS * sampleRateHz
        || ringCapacityFrames !== measuredRingFrames
        || !Number.isFinite(measuredRingLengthMs)
        || Math.abs(measuredRingLengthMs - PRE_ROLL_SECONDS * 1000) > 1
    ) {
        _rejectPendingWindow("pre_roll_capacity_mismatch");
        return;
    }

    const requestedFrames = Math.floor(
        pendingCleanRequest.seconds * sampleRateHz
    );
    const maxFramesByFileSize = Math.floor(
        (MAX_FRAGMENT_BYTES - WAV_HEADER_BUDGET) / STEREO_INT24_FRAME_BYTES
    );
    const expectedFrameCount = Math.min(
        requestedFrames,
        Math.floor(MAX_CAPTURE_SECONDS * sampleRateHz),
        maxFramesByFileSize
    );
    const expectedEndFrame = rawCueEndpointFrame + measuredDelayFrames;
    const expectedStartFrame = expectedEndFrame - expectedFrameCount;
    const rawWindowStart = rawCueEndpointFrame - expectedFrameCount;
    const expectedRingStartIndex = (
        (expectedStartFrame - ringOriginFrame) % ringCapacityFrames
        + ringCapacityFrames
    ) % ringCapacityFrames;
    const expectedRingHeadIndex = (
        (latestFrameExclusive - ringOriginFrame) % ringCapacityFrames
        + ringCapacityFrames
    ) % ringCapacityFrames;

    if (
        !Number.isSafeInteger(expectedEndFrame)
        || !Number.isSafeInteger(expectedStartFrame)
        || selectedFrameCount !== expectedFrameCount
        || selectedStartFrame !== expectedStartFrame
        || selectedEndFrameExclusive !== expectedEndFrame
        || expectedFrameCount <= 0
        || expectedFrameCount > MAX_CAPTURE_SECONDS * sampleRateHz
        || selectedFrameCount * STEREO_INT24_FRAME_BYTES + WAV_HEADER_BUDGET
            > MAX_FRAGMENT_BYTES
        || ringStartIndex !== expectedRingStartIndex
        || ringHeadIndex !== expectedRingHeadIndex
        || latestFrameExclusive < expectedEndFrame
        || latestFrameExclusive - expectedEndFrame >= ringCapacityFrames
        || expectedStartFrame < Math.max(
            ringOriginFrame,
            latestFrameExclusive - ringCapacityFrames
        )
        || rawWindowStart < ringOriginFrame
        || validEndFrameExclusive !== latestFrameExclusive
        || expectedStartFrame < validStartFrame
        || expectedEndFrame > validEndFrameExclusive
    ) {
        _rejectPendingWindow("window_outside_valid_pre_roll");
        return;
    }

    const rawWindowEnd = rawCueEndpointFrame;
    for (let index = 0; index < inhibitCount; index += 1) {
        const intervalStart = inhibited[index * 2];
        const intervalEnd = inhibited[index * 2 + 1];
        if (intervalEnd <= intervalStart) {
            _rejectPendingWindow("invalid_inhibit_interval");
            return;
        }
        if (
            (intervalStart <= rawCueEndpointFrame
                && rawCueEndpointFrame < intervalEnd)
            || (
                intervalStart < rawWindowEnd
                && rawWindowStart < intervalEnd
            )
        ) {
            _rejectPendingWindow(
                intervalStart <= rawCueEndpointFrame
                    && rawCueEndpointFrame < intervalEnd
                    ? "capture_inhibited"
                    : "pre_roll_contaminated"
            );
            return;
        }
    }

    if (pendingCleanTimer !== null) {
        clearTimeout(pendingCleanTimer);
    }
    pendingCleanTimer = null;
    lastCleanProducerPosition = {
        epoch,
        generation,
        latestFrameExclusive
    };
    acceptedCleanWindow = {
        epoch,
        generation,
        sampleRateHz,
        ringOriginFrame,
        latestFrameExclusive,
        ringCapacityFrames,
        ringStartIndex,
        ringHeadIndex,
        startFrame: selectedStartFrame,
        endFrameExclusive: selectedEndFrameExclusive,
        frameCount: selectedFrameCount,
        label: CLEANED_CAPTURE_LABEL,
        source: CLEANED_CAPTURE_SOURCE
    };
    requestedSeconds = pendingCleanRequest.seconds;
    pendingCleanRequest = null;
    outlet(0, "capture");
}

function phase(value) {
    if (!isRecording) {
        return;
    }
    const valueAsNumber = Number(value);
    if (!Number.isFinite(valueAsNumber) || valueAsNumber < 0 || valueAsNumber > 1) {
        ringPhase = null;
        return;
    }
    if (
        previousRingPhase !== null
        && previousRingPhase > 0.8
        && valueAsNumber < 0.2
    ) {
        hasWrapped = true;
    }
    ringPhase = valueAsNumber;
    previousRingPhase = valueAsNumber;
}

function recording(value) {
    isRecording = Number(value) !== 0;
}

function samplerate(value) {
    const sampleRate = Number(value);
    if (!Number.isInteger(sampleRate) || sampleRate <= 0) {
        dspSampleRate = null;
        ringPhase = null;
        previousRingPhase = null;
        hasWrapped = false;
        return;
    }
    if (dspSampleRate !== sampleRate) {
        ringPhase = null;
        previousRingPhase = null;
        hasWrapped = false;
        lastCleanProducerPosition = null;
    }
    dspSampleRate = sampleRate;
}

function patchdir(value) {
    const patchDirectory = String(value).replace(/\/+$/, "");
    const parentSeparator = patchDirectory.lastIndexOf("/");
    if (
        parentSeparator < 0
        || patchDirectory.slice(parentSeparator + 1) !== "max"
    ) {
        return;
    }
    const projectRoot = patchDirectory.slice(0, parentSeparator);
    if (!projectRoot) {
        return;
    }
    fragmentDirectory = `${projectRoot}/tmp/dissolution/fragments`;
}

function begin() {
    if (requestedSeconds === null) {
        return;
    }

    const seconds = requestedSeconds;
    requestedSeconds = null;
    try {
        const frameCount = preroll.framecount();
        const lengthMs = preroll.length();
        const sampleRate = dspSampleRate;
        if (
            !Number.isInteger(frameCount)
            || frameCount <= 0
            || !Number.isFinite(lengthMs)
            || Math.abs(lengthMs - PRE_ROLL_SECONDS * 1000) > 1
            || !Number.isInteger(sampleRate)
            || sampleRate <= 0
            || frameCount !== Math.round(PRE_ROLL_SECONDS * sampleRate)
            || ringPhase === null
            || fragmentDirectory === null
        ) {
            if (staticCaptureMode === "cleaned") {
                rejectCleanCapture("pre_roll_unavailable", true);
            } else {
                outlet(0, "resume");
            }
            return;
        }

        const maxFramesByFileSize = Math.floor(
            (MAX_FRAGMENT_BYTES - WAV_HEADER_BUDGET) / STEREO_INT24_FRAME_BYTES
        );
        const requestedFrames = staticCaptureMode === "cleaned"
            ? Math.floor(seconds * sampleRate)
            : Math.round(seconds * sampleRate);
        const frameLimit = Math.min(
            requestedFrames,
            Math.floor(MAX_CAPTURE_SECONDS * sampleRate),
            maxFramesByFileSize
        );
        let head = Math.floor(ringPhase * frameCount) % frameCount;
        let fragmentFrames;
        let start;
        if (staticCaptureMode === "cleaned") {
            const selected = acceptedCleanWindow;
            if (
                selected === null
                || selected.sampleRateHz !== sampleRate
                || selected.ringCapacityFrames !== frameCount
                || selected.frameCount !== frameLimit
                || selected.ringStartIndex < 0
                || selected.ringStartIndex >= frameCount
                || head !== selected.ringHeadIndex
            ) {
                rejectCleanCapture("ring_mapping_mismatch", true);
                return;
            }
            fragmentFrames = selected.frameCount;
            start = selected.ringStartIndex;
        } else {
            const availableFrames = hasWrapped ? frameCount : head;
            fragmentFrames = Math.min(availableFrames, frameLimit);
            start = (head - fragmentFrames + frameCount) % frameCount;
        }
        if (fragmentFrames <= 0) {
            if (staticCaptureMode === "cleaned") {
                rejectCleanCapture("empty_window", true);
            } else {
                outlet(0, "resume");
            }
            return;
        }

        const firstLength = Math.min(fragmentFrames, frameCount - start);
        const secondLength = fragmentFrames - firstLength;

        const samplesForChannel = (channel) => {
            const first = preroll.peek(channel, start, firstLength);
            if (secondLength === 0) {
                return first;
            }
            return first.concat(preroll.peek(channel, 0, secondLength));
        };
        const left = samplesForChannel(1);
        const right = samplesForChannel(2);

        fragment.setattr("sr", sampleRate);
        fragment.send("sizeinsamps", fragmentFrames, 2);
        if (fragment.framecount() !== fragmentFrames) {
            if (staticCaptureMode === "cleaned") {
                rejectCleanCapture("export_buffer_mismatch", true);
            } else {
                outlet(0, "resume");
            }
            return;
        }
        fragment.poke(1, 0, left);
        fragment.poke(2, 0, right);

        const filename = staticCaptureMode === "cleaned"
            ? `frag-${Date.now()}-cleaned-${nextFilenameCounter}.wav`
            : `frag-${Date.now()}-${nextFilenameCounter}.wav`;
        nextFilenameCounter += 1;
        const filePath = `${fragmentDirectory}/${filename}`;
        activeWrite = {
            filename,
            seconds: fragmentFrames / sampleRate,
            label: staticCaptureMode === "cleaned"
                ? CLEANED_CAPTURE_LABEL
                : null,
            source: staticCaptureMode === "cleaned"
                ? CLEANED_CAPTURE_SOURCE
                : null,
        };
        acceptedCleanWindow = null;

        // Resume the 12-second ring after its samples have been copied, before
        // the local WAV write completes.
        outlet(0, "resume");
        fragment.send("writewave", filePath);
    } catch (_error) {
        activeWrite = null;
        if (staticCaptureMode === "cleaned") {
            rejectCleanCapture("buffer_operation_failed", true);
        } else {
            outlet(0, "resume");
        }
    } finally {
        ringPhase = null;
    }
}

function written() {
    if (activeWrite === null) {
        return;
    }
    const completed = activeWrite;
    activeWrite = null;
    outlet(0, "ack", completed.filename, completed.seconds);
}

