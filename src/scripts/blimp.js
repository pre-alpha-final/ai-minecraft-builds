// All motion, including the pilot's floor, comes from ordinary Bedrock pistons.
import { BlockVolume, system, world } from "@minecraft/server";
import { rear, front } from "./blimp_parts.js";

const prefix = "blimp26:";
const fleet = new Map();
const air = "minecraft:air";
const power = "minecraft:redstone_block";
const helm = "minecraft:light_blue_stained_glass";
const nose = 39;
const push = rear.piston.map(([x, y, z]) => [x, y, z - 1]);
// The sticky pistons have already advanced one block when they receive power.
const pull = front.sticky_piston.map(([x, y, z]) => [x, y, z + 2]);
const aft = Object.entries(rear).map(([m, points]) => ["minecraft:" + m, points]);
const bow = Object.entries(front).map(([m, points]) => ["minecraft:" + m, points]);

// The entire sweep plus faces that could pick up an unrelated block. Compute
// separate empty-cell lists for rest and for the gap between the two strokes.
function clearance(gap) {
    const cells = new Map();
    const add = p => cells.set(p.join(), p);
    for (const [material, points] of [...aft, ...bow]) {
        for (const [x, y, z] of points) {
            for (const w of [z, z + 1]) {
                add([x, y, w]);
                if (material !== "minecraft:honey_block" && material !== "minecraft:slime") continue;
                add([x - 1, y, w]);
                add([x + 1, y, w]);
                add([x, y - 1, w]);
                add([x, y + 1, w]);
                add([x, y, w - 1]);
                add([x, y, w + 1]);
            }
        }
    }
    for (const p of [...push, ...pull]) add(p);
    for (const y of [5, 6, 7]) for (const z of [20, 21]) add([1, y, z]);
    for (const part of [aft, bow]) {
        for (const [, points] of part) {
            for (const [x, y, z] of points) cells.delete([x, y, z + (gap && part === bow ? 1 : 0)].join());
        }
    }
    return [...cells.values()];
}

const atRest = clearance(false);
const insideHull = atRest.filter(([, , z]) => z <= nose);
const pastNose = atRest.filter(([, , z]) => z > nose);
const between = clearance(true);
// A sticky head occupies the cell behind its advanced base until power drops.
const extended = new Set([...pull, ...front.sticky_piston].map(p => p.join()));
const beforeRelease = between.filter(p => !extended.has(p.join()));

function position(ship, [x, y, z], step = 0) {
    const { origin, dx, dz } = ship;
    return {
        x: origin.x + dz * x + dx * (z + step),
        y: origin.y + y,
        z: origin.z - dx * x + dz * (z + step)
    };
}

function block(ship, point, step) {
    const b = ship.dimension.getBlock(position(ship, point, step));
    if (!b) throw new Error("Part of the route is unloaded.");
    return b;
}

function checkEmpty(ship, points) {
    for (const p of points) {
        const b = block(ship, p);
        if (b.typeId !== air) {
            const { x, y, z } = b.location;
            throw new Error("Clear the route at " + [x, y, z].join(" ") + ".");
        }
    }
}

// Only clear on a verified, piloted departure. Both corners follow the
// settled hull, independent of the pilot's view. Require all chunks loaded.
function clearAhead(ship) {
    const from = position(ship, [-9, 0, nose + 1]);
    const to = position(ship, [10, 28, nose + 5]);
    ship.dimension.fillBlocks(new BlockVolume(from, to), air, {
        blockFilter: { excludeTypes: [air] },
        ignoreChunkBoundErrors: false
    });
}

function verify(ship, rearStep, frontStep, powered = "") {
    const forward = ship.dz === 1 ? 2 : ship.dz === -1 ? 3 : ship.dx === 1 ? 4 : 5;
    for (const part of [aft, bow]) {
        const isRear = part === aft;
        for (const [type, points] of part) {
            const piston = type === "minecraft:piston" || type === "minecraft:sticky_piston";
            for (const p of points) {
                const b = block(ship, p, isRear ? rearStep : frontStep);
                if (b.typeId !== type) throw new Error("Hull out of place at " + [b.x, b.y, b.z].join(" ") + ".");
                if (!piston) continue;
                const state = powered === (isRear ? "push" : "pull") ? "Expanded" : "Retracted";
                if (b.permutation.getState("facing_direction") !== (isRear ? forward : forward ^ 1) ||
                    b.getComponent("minecraft:piston")?.state !== state) {
                    throw new Error("Pistons out of sync. Check the engines.");
                }
            }
        }
    }
}

// Phase and origin together identify every active socket. Never restore a
// running flag. After a reload the pilot must authorize even a pending pull.
function save(ship, phase) {
    ship.phase = phase;
    const { origin, dx, dz } = ship;
    world.setDynamicProperty(ship.key, JSON.stringify({ origin, dx, dz, phase }));
}

function switchPower(ship, phase, on) {
    const plugs = phase === "push" ? push : pull;
    const sources = plugs.map(p => block(ship, p));
    if (!sources.every(b => b.typeId === (on ? air : power))) {
        throw new Error("Power points changed. Check the engines.");
    }
    if (on) save(ship, phase);
    for (const b of sources) b.setType(on ? power : air);
    if (!on) save(ship, phase === "push" ? "gap" : "settle");
    ship.next = system.currentTick + 6;
}

function aboard(ship, rider, step = 0) {
    if (!rider || rider.dimension.id !== ship.dimension.id) return false;
    const p = position(ship, [1, 5, 20], step);
    const { x, y, z } = rider.location;
    return Math.abs(x - p.x - 0.5) <= 0.79 && Math.abs(z - p.z - 0.5) <= 0.79 && Math.abs(y - p.y) < 0.55;
}

function tell(rider, message) {
    rider?.sendMessage?.("Blimp: " + message);
}

function park(ship, rider, message) {
    ship.pilot = undefined;
    ship.waitUntil = undefined;
    ship.stopping = false;
    tell(rider, message);
}

function advance(ship, rider) {
    switch (ship.phase) {
        case "push":
            verify(ship, 0, 1, "push");
            switchPower(ship, "push", false);
            return;
        case "gap":
            verify(ship, 0, 1);
            checkEmpty(ship, between);
            switchPower(ship, "pull", true);
            return;
        case "pull":
            verify(ship, 0, 1, "pull");
            checkEmpty(ship, beforeRelease);
            switchPower(ship, "pull", false);
            return;
        case "settle":
            verify(ship, 1, 1);
            ship.origin = position(ship, [0, 0, 1]);
            save(ship, "idle");
            break;
        case "idle":
            verify(ship, 0, 0);
            break;
        default:
            throw new Error("Unknown engine phase.");
    }
    // A pull can finish before the client reports the rider's new location.
    // Wait with the engine off on a miss. Never start another step without
    // a pilot on the settled floor, or latch a stop from one moving tick.
    if (ship.stopping) {
        park(ship, rider, "Parked. Use the helm to resume.");
        return;
    }
    if (!aboard(ship, rider)) {
        ship.waitUntil ??= system.currentTick + 10;
        if (!rider || system.currentTick >= ship.waitUntil) {
            park(ship, rider, "Pilot left the cockpit. Board and use the helm to resume.");
        }
        return;
    }
    ship.waitUntil = undefined;
    checkEmpty(ship, insideHull);
    clearAhead(ship);
    checkEmpty(ship, pastNose);
    switchPower(ship, "push", true);
}

function interact(ship, rider) {
    if (ship.pilot) {
        if (ship.pilot === rider.id && !ship.stopping) {
            ship.stopping = true;
            tell(rider, "Stopping after this step.");
        }
        return;
    }
    if (!aboard(ship, rider, ship.phase === "settle" ? 1 : 0)) {
        tell(rider, "Stand on the glass floor between the guards.");
        return;
    }
    ship.pilot = rider.id;
    ship.next = system.currentTick;
    tick(ship, rider);
    if (ship.pilot) tell(rider, "Under way. Use the helm to stop.");
}

function tick(ship, rider) {
    try {
        if (system.currentTick < ship.next) return;
        if (ship.waitUntil && !ship.stopping && rider && system.currentTick < ship.waitUntil && !aboard(ship, rider)) return;
        advance(ship, rider);
    } catch (error) {
        park(ship, rider, "Stopped. " + error.message + " Check the ship before using the helm again.");
    }
}

function useHelm(event) {
    const b = event.block;
    if (b.dimension.id !== "minecraft:overworld" || (b.typeId !== helm && b.typeId !== "minecraft:moving_block")) return;
    for (const ship of fleet.values()) {
        for (const step of ship.phase === "settle" ? [0, 1] : [0]) {
            const p = position(ship, [1, 5, 21], step);
            if (p.x !== b.x || p.y !== b.y || p.z !== b.z) continue;
            const rider = event.player;
            event.cancel = true;
            if (event.isFirstEvent && system.currentTick >= (ship.acceptPressAt ?? 0)) {
                ship.acceptPressAt = system.currentTick + 5;
                const id = rider.id;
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
    if (event.id !== "ai_minecraft_builds:blimp" || event.message !== "register") return;
    const builder = event.sourceEntity;
    if (!builder || builder.dimension.id !== "minecraft:overworld") return;
    const { x, y, z } = builder.location;
    const origin = { x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) };
    const dir = builder.getViewDirection();
    const dx = Math.round(dir.x), dz = Math.round(dir.z);
    const ship = { dimension: builder.dimension, origin, dx, dz };
    try {
        verify(ship, 0, 0);
        const here = position(ship, [1, 5, 21]);
        for (const old of fleet.values()) {
            const p = position(old, [1, 5, 21]);
            if (p.x === here.x && p.y === here.y && p.z === here.z) {
                if (old.pilot) throw new Error("A blimp is already flying here.");
                ship.key = old.key;
            }
        }
        ship.key ??= prefix + fleet.size;
        save(ship, "idle");
        fleet.set(ship.key, ship);
        tell(builder, "Fly over the left glass guard and land on the glass floor. Use the blue helm to fly or stop. Flight erases a 20 x 29 tunnel up to 5 blocks ahead!");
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
