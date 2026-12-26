// Test-only instrumentation in a disposable Bedrock Dedicated Server instance.
let subject;
system.afterEvents.scriptEventReceive.subscribe(e => {
    if (e.id !== "test:mk30") return;
    subject = Array.from(sites.values()).at(-1);
    const input = block(subject, lever);
    input.setPermutation(input.permutation.withState("open_bit", true));
    console.warn("TEST START", subject.key);
});
system.runInterval(() => {
    if (!subject) return;
    if (subject.frame === 80) {
        const input = block(subject, lever);
        input.setPermutation(input.permutation.withState("open_bit", false));
    }
    const frame = subject.state === "done" ? finale + 28 : subject.frame;
    if ([1, 850, 2000, finale, finale + 1, finale + 28].includes(frame)) {
        const lit = cell => block(subject, cell).typeId === "minecraft:" + cell[3];
        console.warn("AUDIT " + JSON.stringify({
            frame, lit: cells.filter(lit).length, king: lights[finale].filter(lit).length
        }));
        // One uninterrupted performance, then exercise the persisted recovery
        // branch on the other headings without spending another six minutes.
        if (subject.dz !== 1 && frame === 1) {
            release(subject);
            const key = subject.key;
            subject = { key, ...JSON.parse(world.getDynamicProperty(key)) };
            remember(subject);
            release(subject);
        }
    }
    if (subject.state === "done") {
        const input = block(subject, lever);
        input.setPermutation(input.permutation.withState("open_bit", true));
        const finished = subject;
        subject = undefined;
        system.runTimeout(() => console.warn("FINISHED", finished.state, finished.frame === undefined), 12);
    }
}, 1);
