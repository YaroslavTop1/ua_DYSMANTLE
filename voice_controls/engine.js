'use strict';

// Retail Steam build 1.4.1.8 on Windows x64. The host checks both image hashes.
const layout = {
    audioPlay: 0x2ee3b0, audioDelay: 0x2ee2c0,
    enginePlay: 0x6be20, engineDelay: 0x6be40,
    extension: 0x693f0, channelSound: 0x6b930, channelVolume: 0x6c540,
    stageUnmixedVolume: 0x5d052c, stageFlatVolume: 0x5d03ee, stageVolumeReturn: 0x5d05bb,
};
const replacements = [];
const playing = new Map();
let gain = 1;

function audioKey(name) {
    const path = name.toLowerCase().replace(/\\/g, '/');
    const match = /(?:^|\/)sfx\/([a-z0-9._/-]+)$/.exec(path);
    return match === null ? '' : 'sfx/' + match[1].replace(/\.ogg$/, '');
}

function asGain(value) {
    return Math.max(0, Math.min(1, Number.isFinite(value) ? value : 1));
}

function soundKey(sound) {
    if (sound.isNull()) return '';
    try {
        const name = sound.readPointer();
        return name.isNull() ? '' : audioKey(name.readUtf8String());
    } catch (_) {
        return '';
    }
}

function removeHooks() {
    if (removeStageVolume) {
        removeStageVolume();
        removeStageVolume = undefined;
    }
    while (replacements.length !== 0) Interceptor.revert(replacements.pop());
    Interceptor.flush();
    playing.clear();
}

function verifiedEntry(base, offset, expected) {
    const address = base.add(offset);
    const bytes = new Uint8Array(address.readByteArray(expected.length));
    if (expected.some((value, index) => bytes[index] !== value))
        throw new Error('Unexpected game instructions at offset 0x' + offset.toString(16));
    return address;
}

function installStageVolume(game, logic, speech, onVoice, onApplied) {
    const positionVolume = verifiedEntry(logic, layout.stageUnmixedVolume,
        [0xf3, 0x0f, 0x10, 0xb4, 0x24, 0xb8, 0, 0, 0]);
    const flatVolume = verifiedEntry(logic, layout.stageFlatVolume,
        [0xf3, 0x0f, 0x10, 0x0d, 0x1a, 0x9b, 0x16, 0]);
    const setter = verifiedEntry(game, layout.channelVolume, [0x40, 0x53, 0x48, 0x83, 0xec, 0x30]);
    const expectedCaller = logic.add(layout.stageVolumeReturn);
    const getSound = new NativeFunction(game.add(layout.channelSound), 'pointer', ['uint32']);
    const original = new NativeFunction(setter, 'void', ['uint32', 'float']);
    const pending = new Map();
    const listeners = [];
    function capture(address, readVolume) {
        listeners.push(Interceptor.attach(address, {
            onEnter() {
                const source = this.context.rbx.add(this.context.rdi);
                const id = source.add(0x10).readU32();
                const volume = readVolume(this.context, source);
                pending.set(this.threadId, {id, volume});
            },
        }));
    }
    try {
        // StageSoundTracking can use a distance calculation or a fixed
        // source level with its stage fade. Capture both before effects gain.
        capture(positionVolume, context => context.rsp.add(0xb8).readFloat());
        capture(flatVolume, (context, source) => source.add(0x14).readFloat() * context.r14.add(0x20).readFloat());
        Interceptor.replace(setter, new NativeCallback(function (id, volume) {
            if (this.returnAddress.equals(expectedCaller)) {
                const stage = pending.get(this.threadId);
                pending.delete(this.threadId);
                if (stage?.id === id && Number.isFinite(stage.volume)) {
                    const sound = getSound(id);
                    const key = soundKey(sound);
                    if (speech.has(key)) {
                        const base = asGain(stage.volume);
                        onVoice(id, sound, base);
                        if (onApplied) onApplied(key, base, volume, base * gain);
                        return original(id, base * gain);
                    }
                }
            }
            return original(id, volume);
        }, 'void', ['uint32', 'float']));
    } catch (error) {
        for (const listener of listeners) listener.detach();
        throw error;
    }
    return () => {
        for (const listener of listeners) listener.detach();
        Interceptor.revert(setter);
    };
}

let removeStageVolume;

rpc.exports = {
    ready() {
        return Process.findModuleByName('prog.dll') !== null;
    },
    start(assets, initial) {
        if (replacements.length !== 0) throw new Error('Already initialized');
        if (Process.platform !== 'windows' || Process.arch !== 'x64' || Process.mainModule.name.toLowerCase() !== 'dysmantle.exe')
            throw new Error('Expected the Windows x64 DYSMANTLE process');
        const game = Process.mainModule.base;
        const logic = Process.getModuleByName('prog.dll').base;
        const speech = new Set(assets.map(audioKey));
        if (speech.size !== 542 || speech.has('')) throw new Error('Invalid voice catalog');
        gain = asGain(initial);
        const playEntry = verifiedEntry(logic, layout.audioPlay, [0x40, 0x53, 0x48, 0x83, 0xec, 0x40]);
        const delayEntry = verifiedEntry(logic, layout.audioDelay, [0x40, 0x53, 0x48, 0x83, 0xec, 0x50]);
        const extensionEntry = verifiedEntry(game, layout.extension, [0x48, 0x89, 0x5c, 0x24, 0x18, 0x55]);
        const getSound = new NativeFunction(game.add(layout.channelSound), 'pointer', ['uint32']);
        const setVolume = new NativeFunction(game.add(layout.channelVolume), 'void', ['uint32', 'float']);
        const play = new NativeFunction(game.add(layout.enginePlay), 'uint32', ['pointer', 'float', 'float', 'float']);
        // The Windows C++ bool parameter is passed as one byte. Frida's native
        // call accepts a number for this argument, including when looping is off.
        const delayed = new NativeFunction(game.add(layout.engineDelay), 'uint32', ['pointer', 'float', 'float', 'float', 'uint8', 'float']);
        const reply = Memory.alloc(32);
        const ok = Memory.allocUtf8String('OK');

        function remember(id, sound, volume) {
            if (id > 1) {
                for (const [channel, item] of playing)
                    if (!getSound(channel).equals(item.sound)) playing.delete(channel);
                playing.set(id, {sound, volume});
            }
            return id;
        }

        function replace(address, result, parameters, handler) {
            const original = new NativeFunction(address, result, parameters);
            Interceptor.replace(address, new NativeCallback((...args) => handler(original, ...args), result, parameters));
            replacements.push(address);
        }

        try {
            removeStageVolume = installStageVolume(game, logic, speech,
                (id, sound, volume) => playing.set(id, {sound, volume}));
            replace(playEntry, 'uint32', ['pointer', 'pointer', 'float', 'float', 'float'],
                (original, manager, sound, volume, pan, pitch) => {
                    if (!speech.has(soundKey(sound))) return original(manager, sound, volume, pan, pitch);
                    const base = asGain(volume);
                    return remember(play(sound, base * gain, pan, pitch), sound, base);
                });
            replace(delayEntry, 'uint32', ['pointer', 'pointer', 'float', 'float', 'float', 'float', 'uint8'],
                (original, manager, sound, delay, volume, pan, pitch, auxiliary) => {
                    if (!speech.has(soundKey(sound))) return original(manager, sound, delay, volume, pan, pitch, auxiliary);
                    const base = asGain(volume);
                    return remember(delayed(sound, base * gain, pan, pitch, 0, delay), sound, base);
                });
            replace(extensionEntry, 'pointer', ['pointer', 'pointer'],
                (original, name, value) => {
                    const command = name.isNull() ? '' : name.readUtf8String();
                    if (command === 'DYSMANTLE_UA_GetVoiceGain') {
                        reply.writeUtf8String('gain:' + String(gain));
                        return reply;
                    }
                    if (command !== 'DYSMANTLE_UA_SetVoiceGain') return original(name, value);
                    if (value.isNull()) return ok;
                    const next = Number(value.readUtf8String());
                    if (!Number.isFinite(next) || next < 0 || next > 1 || next === gain) return ok;
                    gain = next;
                    for (const [channel, item] of playing) {
                        if (getSound(channel).equals(item.sound)) setVolume(channel, item.volume * gain);
                        else playing.delete(channel);
                    }
                    send({event: 'gain', value: gain});
                    return ok;
                });
            Interceptor.flush();
        } catch (error) {
            removeHooks();
            throw error;
        }
    },
    stop: removeHooks,
};
