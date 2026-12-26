// The Mountain King. Notes and changes to the hall share one game clock.
import { system, world } from "@minecraft/server";
import { roots, music, lights, finale } from "./king_show.js";

const prefix = "mk30:site_";
const sites = new Map();
const lever = [0, 60, 121];
const cells = Object.values(lights).flat();
// Each rectangle is 96 by 80 blocks, at most 7 by 6 chunks including misalignment.
const areas = [[-96, 112], [0, 112], [-96, 192], [0, 192]];

function position({ origin, dx, dz }, [x, y, z]) {
    return { x: origin.x + x * dz + z * dx, y: origin.y + y, z: origin.z - x * dx + z * dz };
}

function block(site, pos) {
    return world.getDimension("overworld").getBlock(position(site, pos));
}

function remember(site) {
    const probes = new Map();
    for (const cell of cells) {
        const { x, z } = position(site, cell);
        probes.set((x >> 4) + "," + (z >> 4), cell);
    }
    site.probes = [...probes.values()];
    sites.set(site.key, site);
}

function save(site, state) {
    const { origin, dx, dz, id } = site;
    world.setDynamicProperty(site.key, JSON.stringify({ origin, dx, dz, id, state }));
    site.state = state;
}

function areaName(site, index) {
    return "mk30_show_" + site.id + "_" + index;
}

function release(site) {
    const dimension = world.getDimension("overworld");
    for (let i = 0; i < areas.length; i++) {
        try {
            dimension.runCommand("tickingarea remove " + areaName(site, i));
        } catch { /* Partial preload or an area already removed on shutdown. */ }
    }
    site.frame = undefined;
    site.cooldown = system.currentTick + 3;
}

function prepare(site) {
    const d = world.getDimension("overworld");
    const corner = (x, z) => {
        const p = position(site, [x, 0, z]);
        return [p.x, p.y, p.z].join(" ");
    };
    if (site.state === "ready") save(site, "loading");
    areas.forEach(([x, z], i) => {
        const command = "tickingarea add " + corner(x, z) + " " + corner(x + 95, z + 79)
            + " " + areaName(site, i) + " true";
        if (!d.runCommand(command).successCount) throw new Error("Four free ticking areas required");
    });
    site.frame = -1;
}

function audience(site) {
    return world.getDimension("overworld").getPlayers({ location: position(site, lever), maxDistance: 48 });
}

function sound(site, notes) {
    for (const player of audience(site)) {
        for (const [instrument, midi, volume] of notes) {
            const pitch = 2 ** ((midi - roots[instrument]) / 12);
            player.playSound("note." + instrument, { pitch, volume });
        }
    }
}

function illuminate(site, cell) {
    const b = block(site, cell);
    if (!b) throw new Error("Light outside loaded area");
    const expected = cell[3] === "light_block_15" ? "minecraft:air" : "minecraft:redstone_lamp";
    // A player may have built here since installation. Leave unrelated blocks alone.
    if (b.typeId === expected) b.setType("minecraft:" + cell[3]);
}

function advance(site) {
    if (site.state === "done") return;
    if (site.frame === undefined) {
        if (system.currentTick < site.cooldown) return;
        if (site.state === "ready") {
            let input;
            try { input = block(site, lever); } catch { return; }
            if (input?.typeId !== "minecraft:lever" || !input.permutation.getState("open_bit")) return;
        }
        prepare(site);
    }
    if (site.frame < 0) {
        if (--site.frame < -600) throw new Error("Hall preload timed out");
        if (site.frame % 5) return;
        try {
            if (!site.probes.every(pos => block(site, pos))) return;
        } catch { return; }
        // A persisted performance has spent its only play. Repair lights silently.
        if (site.state === "playing") site.frame = finale + 1;
        else {
            save(site, "playing");
            site.frame = 0;
        }
    }
    const now = site.frame++;
    if (now <= finale) {
        if (music[now]) sound(site, music[now]);
        for (const cell of lights[now] ?? []) illuminate(site, cell);
        return;
    }
    // Budget the final check (also the reload path) across multiple ticks.
    const first = (now - finale - 1) * 80;
    for (const cell of cells.slice(first, first + 80)) illuminate(site, cell);
    if (first + 80 >= cells.length) {
        release(site);
        save(site, "done");
    }
}

system.afterEvents.scriptEventReceive.subscribe(event => {
    if (event.id !== "ai_minecraft_builds:king" || event.message !== "register") return;
    const marker = event.sourceEntity;
    if (!marker?.hasTag("mk30_origin")) return;
    const { x, y, z } = marker.location;
    const origin = { x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) };
    const dir = marker.getViewDirection();
    const dx = Math.round(dir.x), dz = Math.round(dir.z);
    const key = prefix + [origin.x, origin.y, origin.z, dx, dz].join("_");
    const previous = sites.get(key);
    const site = { key, origin, dx, dz, id: previous?.id ?? sites.size };
    if (block(site, lever)?.typeId !== "minecraft:lever") return;
    if (previous?.frame !== undefined) release(previous);
    save(site, "ready");
    remember(site);
    marker.dimension.runCommand("scoreboard players set mk30_registered mk30_install 1");
});

system.run(() => {
    for (const key of world.getDynamicPropertyIds().filter(k => k.startsWith(prefix))) {
        const site = { key, ...JSON.parse(world.getDynamicProperty(key)) };
        remember(site);
        if (site.state === "playing" || site.state === "loading") release(site);
    }
});

system.runInterval(() => {
    for (const site of sites.values()) {
        try {
            advance(site);
        } catch (error) {
            release(site);
            site.cooldown = system.currentTick + 200;
            console.warn("Mountain King: " + error);
            for (const player of audience(site)) {
                player.sendMessage("The hall needs four free ticking areas. Retrying in ten seconds.");
            }
        }
    }
}, 1);
