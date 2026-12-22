// Appended only to the disposable copy. Use the actual helm listener and
// controller, substituting a named armor stand and a simulated Use event.
function audit(message) { console.warn("BLIMP " + message); }

// For the first stop/resume trial, delay the reported rider position for
// three ticks after the floor has moved. The real stand stays under physics.
const observedAboard = aboard;
aboard = function(ship, rider, step) {
    if (ship.delaySample && ship.pilot && ship.phase === "idle" && ship.origin.z !== ship.dock.z) {
        ship.sampleTick ??= system.currentTick;
        if (system.currentTick < ship.sampleTick + 3) return false;
        ship.delaySample = false;
        audit("LATE SAMPLE");
    }
    return observedAboard(ship, rider, step);
};

function press(ship, pilot, first = true) {
    const event = { block: block(ship, [1, 5, 21]), player: pilot, isFirstEvent: first };
    useHelm(event);
    if (!event.cancel) throw new Error("Unrecognized helm");
}

function inspect(ship, pilot, distance) {
    const expected = JSON.parse(ship.testOrigin);
    const p = position(ship, [0, 0, -distance]);
    if (JSON.stringify(p) !== ship.testOrigin || ship.phase !== "idle" || ship.pilot) {
        throw new Error("Incorrect stop: " + JSON.stringify([ship.origin, ship.phase, ship.pilot, pilot?.location]));
    }
    verify(ship, 0, 0);
    checkEmpty(ship, atRest);
    if (pilot && !aboard(ship, pilot)) throw new Error("Lost passenger");
    const start = { ...ship, origin: expected };
    for (let i = 0; i < distance; i++) {
        for (const point of [...push, ...pull]) {
            if (block(start, point, i).typeId === power) throw new Error("Left a power block");
        }
    }
    for (const p of [[1, 4, 20], [0, 5, 20], [2, 5, 20], [1, 5, 19], [1, 6, 19]]) {
        if (block(ship, p).typeId !== "minecraft:glass") throw new Error("Missing cockpit guard");
    }
    if (block(ship, [1, 5, 21]).typeId !== "minecraft:light_blue_stained_glass") throw new Error("Missing helm");
    audit("PARK " + JSON.stringify([ship.dx, ship.dz, distance, pilot?.location]));
}

const wall = "minecraft:obsidian";
const edges = [[-10, 0, 40], [11, 0, 40], [0, 29, 40], [0, 0, 39]];
function placeWalls(ship) {
    // After 50 steps the tail starts at 56. Inspect the entire passage behind it.
    ship.dimension.fillBlocks(new BlockVolume(position(ship, [-9, 0, 40]), position(ship, [10, 28, 55])), wall);
    for (const p of edges) block(ship, p).setType(wall);
}

function checkWall(ship, last, limit) {
    const dock = { ...ship, origin: ship.dock };
    for (const p of edges) {
        if (block(dock, p).typeId !== wall) throw new Error("Overcut " + p);
    }
    if (block(dock, [0, -1, 40]).typeId !== "minecraft:grass_block") throw new Error("Overcut below");
    for (let z = 40; z <= limit; z++) {
        const expected = z <= last ? air : wall;
        for (let x = -9; x <= 10; x++) for (let y = 0; y <= 28; y++) {
            if (block(dock, [x, y, z]).typeId !== expected) throw new Error("Tunnel boundary " + [x, y, z]);
        }
    }
}

function testFlight(ship, pilot, goal, done) {
    const start = position(ship, [0, 0, 0]);
    const destination = position(ship, [0, 0, goal - 1]);
    press(ship, pilot);
    let elapsed = 0, stopping = false;
    const run = system.runInterval(() => {
        if (++elapsed > goal * 30 + 40) {
            system.clearRun(run);
            throw new Error("Flight timeout");
        }
        if (goal === 3 && elapsed === 3) checkWall(ship, 44, 45);
        if (elapsed === 2) press(ship, pilot); // duplicated initial click
        if (elapsed === 4) press(ship, pilot, false);
        if (goal === 3 && elapsed === 5) {
            // A single bad location sample during the piston stroke must not
            // turn into a stop request. Leave the actual passenger untouched.
            tick(ship, { dimension: pilot.dimension, location: start });
            if (ship.stopping) throw new Error("Transient position stopped flight");
        }
        if (!stopping && ship.phase === "pull" && ship.origin.x === destination.x && ship.origin.z === destination.z) {
            press(ship, pilot);
            stopping = true;
        }
        if (elapsed > 4 && !ship.pilot) {
            system.clearRun(run);
            if (!stopping) throw new Error("Early stop: " + JSON.stringify([start, ship.origin, ship.phase, pilot.location]));
            done();
        }
    }, 1);
}

system.afterEvents.scriptEventReceive.subscribe(e => {
    if (e.id !== "test:blimp") return;
    const [mode, tag] = e.message.split(" ");
    const d = world.getDimension("overworld");
    const pilot = d.getEntities({ name: "passenger" + tag })[0];
    const ship = [...fleet.values()].find(s => aboard(s, pilot));
    if (!ship) throw new Error("No registered craft for " + tag);
    ship.testOrigin = JSON.stringify(ship.origin);
    ship.dock = mode === "recover" ? position(ship, [0, 0, -50]) : ship.origin;
    if (mode === "flight") {
        // The former stair and landing footprint must be empty before launch.
        for (let z = 11; z <= 19; z++) for (let y = z > 17 ? 6 : 0; y <= Math.min(6, z - 11); y++) {
            if (block(ship, [2, y, z]).typeId !== air) throw new Error("Unexpected dock block");
        }
        inspect(ship, pilot, 0);
        placeWalls(ship);
        const obstacle = block(ship, [0, 25, 9]);
        obstacle.setType("minecraft:obsidian");
        press(ship, pilot);
        system.runTimeout(() => {
            if (ship.pilot || ship.phase !== "idle" || obstacle.typeId !== "minecraft:obsidian") throw new Error("Blocked fin");
            checkWall(ship, 39, 40);
            obstacle.setType(air);
            system.runTimeout(() => {
                ship.delaySample = tag === "0";
                testFlight(ship, pilot, 3, () => {
                    inspect(ship, pilot, 3);
                    system.runTimeout(() => {
                        // Three pushes cleared through 46. A parked ship must leave 47 alone.
                        if (block(ship, [0, 0, 44]).typeId !== wall) throw new Error("Cleared while parked");
                        testFlight(ship, pilot, 47, () => {
                            inspect(ship, pilot, 50);
                            checkWall(ship, 55, 55);
                            audit("PASS " + tag);
                        });
                    }, 10);
                });
            }, 12);
        }, 8);
    } else if (mode === "jam") {
        // Suppress a single piston pulse in the same tick the controller starts.
        interact(ship, pilot);
        block(ship, push[0]).setType(air);
        system.runTimeout(() => {
            if (ship.pilot || ship.phase !== "push") throw new Error("Missed jam");
            const states = rear.piston.map(p => block(ship, p).getComponent("minecraft:piston").state);
            if (!states.includes("Expanded") || states[0] !== "Retracted") throw new Error("No split");
            press(ship, pilot);
            system.runTimeout(() => {
                if (ship.pilot || ship.phase !== "push") throw new Error("Restarted after jam");
                audit("JAM LOCKED");
            }, 10);
        }, 12);
    } else if (mode === "interrupt") {
        block(ship, [0, 0, 45]).setType(wall);
        press(ship, pilot);
        system.runTimeout(() => audit("INTERRUPT " + ship.phase), 8);
    } else if (mode === "recover") {
        // A server can run a few more ticks while processing the stop request.
        // In either case no pull may finish until the pilot presses again.
        if (ship.pilot || !["gap", "pull"].includes(ship.phase)) throw new Error("Unexpected reload phase " + ship.phase);
        verify(ship, 0, 1, ship.phase === "pull" ? "pull" : "");
        if (block(ship, [0, 0, 45]).typeId !== wall) throw new Error("Cleared on reload");
        audit("RELOAD " + ship.phase);
        testFlight(ship, pilot, 2, () => {
            inspect(ship, pilot, 2);
            const missing = block(ship, [0, 25, 8]);
            const type = missing.typeId;
            const nextCut = block(ship, [0, 0, 44]);
            const afterExit = block(ship, [0, 0, 45]);
            nextCut.setType(wall);
            afterExit.setType(wall);
            missing.setType(air);
            press(ship, pilot);
            system.runTimeout(() => {
                if (ship.pilot || ship.phase !== "idle") throw new Error("Hull fault");
                if (nextCut.typeId !== wall) throw new Error("Cleared with damaged hull");
                missing.setType(type);
                press(ship, pilot);
                system.runTimeout(() => pilot.remove(), 5);
                system.runTimeout(() => {
                    inspect(ship, undefined, 3);
                    if (nextCut.typeId !== air || afterExit.typeId !== wall) throw new Error("Pilot exit boundary");
                    audit("RECOVERED");
                }, 45);
            }, 12);
        });
    }
});
