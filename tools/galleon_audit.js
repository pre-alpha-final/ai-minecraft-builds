// Appended only to the extracted test pack. Use a stationary executor for
// input and simulate pilot presence. No entity is riding the honey in this test.
const actualAboard = aboard;
aboard = function(ship, rider, step) {
    return rider && (ship.testPilot === rider.id || actualAboard(ship, rider, step));
};

function log(message) { console.warn("BLIMP " + message); }
const notify = tell;
tell = function(rider, message) {
    log(message);
    notify(rider, message);
};

function press(ship, pilot, first = true) {
    const raised = ship.phase === "idle" && ship.testGuard;
    const step = block(ship, floor).typeId === honey ? 0 : 1;
    const target = raised ? block(ship, backstop) : block(ship, floor, step + 1);
    const event = { block: target, player: pilot, isFirstEvent: first };
    useHelm(event);
    if (!event.cancel) throw new Error("Unrecognized helm");
}

const route = checkRoute;
checkRoute = function(ship) {
    if (ship.waits > 0) {
        ship.waits--;
        throw unavailable;
    }
    route(ship);
};

function depositSnow(ship, point) {
    const b = block(ship, point);
    if (b.typeId !== air) throw new Error("Occupied snow fixture " + point);
    b.setType("minecraft:snow_layer");
    if (b.typeId !== "minecraft:snow_layer") throw new Error("Missing snow fixture");
}

const realMove = moveShell;
moveShell = function(ship) {
    if (ship.hold) throw unavailable;
    if (ship.interrupt) {
        ship.hold = true;
        ship.interrupt = false;
        // Hold one pending step after the piston reset with half the shell updated.
        for (const { p, after } of edits.slice(0, Math.floor(edits.length / 2))) block(ship, p).setType(after);
        log("PENDING");
        throw unavailable;
    }
    // Fresh snow after preflight, while the honey is already one step ahead.
    if (ship.snowing) depositSnow(ship, [0, 33, 26]);
    realMove(ship);
};

function inspect(ship, pilot, distance) {
    const p = position(ship, [0, 0, -distance]);
    if (JSON.stringify(p) !== ship.dock || ship.phase !== "idle" || ship.pilot) {
        throw new Error("Wrong stop " + JSON.stringify([ship.origin, ship.phase, ship.pilot, pilot?.location]));
    }
    verifyDock(ship);
    checkShell(ship);
    for (const z of [27, 28]) {
        for (let y = 2; y < 14; y++) if (block(ship, [0, y, z]).typeId !== air) throw new Error("Floor view");
        if (block(ship, [0, 15, z]).typeId !== (z === 27 ? honey : air)) throw new Error('Backstop');
        const location = position(ship, [0, 15, z]);
        location.x += .5;
        location.z += .5;
        if (actualAboard(ship, { dimension: ship.dimension, location }) !== (z === 28)) throw new Error("Boarding");
        if (block(ship, [0, 14, z]).typeId !== honey) throw new Error("Short deck");
    }
    if (block(ship, [0, 14, 27]).typeId !== honey ||
        block(ship, [0, 14, 26]).typeId !== "minecraft:piston" ||
        block(ship, [0, 3, 0]).typeId !== "minecraft:nether_brick") throw new Error("Bow or keel position");
    for (const y of [1, 42]) if (block(ship, [0, y, 33-distance]).typeId !== "minecraft:obsidian") throw new Error("Vertical overcut");
    for (const x of [-14, 14]) if (block(ship, [x, 20, 33-distance]).typeId !== "minecraft:obsidian") throw new Error("Overcut");
    log("PARK " + JSON.stringify([ship.dx, ship.dz, distance]));
}

function fly(ship, pilot, steps, done) {
    const dest = position(ship, [0, 0, steps - 1]);
    press(ship, pilot);
    let elapsed = 0, stopping = false;
    const pulses = [];
    const run = system.runInterval(() => {
        if (++elapsed > steps * 32 + 60) throw new Error("Timeout");
        if (ship.phase === "push" && pulses[pulses.length - 1] !== ship.activated) pulses.push(ship.activated);
        if (elapsed === 2) press(ship, pilot);
        if (elapsed === 4) press(ship, pilot, false);
        if (!stopping && ship.phase === "push" && system.currentTick - ship.activated === 4 && ship.origin.x === dest.x && ship.origin.z === dest.z) {
            press(ship, pilot);
            stopping = true;
        }
        if (elapsed > 4 && !ship.pilot) {
            system.clearRun(run);
            if (!stopping) throw new Error("Early stop " + JSON.stringify([ship.origin, ship.phase, pilot.location]));
            if (pulses.length !== steps) throw new Error("Wrong pulse count");
            if (steps > 3) {
                const ticks = pulses[steps - 1] - pulses[0];
                log("RATE " + JSON.stringify({ dx: ship.dx, dz: ship.dz, blocks: steps - 1, ticks }));
            }
            done();
        }
    }, 1);
}

system.afterEvents.scriptEventReceive.subscribe(e => {
    if (e.id !== "test:galleon") return;
    const [mode, tag, count] = e.message.split(" ");
    const distance = Number(count);
    const d = world.getDimension("overworld");
    const pilot = d.getEntities({ name: "driver" + tag })[0];
    const ship = [...fleet.values()].find(s =>
        s.origin.x === Math.floor(pilot.location.x) + (mode === "flight" ? 0 : distance * s.dx) &&
        s.origin.z === Math.floor(pilot.location.z) + (mode === "flight" ? 0 : distance * s.dz));
    if (!ship) throw new Error("No registered craft for " + tag);
    ship.testPilot = pilot.id;
    ship.dock = JSON.stringify(position(ship, [0, 0, mode === "flight" ? 0 : -distance]));
    const wall = "minecraft:obsidian";
    if (mode === "flight") {
        d.fillBlocks(new BlockVolume(position(ship, [-13, 2, 33]), position(ship, [13, 41, 46])), wall);
        for (const x of [-14, 14]) block(ship, [x, 20, 33]).setType(wall);
        for (const y of [1, 42]) block(ship, [0, y, 33]).setType(wall);
        inspect(ship, pilot, 0);
        const trim = block(ship, [0, 28, 32]);
        const original = trim.typeId;
        trim.setType(air);
        interact(ship, pilot);
        if (ship.pilot || block(ship, [0, 2, 33]).typeId !== wall) throw new Error("Hull fault");
        trim.setType(original);
        const gap = block(ship, [0, 36, 17]);
        gap.setType(wall);
        interact(ship, pilot);
        if (ship.pilot || gap.typeId !== wall) throw new Error("Solid obstruction ignored");
        gap.setType(air);
        depositSnow(ship, [0, 36, 17]);
        depositSnow(ship, [0, 16, 27]);
        ship.snowing = true;
        ship.waits = 2;
        fly(ship, pilot, 3, () => {
            inspect(ship, pilot, 3);
            system.runTimeout(() => {
                // Each cut precedes movement, so the tenth cleared layer is now nine past the nose.
                for (const x of [-13, 0, 13]) for (const y of [2, 20, 41]) {
                    if (block(ship, [x, y, 41]).typeId !== air || block(ship, [x, y, 42]).typeId !== wall) throw new Error("Cut ahead");
                }
                depositSnow(ship, [0, 33, 26]);
                ship.testGuard = true;
                fly(ship, pilot, distance - 3, () => {
                    inspect(ship, pilot, distance);
                    // Sweep the entire wake in small batches to check for debris.
                    let z = -32 - distance;
                    const scan = system.runInterval(() => {
                        for (let x = -13; x <= 13; x++) for (let y = 2; y <= 41; y++) {
                            if (block(ship, [x, y, z]).typeId !== air) throw new Error("Trail " + [x, y, z]);
                        }
                        if (++z === -32) {
                            system.clearRun(scan);
                            log("PASS " + tag);
                        }
                    }, 1);
                });
            }, 10);
        });
    } else if (mode === "jam") {
        interact(ship, pilot);
        block(ship, socket).setType(air);
        system.runTimeout(() => {
            if (ship.pilot || ship.phase !== "push") throw new Error("Missed jam");
            interact(ship, pilot);
            system.runTimeout(() => {
                if (ship.pilot || ship.phase !== "push") throw new Error("Restarted after jam");
                log("JAM LOCKED");
            }, 10);
        }, 12);
    } else if (mode === "interrupt") {
        ship.interrupt = true;
        press(ship, pilot);
    } else if (mode === "recover") {
        if (ship.pilot || ship.phase !== "settle") throw new Error("Unexpected reload phase " + ship.phase);
        verifyPiston(ship, 1, "Retracted");
        verifyHoney(ship, 1);
        press(ship, pilot);
        system.runTimeout(() => pilot.remove(), 3);
        system.runTimeout(() => {
            inspect(ship, undefined, distance + 2);
            log("RECOVERED");
        }, 42);
    }
});
