// The controller switches power behind the hardware. Lamps, piston motion
// and launching the stocked rockets are all ordinary Bedrock redstone updates.
import { system, world } from "@minecraft/server";
import { cues } from "./phoenix_cues.js";

const prefix = "ph25:site_";
const sites = new Map();
const timeline = new Map();
const areas = [[-32, 20, 31, 99], [-80, 100, 79, 132]];

function cue(tick, group, powered) {
    if (!timeline.has(tick)) timeline.set(tick, []);
    timeline.get(tick).push([group, powered]);
}

for (let i = 0; i < 17; i++) {
    const approach = i < 8 ? "path" + i : "stair" + (i - 8);
    cue(i * 3, approach, true);
    cue(247 + (16 - i) * 2, approach, false);
    cue(56 + i * 6, "wing" + i, true);
    cue(84 + i * 6, "wing" + i, false);
    cue(156 + i * 2, "wing" + i, true);
    cue(230 + (16 - i) * 3, "wing" + i, false);
}
cue(48, "heart", true);
cue(148, "eye", true);
cue(159, "shutters", false);
for (let i = 0; i < 4; i++) {
    cue(163 + i * 8, "rocket" + i, true);
    cue(169 + i * 8, "rocket" + i, false);
}
cue(239, "shutters", true);
cue(254, "eye", false);
cue(283, "heart", false);

function location(site, [x, y, z]) {
    const { origin, dx, dz } = site;
    return { x: origin.x + x * dz + z * dx, y: origin.y + y, z: origin.z - x * dx + z * dz };
}

function block(site, pos) {
    return world.getDimension("overworld").getBlock(location(site, pos));
}

function switchPower(site, group, powered) {
    const source = powered ? "minecraft:obsidian" : "minecraft:redstone_block";
    const target = powered ? "minecraft:redstone_block" : "minecraft:obsidian";
    for (const pos of cues[group]) {
        const socket = block(site, pos);
        if (!socket) throw new Error("Unloaded redstone socket");
        if (socket.typeId === source) socket.setType(target);
    }
}

function save(site) {
    const { origin, dx, dz, id, running, reset } = site;
    world.setDynamicProperty(site.key, JSON.stringify({ origin, dx, dz, id, running, reset }));
}

function controls(site) {
    const button = block(site, [2, 9, 26]);
    const lever = block(site, [-2, 9, 26]);
    if (button?.typeId !== "minecraft:stone_button" || lever?.typeId !== "minecraft:lever") return;
    return {
        once: button.permutation.getState("button_pressed_bit"),
        repeat: lever.permutation.getState("open_bit")
    };
}

function release(site) {
    const d = world.getDimension("overworld");
    for (let i = 0; i < areas.length; i++) {
        try {
            d.runCommand("tickingarea remove ph25_show_" + site.id + "_" + i);
        } catch { /* Missing after a partial preload or world restart. */ }
    }
    site.running = false;
    site.frame = undefined;
    site.cooldown = system.currentTick + 3;
    save(site);
}

function prepare(site) {
    const d = world.getDimension("overworld");
    site.running = true;
    save(site);
    const corner = (x, z) => {
        const p = location(site, [x, 0, z]);
        return [p.x, p.y, p.z].join(" ");
    };
    areas.forEach(([x, z, u, w], i) => {
        const command = "tickingarea add " + corner(x, z) + " " + corner(u, w)
            + " ph25_show_" + site.id + "_" + i + " true";
        if (!d.runCommand(command).successCount) throw new Error("Need two free ticking areas");
    });
    site.frame = -1;
}

function advance(site) {
    if (site.frame === undefined) {
        if (system.currentTick % 4 || system.currentTick < site.cooldown) return;
        let input;
        try { input = controls(site); } catch { return; } // Distant site.
        if (!input) return;
        // A button still down from the finale must be released before replay.
        if (!input.once) site.held = false;
        if (!(input.once && !site.held) && !input.repeat && !site.reset) return;
        prepare(site);
    }
    if (site.frame < 0) {
        if (--site.frame < -400) throw new Error("Show preload timed out");
        if (site.frame % 5) return;
        // Test a socket in every participating chunk before the first pulse.
        try {
            if (!site.probes.every(pos => block(site, pos))) return;
        } catch { return; }
        if (site.reset) {
            for (const group of Object.keys(cues)) switchPower(site, group, group === "shutters");
            site.reset = false;
            release(site);
            site.cooldown = system.currentTick + 10;
            return;
        }
        site.frame = 0;
    }
    for (const [group, power] of timeline.get(site.frame) ?? []) switchPower(site, group, power);
    if (++site.frame === 300) {
        const input = controls(site);
        site.held = input?.once;
        if (input?.repeat) site.frame = 0;
        else release(site);
    }
}

function remember(site) {
    const chunks = new Map();
    for (const pos of Object.values(cues).flat()) {
        const { x, z } = location(site, pos);
        chunks.set((x >> 4) + "," + (z >> 4), pos);
    }
    site.probes = [...chunks.values()];
    sites.set(site.key, site);
}

system.afterEvents.scriptEventReceive.subscribe(event => {
    if (event.id !== "ai_minecraft_builds:phoenix" || event.message !== "register") return;
    const marker = event.sourceEntity;
    if (!marker?.hasTag("ph25_origin")) return;
    const { x, y, z } = marker.location;
    const origin = { x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) };
    const dir = marker.getViewDirection();
    const key = prefix + [origin.x, origin.y, origin.z, Math.round(dir.x), Math.round(dir.z)].join("_");
    const previous = sites.get(key);
    if (previous?.running) release(previous);
    const site = { key, origin, dx: Math.round(dir.x), dz: Math.round(dir.z),
        id: previous?.id ?? sites.size, running: false };
    if (!controls(site)) return;
    switchPower(site, "shutters", true);
    remember(site);
    save(site);
    marker.dimension.runCommand("scoreboard players set ph25_registered ph25_install 1");
});

// A reload during a performance must close the shutters without firing a second volley.
system.run(() => {
    for (const key of world.getDynamicPropertyIds().filter(k => k.startsWith(prefix))) {
        const site = { key, ...JSON.parse(world.getDynamicProperty(key)) };
        remember(site);
        if (site.running) {
            site.reset = true;
            release(site);
            site.cooldown = system.currentTick + 10;
        }
    }
});

system.runInterval(() => {
    for (const site of sites.values()) {
        try {
            advance(site);
        } catch (error) {
            if (site.frame >= 0) site.reset = true;
            release(site);
            site.cooldown = system.currentTick + 200;
            console.warn("Phoenix Awakening stopped: " + error);
            world.getDimension("overworld").getPlayers({
                location: location(site, [0, 9, 26]), maxDistance: 24
            }).forEach(player => player.sendMessage("Phoenix Awakening stopped. Check two free ticking areas."));
        }
    }
}, 1);
