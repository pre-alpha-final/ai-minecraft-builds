// One regular piston moves the honey. Only the piston and shell get repositioned.
import { BlockVolume, system, world } from "@minecraft/server";
import { backstop, deckLength, floor, shell } from "./galleon_parts.js";

const fleet = new Map();
const prefix = "galleon29:honey:";
const air = "minecraft:air";
const snowLayer = "minecraft:snow_layer";
const power = "minecraft:redstone_block";
const honey = "minecraft:honey_block";
const piston = [floor[0], floor[1], floor[2] - 1];
const socket = [floor[0], floor[1], floor[2] - 2];
const passenger = [floor[0], floor[1] + 1, floor[2] + 1];
const cutStart = [-13, 2, 33];
const cutEnd = [13, 41, 42];
const unavailable = new Error("Waiting for terrain.");

function position(ship, [x, y, z], step = 0) {
    const { origin, dx, dz } = ship;
    return {
        x: origin.x + dz * x + dx * (z + step),
        y: origin.y + y,
        z: origin.z - dx * x + dz * (z + step)
    };
}

function block(ship, point, step = 0) {
    const b = ship.dimension.getBlock(position(ship, point, step));
    if (!b) throw unavailable;
    return b;
}

function mismatch(b) {
    throw new Error("Check the ship at " + [b.x, b.y, b.z].join(" ") + ".");
}

// checkShell reads the exact present and next hull, including the distant fins.
// Only the clearing volume beyond the nose needs additional chunk probes.
function checkRoute(ship) {
    const a = position(ship, cutStart);
    const b = position(ship, cutEnd);
    const x0 = Math.min(a.x, b.x), z0 = Math.min(a.z, b.z);
    const x1 = Math.max(a.x, b.x), z1 = Math.max(a.z, b.z);
    for (let x = x0; x <= x1; x = (Math.floor(x / 16) + 1) * 16) {
        for (let z = z0; z <= z1; z = (Math.floor(z / 16) + 1) * 16) {
            if (!ship.dimension.getBlock({ x, y: ship.origin.y, z })) throw unavailable;
        }
    }
}

// Compute the one-block translation once. Each changed cell belongs to at most
// one edit, even where adjacent materials meet. No clone box includes the drive.
const skin = new Map();
const edits = [];
for (const [material, runs] of Object.entries(shell)) {
    for (const [x, y, start, end] of runs) {
        for (let z = start; z <= end; z++) {
            const p = [x, y, z];
            skin.set(p.join(), { p, type: "minecraft:" + material });
        }
    }
}
for (const { p, type } of skin.values()) {
    const [x, y, z] = p;
    const after = skin.get([x, y, z - 1].join())?.type ?? air;
    if (after !== type) edits.push({ p, before: type, after });
    const next = [x, y, z + 1];
    if (!skin.has(next.join())) edits.push({ p: next, before: air, after: type });
}

// Only remove deposited layers in spaces the drive or hull needs empty.
// Required ship blocks must still match exactly, even in a snowstorm.
function clearGap(b) {
    if (b.typeId === snowLayer) b.setType(air);
    if (b.typeId !== air) mismatch(b);
}

function checkShell(ship) {
    for (const { p, type } of skin.values()) {
        const b = block(ship, p);
        if (b.typeId !== type) mismatch(b);
    }
    for (const { p, before } of edits) {
        if (before !== air || p[2] >= cutStart[2]) continue;
        clearGap(block(ship, p));
    }
}

function moveShell(ship) {
    const changes = [];
    // A restart can leave some edits already complete. Validate the rest before
    // writing anything. This also catches an unexpected block in a moving gap.
    for (const { p, before, after } of edits) {
        const b = block(ship, p);
        if (b.typeId === after) continue;
        // Snow can land during the piston stroke or a paused shell update.
        if (b.typeId !== before && !(b.typeId === snowLayer && (before === air || after === air))) mismatch(b);
        changes.push([b, after]);
    }
    for (const [b, after] of changes) b.setType(after);
    for (const [b, after] of changes) {
        if (after === air) clearGap(b);
        else if (b.typeId !== after) mismatch(b);
    }
}

function checkClearance(ship) {
    // Check both positions of the honey for adhesion, collision and headroom.
    const [x, y, z] = floor;
    const points = [socket, [x, y, z + deckLength], [x, y, z + deckLength + 1]];
    for (let v = z; v <= z + deckLength; v++) {
        points.push([x - 1, y, v], [x + 1, y, v], [x, y - 1, v],
            [x, y + 2, v], [x, y + 3, v]);
        if (v !== z) points.push([x, y + 1, v]);
    }
    // The raised honey moves into the old passenger space.
    points.push([x, y + 1, z - 1]);
    for (const v of [z, z + 1]) {
        points.push([x - 1, y + 1, v], [x + 1, y + 1, v]);
    }
    for (const p of points) {
        clearGap(block(ship, p));
    }
}

function verifyPiston(ship, step, state) {
    const b = block(ship, piston, step);
    const direction = ship.dz === 1 ? 2 : ship.dz === -1 ? 3 : ship.dx === 1 ? 4 : 5;
    if (b.typeId !== "minecraft:piston" || b.permutation.getState("facing_direction") !== direction
        || b.getComponent("minecraft:piston")?.state !== state) mismatch(b);
    return b;
}

function verifyHoney(ship, step) {
    const guard = block(ship, backstop, step);
    if (guard.typeId !== honey) mismatch(guard);
    for (let i = 0; i < deckLength; i++) {
        const b = block(ship, floor, step + i);
        if (b.typeId !== honey) mismatch(b);
    }
}

function verifyDock(ship) {
    verifyPiston(ship, 0, "Retracted");
    verifyHoney(ship, 0);
    checkClearance(ship);
}

function save(ship, phase) {
    const { origin, dx, dz } = ship;
    world.setDynamicProperty(ship.key, JSON.stringify({ origin, dx, dz, phase }));
    ship.phase = phase;
}

function aboard(ship, rider, step = 0) {
    if (!rider || rider.dimension.id !== ship.dimension.id) return false;
    const { x, y, z } = rider.location;
    const p = position(ship, passenger, step);
    return Math.abs(x - p.x - .5) <= .79 && Math.abs(z - p.z - .5) <= .79 && Math.abs(y - p.y) < .55;
}

function tell(rider, message) {
    rider?.sendMessage?.("Galleon: " + message);
}

function park(ship, rider, message) {
    ship.pilot = undefined;
    ship.waitUntil = undefined;
    ship.stopping = false;
    ship.loadingSince = undefined;
    tell(rider, message);
}

function advance(ship, rider) {
    switch (ship.phase) {
        case "push": {
            // Check at tick five. Some redstone updates finish a tick later.
            const rear = block(ship, piston);
            if (ship.activated !== undefined && system.currentTick < ship.activated + 6 &&
                (rear.getComponent("minecraft:piston")?.state !== "Expanded" || block(ship, floor, deckLength).typeId !== honey)) return;
            const orientation = verifyPiston(ship, 0, "Expanded").permutation;
            verifyHoney(ship, 1);
            const source = block(ship, socket);
            const head = block(ship, floor);
            if (source.typeId !== power) mismatch(source);
            if (head.typeId !== "minecraft:piston_arm_collision") mismatch(head);

            // The honey has arrived. Replace the extended piston at its head
            // so the next native push can start one tick after the shell moves.
            source.setType(air);
            rear.setType(air);
            if (head.typeId === "minecraft:piston_arm_collision") head.setType(air);
            if (rear.typeId !== air) mismatch(rear);
            if (head.typeId !== air) mismatch(head);
            head.setPermutation(orientation);
            save(ship, "settle");
            // fall through
        }
        case "settle":
            // A reload can leave a partial shell at the old origin.
            verifyPiston(ship, 1, "Retracted");
            verifyHoney(ship, 1);
            moveShell(ship);
            ship.origin = position(ship, [0, 0, 1]);
            save(ship, "idle");
            if (!ship.stopping && rider) {
                ship.next = system.currentTick + 1;
                return;
            }
            break;
        case "idle":
            verifyDock(ship);
            break;
        default:
            throw new Error("Unknown movement phase.");
    }
    if (ship.stopping) return park(ship, rider, "Parked. Use the honey to resume.");
    // Bedrock can report a rider's old position briefly after the push.
    if (!aboard(ship, rider)) {
        ship.waitUntil ??= system.currentTick + 10;
        if (!rider || system.currentTick >= ship.waitUntil) park(ship, rider, "Pilot left the helm. Parked.");
        return;
    }
    ship.waitUntil = undefined;
    checkRoute(ship);
    checkShell(ship);
    ship.dimension.fillBlocks(new BlockVolume(position(ship, cutStart), position(ship, cutEnd)), air, {
        blockFilter: { excludeTypes: [air] }, ignoreChunkBoundErrors: false
    });
    save(ship, "push");
    block(ship, socket).setType(power);
    ship.activated = system.currentTick;
    ship.next = ship.activated + 5;
}

function tick(ship, rider) {
    if (system.currentTick < ship.next) return;
    try {
        advance(ship, rider);
        ship.loadingSince = undefined;
    } catch (error) {
        const loading = error === unavailable || /unloaded.*chunk|chunk.*unloaded/i.test(String(error));
        if (loading && rider && !ship.stopping) {
            ship.loadingSince ??= system.currentTick;
            if (system.currentTick - ship.loadingSince < 400) {
                ship.next = system.currentTick + 5;
                return;
            }
            park(ship, rider, "Part of the route is still unloaded. Increase simulation distance and use the honey again.");
            return;
        }
        park(ship, rider, "Stopped. " + error.message);
    }
}

function interact(ship, rider) {
    if (ship.pilot) {
        if (ship.pilot === rider.id && !ship.stopping) {
            ship.stopping = true;
            tell(rider, "Parking after this step.");
        }
        return;
    }
    if (!aboard(ship, rider, ship.phase === "idle" ? 0 : 1)) {
        tell(rider, "Stand on the front honey with the raised block behind you.");
        return;
    }
    ship.pilot = rider.id;
    ship.next = system.currentTick;
    tick(ship, rider);
    if (ship.pilot) tell(rider, "Cruising. Use the honey again to park.");
}

function useHelm(event) {
    let b = event.block;
    if (b.dimension.id !== "minecraft:overworld") return;
    if (b.typeId === snowLayer && b.y > -64) b = b.below();
    if (!b || (b.typeId !== honey && b.typeId !== "minecraft:moving_block")) return;
    for (const ship of fleet.values()) {
        const raised = b.y === ship.origin.y + backstop[1];
        const end = (raised ? 1 : deckLength) + (ship.phase === "idle" ? 0 : 1);
        for (let step = 0; step < end; step++) {
            const p = position(ship, raised ? backstop : floor, step);
            if (p.x !== b.x || p.y !== b.y || p.z !== b.z) continue;
            event.cancel = true;
            if (event.isFirstEvent && system.currentTick >= (ship.acceptPressAt ?? 0)) {
                ship.acceptPressAt = system.currentTick + 5;
                const id = event.player.id;
                system.run(() => {
                    const pilot = world.getEntity(id);
                    if (pilot) interact(ship, pilot);
                });
            }
            return;
        }
    }
}

world.beforeEvents.playerInteractWithBlock.subscribe(useHelm);

system.afterEvents.scriptEventReceive.subscribe(event => {
    if (event.id !== "ai_minecraft_builds:galleon" || event.message !== "register") return;
    const builder = event.sourceEntity;
    if (!builder || builder.dimension.id !== "minecraft:overworld") return;
    const { x, y, z } = builder.location;
    const dir = builder.getViewDirection();
    const origin = { x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) };
    const ship = { dimension: builder.dimension, origin, dx: Math.round(dir.x), dz: Math.round(dir.z) };
    try {
        verifyDock(ship);
        checkShell(ship);
        ship.key = prefix + fleet.size;
        for (const old of fleet.values()) {
            if (old.origin.x === origin.x && old.origin.y === origin.y && old.origin.z === origin.z) {
                if (old.pilot) throw new Error("Already in flight.");
                ship.key = old.key;
            }
        }
        save(ship, "idle");
        fleet.set(ship.key, ship);
        tell(builder, "Fly " + (floor[2] + 1) + " blocks forward and 16 up. Land on the front honey with the raised block behind you. Use the honey empty-handed to cruise or park. You may slip off! Flight erases a 27 x 40 tunnel up to 10 blocks ahead!");
    } catch (error) {
        tell(builder, "Registration failed. " + error.message);
    }
});

system.run(() => {
    for (const key of world.getDynamicPropertyIds().filter(k => k.startsWith(prefix))) {
        const state = JSON.parse(world.getDynamicProperty(key));
        fleet.set(key, { key, ...state, dimension: world.getDimension("overworld") });
    }
});

system.runInterval(() => {
    for (const ship of fleet.values()) {
        if (ship.pilot) tick(ship, world.getEntity(ship.pilot));
    }
}, 1);
