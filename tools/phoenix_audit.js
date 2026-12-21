// Appended only to the disposable test pack. Observe blocks and change physical controls.
let subject, run, shots, refill;
let flights = [];
world.afterEvents.entitySpawn.subscribe(e => {
    if (e.entity.typeId === "minecraft:fireworks_rocket") {
        shots++;
        flights.push({entity:e.entity, height:0});
    }
});
function input(button, state) {
    const b = block(subject, [button ? 2 : -2, 9, 26]);
    b.setPermutation(b.permutation.withState(button ? "button_pressed_bit" : "open_bit", state));
    if (button && state) system.runTimeout(() => input(true, false), 12);
}
function magazines() {
    return Object.keys(cues).filter(k => k.startsWith("rocket")).flatMap(k =>
        cues[k].map(([x,y,z]) => block(subject,[x,y+1,z]).getComponent("minecraft:inventory").container));
}
system.afterEvents.scriptEventReceive.subscribe(e => {
    if (e.id !== "test:ph25") return;
    subject = Array.from(sites.values()).at(-1);
    shots = 0;
    run = e.message;
    input(run !== "loop", true);
    console.warn("TEST START",run,subject.key);
});
system.runInterval(() => {
    if (!subject || !subject.frame) return;
    const frame = subject.frame;
    if (frame === 5) flights = [];
    for (const f of flights) {
        if (!f.done) {
            try { f.height = Math.max(f.height, Math.round(f.entity.location.y-subject.origin.y)); }
            catch { f.done = true; }
        }
    }
    if (frame === 5 && run === "empty") {
        refill = magazines().map(c => c.getItem(0));
        magazines().forEach(c => c.clearAll());
    }
    if (frame === 5 && run === "refill") magazines().forEach((c,i) => c.setItem(0,refill[i]));
    if (frame === 85) input(true,true);
    if (frame === 205 && run === "second") input(false,false);
    if (![10,75,165,208,295].includes(frame)) return;
    const count = key => cues[key].filter(([x,y,z]) =>
        block(subject,[x,y,z-1]).typeId === "minecraft:lit_redstone_lamp").length;
    const shutters = cues.shutters.filter(([x,y,z]) =>
        block(subject,[x<0 ? -1 : 0,y,z-1]).typeId !== "minecraft:air").length;
    const stock = magazines().map(c => c.getItem(0)?.amount ?? 0);
    const record = {run,frame,shutters,stock,shots,inner:count("wing0"),outer:count("wing16"),
        eye:count("eye"),heart:count("heart")};
    if (frame === 208 || frame === 295) {
        record.lit = Object.keys(cues).filter(k => k.startsWith("wing")).reduce((n,k) => n+count(k),0);
    }
    if (frame === 295) record.rocketTops = flights.map(f => f.height);
    console.warn("AUDIT " + JSON.stringify(record));
    if (frame === 295 && run === "loop") run = "second";
},1);
