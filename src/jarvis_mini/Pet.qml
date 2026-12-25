import QtQuick
import "Robot.js" as Robot

Canvas {
    id: pet
    objectName: "companion"
    required property var stateData
    required property bool playing
    required property bool held
    required property bool hovered
    required property point pointer
    required property string reminder
    required property real percent
    property real momentum: 0
    property bool roaming: false
    property bool demo: false
    property int demoIndex: 0
    readonly property var tour: ["wave", "curious", "pet", "walk", "drag", "land", "listen", "think", "speak", "search", "download", "water", "stretch", "focus", "dance", "sleep", "celebrate"]
    property string reaction: "wave"
    property string idleAction: ""
    readonly property bool motion: !!stateData.motion
    property string activity: {
        if (held)
            return "drag";
        if (stateData.recording)
            return "listen";
        if (stateData.active && !stateData.quiet) {
            if (/water/i.test(reminder))
                return "water";
            if (/focus complete/i.test(reminder))
                return "celebrate";
            if (/break|stretch|eye/i.test(reminder))
                return "stretch";
            return "reminder";
        }
        if (demo)
            return tour[demoIndex];
        if (reaction === "pet" || reaction === "land")
            return reaction;
        if (stateData.job === "Downloading")
            return "download";
        if (stateData.job === "Searching" || stateData.job === "Finding models")
            return "search";
        if (stateData.job)
            return "think";
        if (stateData.speaking)
            return "speak";
        if (stateData.sleeping && !hovered)
            return "sleep";
        if (reaction)
            return reaction;
        if (hovered)
            return "curious";
        if (stateData.focus)
            return "focus";
        if (roaming)
            return "walk";
        return idleAction || "idle";
    }
    property real clock: 0
    property real entered: 0
    property real previousTime: 0
    property real blinkAt: 1.25
    property real glanceAt: 0
    property real glance: 0
    property var joints: null
    property point nearby: Qt.point(0, 0)
    property real rub: 0
    property real lastTouch: 0
    property real lastX: 0
    property int trick: 0
    property bool blinking: false

    function react(name, ms) {
        reaction = name;
        resetReaction.interval = ms;
        resetReaction.restart();
    }
    function touch(x, y) {
        if (!motion || held || y > height * 0.58)
            return;
        let now = Date.now();
        rub = now - lastTouch > 420 ? 0 : rub + Math.abs(lastX - x);
        lastTouch = now;
        lastX = x;
        if (rub > width * 0.7) {
            react("pet", 1600);
            rub = 0;
        }
    }
    function toggleDemo() {
        demoIndex = 0;
        demo = !demo;
    }
    onActivityChanged: {
        entered = clock;
        requestPaint();
    }
    onMotionChanged: {
        if (!motion) {
            demo = false;
            idleAction = "";
        }
        joints = null;
        requestPaint();
    }
    onPercentChanged: if (!motion)
        requestPaint()
    onPlayingChanged: {
        previousTime = 0;
        if (playing)
            requestPaint();
    }
    onHeldChanged: if (!held && motion)
        react("land", 420)
    onHoveredChanged: {
        rub = 0;
        if (hovered)
            idleAction = "";
    }
    Timer {
        id: resetReaction
        interval: 2000
        running: true
        onTriggered: pet.reaction = ""
    }
    Timer {
        interval: 1650
        running: pet.demo && pet.playing
        repeat: true
        onTriggered: {
            if (pet.demoIndex + 1 >= pet.tour.length)
                pet.demo = false;
            else
                pet.demoIndex++;
        }
    }
    Timer {
        interval: 5200
        repeat: true
        running: pet.playing && pet.motion && pet.activity === "idle" && objectName === "companion"
        onTriggered: {
            let actions = ["stretch", "dance", "think", "fly", "curious", "wave"];
            pet.idleAction = actions[pet.trick++ % actions.length];
            clearTrick.restart();
            interval = 6500 + Math.floor(Math.random() * 7000);
        }
    }
    Timer {
        id: clearTrick
        interval: 1900
        onTriggered: pet.idleAction = ""
    }
    Timer {
        interval: 110
        repeat: true
        running: pet.playing && pet.motion && !pet.held && !pet.hovered && pet.activity !== "sleep"
        onTriggered: {
            if (typeof host.lookOffset === "function")
                pet.nearby = host.lookOffset();
        }
    }
    Timer {
        interval: pet.activity === "sleep" ? 120 : pet.activity === "idle" ? 65 : 33
        repeat: true
        running: pet.playing && pet.motion
        onTriggered: pet.requestPaint()
    }
    onPaint: {
        let c = getContext("2d");
        let now = Date.now();
        let dt = previousTime ? Math.max(0, Math.min(0.1, (now - previousTime) / 1000)) : 0.04;
        previousTime = now;
        if (motion)
            clock += dt;
        if (clock >= blinkAt + 0.145)
            blinkAt = clock + 2.2 + Math.random() * 3.1;
        if (clock >= glanceAt) {
            glanceAt = clock + 1.2 + Math.random() * 2;
            glance = Math.random() * 1.8 - 0.9;
        }
        let look = hovered ? Qt.point(pointer.x / width * 2 - 1, pointer.y / height * 2 - 1) : nearby;
        if (!hovered && !look.x && !look.y)
            look = Qt.point(glance, 0);
        if (!motion)
            look = Qt.point(0, 0);
        let time = motion ? clock : 0;
        let age = motion ? clock - entered : 0;
        let target = Robot.pose(activity, time, age, look, momentum);
        if (motion && activity === "idle") {
            target.tilt += look.x * 5;
            target.left += 0.1 * Math.sin(clock * 2);
            target.right += 0.09 * Math.cos(clock * 2);
            target.elbowR += 0.16 * Math.sin(clock * 2.2);
            target.lean = Math.sin(clock * 1.8) * 2.4;
        }
        joints = Robot.approach(motion ? joints : null, target, dt);
        blinking = motion && clock >= blinkAt;
        c.reset();
        c.clearRect(0, 0, canvasSize.width, canvasSize.height);
        c.scale(canvasSize.width / 200, canvasSize.height / 210);
        Robot.draw(c, joints, activity, time, age, blinking, demo ? 65 : percent);
    }
}
