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
    const dock = { ...ship, origin: ship.dock };
    for (let i = 0; i <= 7; i++) for (let j = i === 7 ? 6 : 0; j <= 6 && j <= i; j++) {
        if (block(dock, [1, j, 11+i]).typeId !== "minecraft:spruce_planks") throw new Error("Stair moved");
    }
    for (const p of [[0, 5, 20], [2, 5, 20], [1, 5, 19], [1, 6, 19]]) {
        if (block(ship, p).typeId !== "minecraft:dark_oak_planks") throw new Error("Missing cockpit guard");
    }
    audit("PARK " + JSON.stringify([ship.dx, ship.dz, distance, pilot?.location]));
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
        inspect(ship, pilot, 0);
        const obstacle = block(ship, [0, 25, 9]);
        obstacle.setType("minecraft:obsidian");
        press(ship, pilot);
        system.runTimeout(() => {
            if (ship.pilot || ship.phase !== "idle" || obstacle.typeId !== "minecraft:obsidian") throw new Error("Blocked fin");
            obstacle.setType(air);
            system.runTimeout(() => {
                inspect(ship, pilot, 0);
                ship.delaySample = tag === "0";
                testFlight(ship, pilot, 3, () => {
                    inspect(ship, pilot, 3);
                    system.runTimeout(() => testFlight(ship, pilot, 47, () => {
                        inspect(ship, pilot, 50);
                        audit("PASS " + tag);
                    }), 10);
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
        press(ship, pilot);
        system.runTimeout(() => audit("INTERRUPT " + ship.phase), 8);
    } else if (mode === "recover") {
        // A server can run a few more ticks while processing the stop request.
        // In either case no pull may finish until the pilot presses again.
        if (ship.pilot || !["gap", "pull"].includes(ship.phase)) throw new Error("Unexpected reload phase " + ship.phase);
        verify(ship, 0, 1, ship.phase === "pull" ? "pull" : "");
        audit("RELOAD " + ship.phase);
        testFlight(ship, pilot, 2, () => {
            inspect(ship, pilot, 2);
            const missing = block(ship, [0, 25, 8]);
            const type = missing.typeId;
            missing.setType(air);
            press(ship, pilot);
            system.runTimeout(() => {
                if (ship.pilot || ship.phase !== "idle") throw new Error("Hull fault");
                missing.setType(type);
                press(ship, pilot);
                system.runTimeout(() => pilot.remove(), 5);
                system.runTimeout(() => {
                    inspect(ship, undefined, 3);
                    audit("RECOVERED");
                }, 45);
            }, 12);
        });
    }
});
