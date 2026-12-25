import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Window

Window {
    id: buddy
    property var s: ({
            size: 96,
            top: true,
            motion: true,
            visible: false,
            tasks: [],
            counts: {},
            job: "",
            folder: "",
            voiceName: "",
            status: ""
        })
    property string page: "Wellness"
    property string alertText: ""
    property string feedback: ""
    Timer { id: feedbackTimeout; interval: 4500; onTriggered: buddy.feedback = "" }
    readonly property color cyan: "#4ae8f4"
    readonly property color panel: "#0c192d"
    readonly property color muted: "#abc1db"
    readonly property color edge: "#29415f"
    color: "transparent"
    width: Math.max(100, s.size)
    height: Math.ceil(s.size * 1.05)
    flags: Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus | (s.passthrough ? Qt.WindowTransparentForInput : 0) | (s.top ? Qt.WindowStaysOnTopHint : 0)
    visible: s.visible
    title: "JARVIS"
    onVisibleChanged: if (visible)
        locate()

    function restorePet() {
        if (!s.visible || !s.top)
            return;
        if (!visible || visibility === Window.Minimized)
            showNormal();
        raise();
        locate();
    }
    onVisibilityChanged: if (visibility === Window.Minimized && s.top)
        Qt.callLater(buddy.restorePet)
    function locate() {
        if (!drag.pressed && !stroll.running && s.x !== undefined) {
            x = s.x;
            y = s.y;
        }
    }
    function openPage(name) {
        page = name;
        dash.show();
        dash.raise();
        dash.requestActivate();
    }
    Connections {
        target: host
        function onUpdated(data) {
            let previous = buddy.s;
            buddy.s = data;
            if (previous.job === "Downloading" && !data.job && !data.use_api) modes.currentIndex = 0;
            if (data.modelName !== previous.modelName && installed.count)
                installed.currentIndex = Math.max(0, installed.find(data.modelName));
            if (previous.job && !data.job) {
                avatar.react(data.failed ? "oops" : "success", 1500);
            } else if (data.charging && previous.charging === false)
                avatar.react("charge", 2200);
            else if (data.low && previous.low === false)
                avatar.react("low", 2400);
            else if (data.highLoad && !previous.highLoad)
                avatar.react("hot", 1800);
            else if (data.countdown && !previous.countdown)
                avatar.react("timer", 2000);
            if (previous.sleeping && !data.sleeping)
                avatar.react("wake", 1900);
            if (!data.visible || !data.motion || !data.roam || data.locked)
                buddy.stopWalk();
            if (data.recording || data.job)
                buddy.feedback = "";
            buddy.locate();
        }
        function onCatalog(items) {
            available.model = items;
            available.currentIndex = items.length ? 0 : -1;
        }
        function onLibrary(items) {
            installed.model = ["Direct actions only"].concat(items);
            installed.currentIndex = Math.max(0, items.indexOf(s.modelName) + 1);
            modes.currentIndex = s.use_api ? 1 : 0;
            providers.currentIndex = s.provider === "Groq" ? 1 : 0;
            modelId.text = s.api_model || "";
            token.clear();
        }
        function onProgress(value) { transfer.value = value; }
        function onShowPage(name) {
            if (name === "Goodbye") {
                avatar.demo = false;
                avatar.react("exit", 1100);
            } else
                buddy.openPage(name);
        }
        function onNotice(title) {
            buddy.alertText = title;
        }
        function onReply(text) {
            buddy.feedback = text;
            feedbackTimeout.restart();
        }
    }
    Pet {
        id: avatar
        width: buddy.s.size
        anchors.horizontalCenter: parent.horizontalCenter
        height: width * 1.05
        stateData: buddy.s
        playing: buddy.visible
        held: drag.pressed && drag.moved
        hovered: drag.containsMouse
        pointer: Qt.point(drag.mouseX, drag.mouseY)
        reminder: buddy.alertText
        percent: 0
        roaming: stroll.running
    }
    property real walkOffset: 0
    onWalkOffsetChanged: if (!drag.pressed && s.x !== undefined)
        buddy.x = s.x + Math.round(walkOffset)
    Timer {
        running: buddy.visible && s.motion && !!s.roam && !s.locked && !drag.pressed && !avatar.demo
        interval: 6400
        repeat: true
        onTriggered: {
            if (!["idle","left","right"].includes(avatar.activity))
                return;
            let start = buddy.screen.virtualX;
            let edge = start + buddy.screen.width - buddy.width;
            let distance = Math.min(130, buddy.width * 1.2);
            let direction = buddy.x - start > edge - buddy.x ? -1 : 1;
            if (buddy.x + direction * distance >= start && buddy.x + direction * distance <= edge) {
                outward.to = direction * distance;
                stroll.start();
                interval = 18000;
            }
        }
    }
    SequentialAnimation {
        id: stroll
        NumberAnimation {
            id: outward
            target: buddy
            property: "walkOffset"
            duration: 1600
            easing.type: Easing.InOutSine
        }
        NumberAnimation {
            target: buddy
            property: "walkOffset"
            to: 0
            duration: 1600
            easing.type: Easing.InOutSine
        }
    }
    function stopWalk() {
        if (!stroll.running)
            return;
        stroll.stop();
        let here = buddy.x;
        walkOffset = 0;
        host.move(here, buddy.y);
    }
    Connections {
        target: avatar
        function onActivityChanged() {
            if (avatar.activity !== "walk")
                buddy.stopWalk();
        }
    }
    Window {
        id: feedbackWindow
        objectName: "actionBubble"
        transientParent: null
        flags: Qt.Tool | Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput
        color: "transparent"
        readonly property string message: s.recording ? (s.dictating ? "Dictating…" : s.editorLabel ? "Listening · " + s.editorLabel : "Listening…") : s.job ? s.job + "…" : buddy.feedback
        visible: !!message && buddy.visible && !bubble.visible
        width: Math.min(300, Math.max(100, label.implicitWidth + 32))
        height: label.implicitHeight + 30
        readonly property bool beside: buddy.y - height < buddy.screen.virtualY + 6
        x: Math.max(buddy.screen.virtualX + 6, Math.min(
               beside ? (buddy.x - width > buddy.screen.virtualX + 12 ? buddy.x - width - 6 : buddy.x + buddy.width + 6)
                      : buddy.x + (buddy.width - width) / 2,
               buddy.screen.virtualX + buddy.screen.width - width - 6))
        y: beside ? buddy.y : buddy.y - height - 2
        Rectangle {
            visible: !feedbackWindow.beside
            width: 13
            height: 13
            rotation: 45
            x: Math.max(16, Math.min(parent.width - 29, buddy.x + buddy.width / 2 - feedbackWindow.x - 6))
            y: parent.height - 15
            color: "#fffaf1"
        }
        Rectangle {
            width: parent.width
            height: parent.height - 8
            color: "#fffaf1"
            radius: 17
            Text {
                id: label
                anchors.centerIn: parent
                width: parent.width - 32
                horizontalAlignment: Text.AlignHCenter
                color: "#232031"
                font.pixelSize: 14
                font.weight: Font.DemiBold
                textFormat: Text.PlainText
                text: feedbackWindow.message
                wrapMode: Text.Wrap
                maximumLineCount: 6
                elide: Text.ElideRight
            }
        }
    }
    Timer {
        id: click
        interval: Qt.styleHints.mouseDoubleClickInterval
        onTriggered: host.action("Voice")
    }
    MouseArea {
        id: drag
        anchors.fill: avatar
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        property point start
        property bool moved: false
        onPressed: mouse => {
            buddy.stopWalk();
            if (mouse.button === Qt.LeftButton && s.motion)
                avatar.demo = false;
            moved = false;
            start = Qt.point(mouse.x, mouse.y);
            if (mouse.button === Qt.RightButton)
                host.action("menu");
            if (mouse.button === Qt.MiddleButton) {
                host.record();
            }
        }
        onPositionChanged: mouse => {
            if (!pressed)
                avatar.touch(mouse.x, mouse.y);
            if (pressed && !s.locked)
                avatar.momentum = Math.min(1, Math.max(-1, (mouse.x - start.x) / 12));
            if (!s.locked && pressedButtons & Qt.LeftButton && (moved || Math.abs(mouse.x - start.x) + Math.abs(mouse.y - start.y) > 5)) {
                moved = true;
                buddy.x += mouse.x - start.x;
                buddy.y += mouse.y - start.y;
            }
        }
        onReleased: mouse => {
            if (mouse.button === Qt.MiddleButton)
                host.stop_audio();
            if (mouse.button === Qt.LeftButton) {
                if (moved)
                    host.move(buddy.x, buddy.y);
                else {
                    avatar.react("wave", 1600);
                    click.restart();
                }
            }
        }
        onCanceled: host.stop_audio()
        onDoubleClicked: mouse => {
            if (mouse.button === Qt.LeftButton) {
                click.stop();
                moved = true;
                buddy.openPage("Wellness");
            }
        }
        onWheel: wheel => {
            if (wheel.modifiers & Qt.ControlModifier)
                host.change("size", Math.min(256, Math.max(48, s.size + (wheel.angleDelta.y > 0 ? 8 : -8))));
        }
    }
    component Txt: Text {
        font.family: "Segoe UI"
        font.pixelSize: 15
        color: "#f2f7ff"
        textFormat: Text.PlainText
    }
    component Btn: Button {
        id: b
        property bool primary: false
        implicitHeight: 38
        implicitWidth: Math.max(38, contentItem.implicitWidth + 26)
        opacity: enabled ? 1 : 0.5
        background: Rectangle {
            radius: 10
            color: b.down ? "#619cbe" : b.primary ? (b.hovered ? "#99f6ff" : cyan) : (b.hovered ? "#243d5c" : "#14253d")
            border.color: b.visualFocus ? "white" : b.primary ? cyan : edge
            border.width: b.visualFocus ? 2 : 1
        }
        contentItem: Txt {
            text: b.text
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            font.weight: 600
            color: b.primary ? "#061729" : "#e8f1ff"
            font.pixelSize: 14
        }
    }
    component Picker: ComboBox {
        id: pick
        Layout.fillWidth: true
        Layout.minimumWidth: 60
        implicitHeight: 44
        implicitWidth: 130
        font.family: "Segoe UI"
        font.pixelSize: 14
        palette.base: "#10253e"
        palette.text: "white"
        palette.buttonText: cyan
        indicator: Txt {
            text: "›"
            rotation: 90
            font.pixelSize: 20
            color: cyan
            x: pick.width - 26
            y: 6
        }
        palette.window: "#10253e"
        palette.windowText: "white"
        palette.highlight: "#24516a"
        palette.highlightedText: "white"
        contentItem: Txt {
            leftPadding: 8
            rightPadding: 24
            text: pick.displayText
            font.pixelSize: 14
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideMiddle
        }
        background: Rectangle {
            color: "#10253e"
            radius: 10
            border.color: pick.activeFocus ? cyan : edge
        }
        delegate: ItemDelegate {
            required property string modelData
            required property int index
            width: pick.width
            contentItem: Txt {
                text: modelData
                font.pixelSize: 14
                wrapMode: Text.Wrap
            }
            highlighted: pick.highlightedIndex === index
            background: Rectangle {
                color: parent.highlighted ? "#235575" : "#132b47"
            }
        }
    }
    component Field: TextField {
        id: f
        Layout.fillWidth: true
        implicitHeight: 44
        leftPadding: 14
        rightPadding: 10
        selectByMouse: true
        font.family: "Segoe UI"
        font.pixelSize: 15
        color: "white"
        placeholderTextColor: muted
        maximumLength: 2000
        background: Rectangle {
            radius: 10
            color: "#081426"
            border.color: f.activeFocus ? cyan : edge
        }
    }
    component Box: Rectangle {
        color: "#112239"
        radius: 14
        border.color: edge
        Layout.fillWidth: true
    }
    component Rule: Rectangle {
        Layout.fillWidth: true
        implicitHeight: 1
        color: edge
    }
    component Heading: Txt {
        font.pixelSize: 18
        font.weight: 600
    }
    component Hint: Txt {
        color: muted
        font.pixelSize: 13
        wrapMode: Text.Wrap
        Layout.fillWidth: true
    }
    component SwitchRow: RowLayout {
        property string label
        property string pref
        Layout.fillWidth: true
        Txt {
            text: parent.label
            Layout.fillWidth: true
        }
        Btn {
            primary: !!s[parent.pref]
            text: primary ? "On" : "Off"
            implicitWidth: 66
            onClicked: host.change(parent.pref, !s[parent.pref])
        }
    }
    Window {
        id: bubble
        transientParent: buddy
        flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
        width: 345
        height: info.implicitHeight + 36
        color: "transparent"
        visible: !!s.active && s.visible && !s.quiet
        x: Math.max(buddy.screen.virtualX + 6, Math.min(buddy.x + buddy.width / 2 - width / 2, buddy.screen.virtualX + buddy.screen.width - width - 6))
        y: buddy.y - height - 8 > buddy.screen.virtualY ? buddy.y - height - 8 : buddy.y + buddy.height
        Rectangle {
            anchors.fill: parent
            color: panel
            radius: 18
            border.color: "#7197b7"
        }
        ColumnLayout {
            id: info
            anchors.centerIn: parent
            width: parent.width - 36
            spacing: 12
            RowLayout {
                Heading {
                    text: alertText
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    maximumLineCount: 3
                    elide: Text.ElideRight
                }
                Btn {
                    text: "×"
                    onClicked: host.resolve("dismissed", 0)
                }
            }
            Hint {
                text: alertText.startsWith("Water") ? "Ready for a sip?" : "A little time for yourself."
            }
            RowLayout {
                Btn {
                    text: "Done"
                    primary: true
                    onClicked: {
                        host.resolve("done", 0);
                        avatar.react("celebrate", 1800);
                    }
                }
                Btn {
                    text: "Snooze 10 min"
                    onClicked: host.resolve("waiting", 10)
                }
                Btn {
                    text: "Skip"
                    onClicked: host.resolve("skipped", 0)
                }
            }
        }
    }
    Window {
        id: dash
        objectName: "dashboard"
        onVisibilityChanged: {
            if ((visibility === Window.Minimized || visibility === Window.Hidden) && buddy.s.visible && buddy.s.top)
                Qt.callLater(buddy.restorePet);
        }
        transientParent: null
        title: "JARVIS"
        width: Math.min(880, Screen.desktopAvailableWidth - 40)
        height: Math.min(630, Screen.desktopAvailableHeight - 60)
        minimumWidth: 710
        minimumHeight: 490
        color: panel
        onClosing: close => {
            close.accepted = false;
            hide();
        }
        Shortcut {
            sequence: "Escape"
            onActivated: {
                if (s.job)
                    host.action("stop");
                else
                    dash.close();
            }
        }
        RowLayout {
            anchors.fill: parent
            spacing: 0
            Rectangle {
                Layout.preferredWidth: 170
                Layout.fillHeight: true
                color: "#081426"
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 14
                    spacing: 8
                    Pet {
                        objectName: "sidebarPet"
                        Layout.preferredWidth: 88
                        Layout.preferredHeight: 92
                        Layout.alignment: Qt.AlignHCenter
                        stateData: buddy.s
                        playing: dash.visible && dash.visibility !== Window.Minimized
                        held: false
                        hovered: false
                        pointer: Qt.point(0, 0)
                        reminder: buddy.alertText
                        percent: 0
                        activity: avatar.activity
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: avatar.react("dance", 1900)
                        }
                    }
                    Heading {
                        text: "JARVIS"
                        Layout.alignment: Qt.AlignHCenter
                        Layout.bottomMargin: 14
                    }
                    Repeater {
                        model: ["Wellness", "Models", "Settings"]
                        Btn {
                            required property string modelData
                            Layout.fillWidth: true
                            primary: page === modelData
                            text: modelData === "Models" ? "Model Manager" : modelData
                            onClicked: host.action(modelData)
                        }
                    }
                    Item {
                        Layout.fillHeight: true
                    }
                    Hint {
                        text: "Battery   " + s.battery + "\n" + s.ram + " GB available"
                        lineHeight: 1.35
                    }
                    Btn {
                        text: "Quit JARVIS"
                        Layout.fillWidth: true
                        onClicked: host.action("quit")
                    }
                }
            }
            ColumnLayout {
                Layout.margins: 24
                spacing: 16
                RowLayout {
                    Txt {
                        text: page === "Models" ? "Model Manager" : page
                        font.pixelSize: 29
                        font.bold: true
                        Layout.fillWidth: true
                    }
                    Txt {
                        color: cyan
                        text: s.recording ? "● Listening" : s.job ? s.job + "…" : s.quiet ? "Paused" : s.focus ? "Focus  " + s.focus : s.use_api ? "●  API" : "●  Local"
                        font.pixelSize: 14
                    }
                    Btn {
                        visible: !!s.job
                        text: "Stop"
                        onClicked: host.action("stop")
                    }
                }
                Rule {}
                StackLayout {
                    currentIndex: ["Wellness", "Models", "Settings"].indexOf(page)
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    ScrollView {
                        id: well
                        clip: true
                        contentWidth: availableWidth
                        ColumnLayout {
                            width: well.availableWidth
                            spacing: 12
                            RowLayout {
                                TextField {
                                    id: input
                                    Layout.fillWidth: true
                                    placeholderText: "Run an action or set a reminder"
                                    placeholderTextColor: muted
                                    color: "white"
                                    padding: 10
                                    background: Rectangle { color: panel; border.color: input.activeFocus ? cyan : edge; radius: 10 }
                                    onAccepted: if (runAction.enabled) runAction.clicked()
                                }
                                Btn {
                                    id: runAction
                                    text: "Run"
                                    primary: true
                                    enabled: !!input.text.trim() && !s.job && !s.recording
                                    onClicked: {
                                        host.ask(input.text);
                                        input.clear();
                                    }
                                }
                            }
                            RowLayout {
                                Heading {
                                    text: "Today"
                                    Layout.fillWidth: true
                                }
                                Btn {
                                    text: s.quiet ? "Resume" : "Pause 1 hour"
                                    onClicked: host.action("pause")
                                }
                                Btn {
                                    text: "Preview"
                                    enabled: !s.quiet
                                    onClicked: host.action("test")
                                }
                            }
                            Box {
                                implicitHeight: 90
                                RowLayout {
                                    anchors.fill: parent
                                    anchors.margins: 15
                                    Repeater {
                                        model: ["Active time", "Breaks taken", "Water check-ins"]
                                        Column {
                                            required property string modelData
                                            required property int index
                                            Layout.fillWidth: true
                                            spacing: 6
                                            Txt {
                                                text: modelData
                                                color: muted
                                                font.pixelSize: 13
                                            }
                                            Heading {
                                                text: index === 0 ? Math.floor(s.seconds / 3600) + "h " + Math.floor(s.seconds / 60) % 60 + "m" : index === 1 ? s.counts.stretch || 0 : s.counts.water || 0
                                                font.pixelSize: 23
                                            }
                                        }
                                    }
                                }
                            }
                            Hint {
                                text: "Active time is estimated from keyboard and mouse inactivity. A 5-minute absence resets the break timer."
                            }
                            Heading {
                                text: "Reminders"
                            }
                            Repeater {
                                model: ["water", "stretch", "eyes"]
                                RowLayout {
                                    required property string modelData
                                    required property int index
                                    Txt {
                                        text: ["Water", "Take a break", "Eye rest"][index]
                                        Layout.fillWidth: true
                                    }
                                    Btn {
                                        text: "−"
                                        enabled: s[modelData] > 0
                                        onClicked: host.change(modelData, Math.max(0, s[modelData] - 5))
                                    }
                                    Txt {
                                        text: s[modelData] ? s[modelData] + " min" : "Off"
                                        horizontalAlignment: Text.AlignHCenter
                                        Layout.preferredWidth: 74
                                    }
                                    Btn {
                                        text: "+"
                                        enabled: s[modelData] < 240
                                        onClicked: host.change(modelData, s[modelData] + 5)
                                    }
                                }
                            }
                            Rule {}
                            RowLayout {
                                Heading {
                                    text: "Upcoming"
                                    Layout.fillWidth: true
                                }
                                Btn {
                                    text: "Add reminder"
                                    onClicked: {
                                        input.text = "Remind me to ";
                                        input.forceActiveFocus();
                                    }
                                }
                                Btn {
                                    primary: true
                                    text: s.focus || "Focus 25 min"
                                    enabled: !s.focus
                                    onClicked: host.action("focus")
                                }
                            }
                            Repeater {
                                model: s.tasks
                                RowLayout {
                                    required property var modelData
                                    Txt {
                                        text: modelData.title
                                        Layout.fillWidth: true
                                        elide: Text.ElideRight
                                    }
                                    Txt {
                                        text: modelData.clock
                                        color: muted
                                        font.pixelSize: 13
                                    }
                                    Btn {
                                        text: "Cancel"
                                        onClicked: host.cancel(modelData.id)
                                    }
                                }
                            }
                            Rule {}
                            Heading {
                                text: "Recent reminders"
                            }
                            Hint {
                                visible: !s.recent || !s.recent.length
                                text: "Completed, skipped and dismissed reminders appear here."
                            }
                            Repeater {
                                model: s.recent || []
                                RowLayout {
                                    required property var modelData
                                    Txt {
                                        text: modelData.label
                                        Layout.fillWidth: true
                                        elide: Text.ElideRight
                                    }
                                    Txt {
                                        text: modelData.state + "   " + modelData.stamp
                                        color: muted
                                        font.pixelSize: 13
                                    }
                                }
                            }
                        }
                    }
                    ScrollView {
                        id: models
                        clip: true
                        contentWidth: availableWidth
                        ColumnLayout {
                            width: models.availableWidth
                            spacing: 11
                            RowLayout {
                                id: modes
                                property int currentIndex: 0
                                Repeater {
                                    model: ["Local", "API"]
                                    Btn {
                                        required property string modelData
                                        required property int index
                                        Layout.fillWidth: true
                                        text: modelData
                                        primary: modes.currentIndex === index
                                        onClicked: { token.clear(); modes.currentIndex = index; }
                                    }
                                }
                            }
                            Hint {
                                text: "Active · " + (s.use_api ? s.provider + " / " + s.api_model + (s.apiReady ? "" : " · key required") : s.modelName || "Direct actions only")
                                textFormat: Text.PlainText
                            }
                            Rule {}
                            ColumnLayout {
                                visible: modes.currentIndex === 0
                                spacing: 10
                                Heading { text: "Local agent" }
                                RowLayout {
                                    Picker { id: installed }
                                    Btn {
                                        text: "Use local"
                                        enabled: !s.job && !s.recording
                                        onClicked: host.configure("Local", installed.currentIndex > 0 ? installed.currentText : "", "")
                                    }
                                }
                                Hint {
                                    text: s.cores + " CPU cores · " + s.totalRam + " GiB RAM · " + s.ram + " GiB available. For speed try " + s.suggestion + ". This is an estimate."
                                }
                                Heading { text: "Hugging Face" }
                                RowLayout {
                                    Field {
                                        id: repo
                                        text: s.suggestion || ""
                                        placeholderText: "owner/repository"
                                        onTextEdited: available.model = []
                                    }
                                    Btn {
                                        text: "Find files"
                                        enabled: !s.job && !s.recording && !!repo.text.trim()
                                        onClicked: host.lookup(repo.text)
                                    }
                                }
                                Picker { id: available }
                                RowLayout {
                                    Hint { text: "Downloads switch to Local after the checksum matches." }
                                    Btn {
                                        primary: true
                                        text: "Download"
                                        enabled: !s.job && !s.recording && available.currentIndex >= 0
                                        onClicked: host.download(repo.text, available.currentIndex)
                                    }
                                }
                                ProgressBar {
                                    id: transfer
                                    Layout.fillWidth: true
                                    visible: s.job === "Downloading"
                                    to: 100
                                }
                            }
                            ColumnLayout {
                                visible: modes.currentIndex === 1
                                spacing: 12
                                Heading { text: "External API" }
                                Picker { id: providers; model: ["OpenAI", "Groq"]; onActivated: { token.clear(); modelId.clear(); } }
                                Field { id: modelId; placeholderText: "Model ID from your provider" }
                                Field { id: token; echoMode: TextInput.Password; placeholderText: "API key for this session" }
                                Hint { text: "Only unfamiliar commands need a model. Review each request before sharing the text. No microphone audio or screenshots are sent. Provider charges may apply." }
                                Btn {
                                    text: "Use API"
                                    primary: true
                                    enabled: !s.job && !s.recording && !!modelId.text.trim() && !!token.text.trim()
                                    onClicked: { host.configure(providers.currentText, modelId.text, token.text); token.clear(); }
                                }
                            }
                            Hint { text: s.modelStatus || "Review every model suggestion before it runs."; color: cyan; textFormat: Text.PlainText }
                        }
                    }
                    ScrollView {
                        id: settings
                        clip: true
                        contentWidth: availableWidth
                        ColumnLayout {
                            width: settings.availableWidth
                            spacing: 14
                            Heading {
                                text: "Appearance"
                            }
                            RowLayout {
                                Txt {
                                    text: "Buddy size"
                                    Layout.fillWidth: true
                                }
                                Btn {
                                    text: "−"
                                    enabled: s.size > 48
                                    onClicked: host.change("size", Math.max(48, s.size - 16))
                                }
                                Txt {
                                    text: s.size + " px"
                                    Layout.preferredWidth: 68
                                    horizontalAlignment: Text.AlignHCenter
                                }
                                Btn {
                                    text: "+"
                                    enabled: s.size < 256
                                    onClicked: host.change("size", Math.min(256, s.size + 16))
                                }
                            }
                            SwitchRow {
                                label: "Always on top"
                                pref: "top"
                            }
                            SwitchRow {
                                label: "Pet animations"
                                pref: "motion"
                            }
                            RowLayout {
                                Picker {
                                    id: moveSelector
                                    objectName: "moveSelector"
                                    model: avatar.labels
                                    enabled: !!s.motion
                                    onActivated: index => avatar.preview(index, true)
                                }
                                Btn {
                                    text: "Replay"
                                    enabled: !!s.motion
                                    onClicked: avatar.preview(moveSelector.currentIndex, true)
                                }
                                Btn {
                                    text: avatar.demo ? "Stop" : "Play all"
                                    primary: true
                                    enabled: !!s.motion
                                    onClicked: avatar.toggleDemo()
                                }
                            }
                            Hint {
                                text: avatar.demo ? "Previewing  " + avatar.labels[avatar.demoIndex] : "40 moves and 6 extra reactions"
                            }
                            SwitchRow {
                                label: "Short walks when idle"
                                pref: "roam"
                                visible: s.roam !== undefined
                                enabled: !!s.motion && !s.locked
                            }
                            SwitchRow {
                                label: "Lock position"
                                pref: "locked"
                            }
                            SwitchRow {
                                label: s.top ? "Fullscreen hiding disabled while pinned" : "Hide in fullscreen"
                                enabled: !s.top
                                pref: "fullscreen"
                            }
                            Rule {}
                            Heading {
                                text: "Voice & privacy"
                            }
                            RowLayout {
                                Hint { text: s.voiceName || "Select a Whisper model for voice commands" }
                                Btn { text: "Choose Whisper"; onClicked: host.action("whisper") }
                            }
                            SwitchRow {
                                label: "Fast English commands"
                                pref: "fast_commands"
                            }
                            Hint { text: "Turn off for automatic language detection. Dictation always detects the language." }
                            SwitchRow {
                                label: "Voice mouse and keyboard control"
                                pref: "controls"
                            }
                            Hint {
                                text: "Use Ctrl+Alt+T to dictate text or Ctrl+Alt+F for commands. Press again to finish. Focus a VS Code or Notepad document. Try “where am I” or “write a Hello World program”. JARVIS checks editor focus locally. Input requires approval."
                            }
                            Hint {
                                text: s.folder || "Search scope · Documents, Downloads and Desktop"
                            }
                            RowLayout {
                                Btn {
                                    text: "Choose folder"
                                    enabled: !s.job
                                    onClicked: host.action("folder")
                                }
                                Btn {
                                    text: "Use defaults"
                                    enabled: !!s.folder && !s.job
                                    onClicked: host.action("forget")
                                }
                            }
                            Hint {
                                text: s.hotkeys ? "Ctrl + Alt +   " + s.hotkeys : "Global shortcuts unavailable"
                            }
                            Hint {
                                text: "Drag to move. Click to start or stop voice input. Double-click for Wellness. Right-click for quick actions."
                            }
                        }
                    }
                }
            }
        }
    }
}
