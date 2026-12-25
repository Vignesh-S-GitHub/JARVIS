import QtQuick
import "Robot.js" as Robot

Item {
    id: pet
    objectName: "companion"
    required property var stateData
    required property bool playing
    required property bool held
    required property bool hovered
    required property point pointer
    required property string reminder
    property real momentum: 0
    property bool roaming: false
    property bool returning: false
    property bool demo: false
    property bool single: false
    property int demoIndex: 0
    readonly property var tour: Robot.clips
    readonly property var labels: Robot.catalog
    property string reaction: "startup"
    property string idleAction: ""
    readonly property bool motion: !!stateData.motion
    property int direction: 0
    property string activity: {
        if (stateData.exiting)
            return "exit";
        if (held)
            return "drag";
        if (stateData.recording)
            return "listen";
        if (stateData.active && !stateData.quiet)
            return Robot.notice(reminder);
        if (demo)
            return tour[demoIndex][0];
        if (reaction === "pet" || reaction === "land")
            return reaction;
        if (stateData.job)
            return Robot.job(stateData);
        if (stateData.speaking)
            return "speak";
        if (stateData.sleeping && !hovered)
            return "sleep";
        if (reaction)
            return reaction;
        if (hovered)
            return "curious";
        if (stateData.quiet)
            return "quiet";
        if (stateData.focus)
            return "focus";
        if (roaming)
            return "walk";
        if (idleAction)
            return idleAction;
        if (direction)
            return direction < 0 ? "left" : "right";
        return "idle";
    }
    property real rub: 0
    property real lastTouch: 0
    property real lastX: 0
    property int trick: 0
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
            react("pet", 1900);
            rub = 0;
        }
    }
    function preview(index, one) {
        if (index < 0 || index >= tour.length)
            return;
        if (activity === tour[index][0])
            art.currentFrame = 0;
        single = one;
        demoIndex = index;
        demo = true;
        previewTime.restart();
    }
    function toggleDemo() {
        if (demo)
            demo = false;
        else
            preview(0, false);
    }
    function stopDemo() {
        demo = false;
        previewTime.stop();
    }
    onDemoChanged: if (!demo)
        previewTime.stop()
    onMotionChanged: if (!motion) {
        stopDemo();
        idleAction = "";
        direction = 0;
    }
    onHeldChanged: if (!held && motion)
        react("land", 960)
    onHoveredChanged: {
        rub = 0;
        if (hovered)
            idleAction = "";
    }
    Timer {
        id: resetReaction
        interval: 2450
        running: true
        onTriggered: pet.reaction = ""
    }
    Timer {
        id: previewTime
        interval: Math.ceil(1000 * pet.tour[pet.demoIndex][2] / 24)
        onTriggered: {
            if (!pet.demo)
                return;
            if (pet.single || pet.demoIndex + 1 >= pet.tour.length)
                pet.stopDemo();
            else
                pet.preview(pet.demoIndex + 1, false);
        }
    }
    Timer {
        interval: 4100
        repeat: true
        running: pet.playing && pet.motion && pet.objectName === "companion" && ["idle", "left", "right"].includes(pet.activity)
        onTriggered: {
            let actions = ["blink", "look", "stretch", "wave", "wait", "dance", "takeoff", "celebrate", "read", "curious"];
            pet.idleAction = actions[pet.trick++ % actions.length];
            clearTrick.interval = Math.floor(1000 * pet.tour.find(clip => clip[0] === pet.idleAction)[2] / 24);
            clearTrick.restart();
            interval = 5000 + Math.floor(Math.random() * 8000);
        }
    }
    Timer {
        id: clearTrick
        onTriggered: {
            if (pet.idleAction === "takeoff") {
                pet.idleAction = "fly";
                interval = 1950;
                restart();
            } else if (pet.idleAction === "fly") {
                pet.idleAction = "land";
                interval = 970;
                restart();
            } else
                pet.idleAction = "";
        }
    }
    Timer {
        interval: 160
        repeat: true
        running: pet.playing && pet.motion && pet.objectName === "companion" && !pet.held && !pet.hovered && !pet.demo && !pet.stateData.sleeping
        onTriggered: {
            let offset = host.lookOffset().x;
            if (Math.abs(offset) > .6)
                pet.direction = offset < 0 ? -1 : 1;
            else if (Math.abs(offset) < .32)
                pet.direction = 0;
        }
    }
    AnimatedImage {
        id: art
        objectName: "petFilm"
        anchors.centerIn: parent
        width: parent.width
        height: width
        source: "clips/" + pet.activity + ".webp"
        cache: false
        smooth: true
        playing: pet.playing && pet.motion
        mirror: pet.activity === "walk" ? pet.returning : pet.hovered && pet.activity === "curious" && pet.pointer.x < pet.width / 2
        rotation: pet.held && pet.motion ? pet.momentum * 6 : 0
        Behavior on rotation {
            NumberAnimation {
                duration: 125
            }
        }
    }
}
