// Run the actual controller against a deterministic clock with simulated listeners.
// No client audio is produced. The BDS harness separately tests physical light blocks.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const read = name => readFileSync(new URL("../src/scripts/" + name, import.meta.url), "utf8");
const source = read("king_show.js").replaceAll("export const", "const") + "\n" +
    read("king.js").replace(/^import .*$/gm, "");
const props = new Map(), areas = new Set(), blocks = new Map(), heard = [];
const id = p => [p.x, p.y, p.z].join(",");
let available = 4;
const listener = {
    playSound(name, {pitch, volume}) {
        assert.match(name, /^note\./);
        assert.ok(pitch >= .5 && pitch <= 2 && volume > 0 && volume <= 1);
        heard.push([system.currentTick, name, pitch, volume]);
    },
    sendMessage() {}
};
const dimension = {
    getPlayers: () => [listener],
    getBlock: pos => blocks.get(id(pos)),
    runCommand(command) {
        const words = command.split(" ");
        if (words[1] === "add") {
            if (areas.size === available) return {successCount:0};
            areas.add(words.at(-2));
        } else if (words[1] === "remove") areas.delete(words.at(-1));
        return {successCount:1};
    }
};
let register, step, init;
const system = {
    currentTick: 0,
    afterEvents: { scriptEventReceive: { subscribe(fn) { register = fn; } } },
    run(fn) { init = fn; },
    runInterval(fn) { step = fn; }
};
const world = {
    getDimension: () => dimension,
    getDynamicPropertyIds: () => [...props.keys()],
    getDynamicProperty: key => props.get(key),
    setDynamicProperty: (key, value) => props.set(key, value)
};
function restart() {
    const api = vm.runInNewContext(source + "\n({position, cells, lever, sites, music, finale})",
        {system, world, console: {warn() {}}});
    init();
    return api;
}
function advance(ticks) {
    for (let i=0; i<ticks; i++) {
        system.currentTick++;
        step();
    }
}
function install(api, x, dx, dz) {
    const origin = {x, y:-60, z:512};
    const site = {origin, dx, dz};
    const input = {typeId:"minecraft:lever", permutation:{getState: () => input.on}};
    blocks.set(id(api.position(site, api.lever)), input);
    const lights = api.cells.map(cell => {
        const typeId = cell[3] === "light_block_15" ? "minecraft:air" : "minecraft:redstone_lamp";
        const b = {typeId, setType(m) { this.typeId = m; }};
        blocks.set(id(api.position(site, cell)), b);
        return () => b.typeId === "minecraft:" + cell[3];
    });
    register({id:"ai_minecraft_builds:king", message:"register", sourceEntity:{
        hasTag: () => true, location:origin, getViewDirection: () => ({x:dx,z:dz}), dimension
    }});
    return {input, lit:() => lights.filter(check => check()).length};
}
const api = restart();
const a = install(api, 0, 0, 1);
const b = install(api, 900, -1, 0);
available = 2;
a.input.on = true;
advance(80);
assert.equal(heard.length, 0);
assert.equal(areas.size, 0);
available = 4;
advance(200);
assert.ok(a.lit()>0 && b.lit()===0);
a.input.on = false;
advance(2700);
const first = heard[0][0];
const expected = Object.entries(api.music).flatMap(([tick, group]) =>
    group.map(([sound,midi,volume])=>[first+Number(tick),"note."+sound,volume]));
assert.deepEqual(heard.map(([tick,name,,volume])=>[tick,name,volume]),expected);
assert.equal(heard.at(-1)[0]-first, api.finale);
assert.equal(a.lit(),api.cells.length);
assert.equal(areas.size,0);
a.input.on = true;
advance(20);
assert.equal(heard.length,expected.length);
b.input.on = true;
advance(600);
assert.ok(b.lit()>0 && b.lit()<a.lit());
const cutoff = heard.length;
restart();
advance(80);
assert.equal(heard.length,cutoff);
assert.equal(b.lit(),api.cells.length);
assert.equal(areas.size,0);
restart();
advance(120);
assert.equal(heard.length,cutoff);
assert.ok([...props.values()].every(value=>JSON.parse(value).state==="done"));
console.log("Passed",expected.length,"sound calls, two sites, area exhaustion, retry and silent reload.");
