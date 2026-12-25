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
            results: [],
            tags: [],
            counts: {},
            job: "",
            folder: "",
            modelName: "",
            voiceName: "",
            status: ""
        })
    readonly property string liveStatus: s.recording ? "Listening" : s.speaking ? "Speaking" : s.job === "Transcribing" ? "Hearing" : s.job ? "Thinking" : "Preparing"
    property string page: "Commands"
    property string alertText: ""
    property string responseBadge: ""
    Timer { id: feedbackTimeout; interval: 2300; onTriggered: buddy.responseBadge = "" }
    property string stream: ""
    property var matches: []
    readonly property color cyan: "#4ae8f4"
    readonly property color panel: "#0c192d"
    readonly property color muted: "#abc1db"
    readonly property color edge: "#29415f"
    color: "transparent"
    width: Math.max(100, s.size)
    height: Math.ceil(s.size * 1.05) + 36 + (badge.visible ? 20 : 0)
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
        if (page === "Commands")
            input.forceActiveFocus();
        if (page === "Files")
            query.forceActiveFocus();
    }
    function send() {
        if (!input.text.trim() || s.job || s.recording || s.live)
            return;
        let msg = input.text.trim();
        chats.append({
            mine: true,
            body: msg
        });
        input.clear();
        host.ask(msg);
    }
    Connections {
        target: host
        function onChoices(items) {
            files.model = items;
            files.currentIndex = items.length ? 0 : -1;
        }
        function onLibraryChanged(items) {
            library.model = items;
            library.currentIndex = items.length ? Math.max(0, items.indexOf(s.modelName)) : -1;
        }
        function onHubStatus(note) {
            feedback.text = note;
        }
        function onPercent(value) {
            progress.value = value;
        }

        function onUpdated(data) {
            if (data.modelName !== s.modelName && library.count > 0)
                library.currentIndex = Math.max(0, library.find(data.modelName));
            if (JSON.stringify(buddy.matches) !== JSON.stringify(data.results))
                buddy.matches = data.results;
            let previous = buddy.s;
            buddy.s = data;
            if (previous.job && !data.job) {
                let remote = ["Finding models", "Downloading", "Checking Ollama"].includes(previous.job);
                avatar.react(data.failed ? (remote ? "offline" : "oops") : "success", 1500);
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
            buddy.locate();
        }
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
            buddy.stream = "";
            buddy.responseBadge = text.length < 14 ? text : "See commands";
            feedbackTimeout.restart();
            avatar.react("speak", 1450);
            chats.append({
                mine: false,
                body: text
            });
        }
        function onPartial(text) {
            buddy.stream = text;
            chatView.positionViewAtEnd();
        }
        function onTranscript(text) {
            chats.append({mine: true, body: text});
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
        percent: progress.value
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
    Rectangle {
        id: dock
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.ceil(avatar.height)
        width: 100
        height: 34
        radius: 17
        color: "#f00b192f"
        border.color: "#496380"
        Row {
            anchors.centerIn: parent
            spacing: 2
            Repeater {
                model: ["Voice", "Dictate", "menu"]
                delegate: Rectangle {
                    id: tool
                    required property string modelData
                    required property int index
                    objectName: "dock" + modelData
                    readonly property bool active: buddy.s.live ? index === 0 : !!buddy.s.recording && (buddy.s.dictating ? index === 1 : index === 0)
                    width: 30
                    height: 28
                    radius: 14
                    color: active ? "#ff5a66" : hover.containsMouse ? "#27516e" : "transparent"
                    opacity: enabled ? 1 : .45
                    enabled: index === 2 || (buddy.s.live ? index === 0 : !buddy.s.job && (!buddy.s.recording || active))
                    Accessible.role: Accessible.Button
                    Accessible.name: active && buddy.s.live ? "End live conversation" : active ? "Stop recording" : ["Voice commands", "Dictate text", "Quick actions"][index]
                    Accessible.onPressAction: host.action(modelData)
                    Canvas {
                        anchors.centerIn: parent
                        width: 44
                        height: 44
                        scale: 0.5
                        property bool stopping: tool.active
                        onStoppingChanged: requestPaint()
                        onPaint: {
                            const c = getContext("2d");
                            c.reset();
                            c.clearRect(0,0,44,44);
                            c.scale(2,2);
                            c.lineWidth = 1.6;
                            c.lineCap = "round";
                            c.fillStyle = c.strokeStyle = stopping ? "#ffffff" : tool.index === 0 ? buddy.cyan : "#e2efff";
                            c.beginPath();
                            if (stopping) {
                                c.roundedRect(6,6,10,10,2,2);
                                c.fill();
                            } else if (tool.index === 0) {
                                c.roundedRect(8,2,6,11,3,3);
                                c.fill();
                                c.beginPath();
                                c.arc(11,10,6,0,Math.PI);
                                c.moveTo(11,16); c.lineTo(11,19);
                                c.moveTo(8,19); c.lineTo(14,19);
                                c.stroke();
                            } else if (tool.index === 1) {
                                c.roundedRect(2,5,18,12,2,2);
                                c.moveTo(8,14); c.lineTo(14,14);
                                c.stroke();
                                for(let x=5; x<=17; x+=3)
                                    for(let y=8; y<=11; y+=3)
                                        c.fillRect(x-.7,y-.7,1.4,1.4);
                            } else {
                                for(let x=5; x<=17; x+=6) {
                                    c.beginPath();
                                    c.arc(x,11,1.6,0,2*Math.PI);
                                    c.fill();
                                }
                            }
                        }
                    }
                    MouseArea {
                        id: hover
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        property bool held: false
                        onPressed: held = false
                        onPressAndHold: {
                            if (tool.index === 0 && !buddy.s.recording && !buddy.s.live) {
                                held = true;
                                host.action("Live");
                            }
                        }
                        onClicked: if (!held) host.action(tool.modelData)
                    }
                    ToolTip.visible: hover.containsMouse
                    ToolTip.delay: 400
                    ToolTip.text: active && buddy.s.live ? "End live conversation" : active ? "Stop recording" : ["Command · Hold for Live", "Dictate into the active app  ·  Ctrl+Alt+T", "Quick actions"][index]
                }
            }
        }
    }
    Rectangle {
        id: badge
        visible: !!(s.live || s.focus || s.job || s.recording || avatar.demo || buddy.responseBadge)
        anchors.horizontalCenter: parent.horizontalCenter
        y: avatar.height + 36
        color: panel
        radius: 9
        width: Math.min(parent.width, stateText.implicitWidth + 12)
        height: 18
        Txt {
            id: stateText
            anchors.centerIn: parent
            width: parent.width - 6
            horizontalAlignment: Text.AlignHCenter
            text: s.live ? "Live · " + buddy.liveStatus : s.recording ? (s.dictating ? "Dictating" : "Listening") : avatar.demo ? avatar.labels[avatar.demoIndex] : s.job === "Downloading" ? progress.value + "%" : s.job || buddy.responseBadge || s.focus || ""
            font.pixelSize: 11
            elide: Text.ElideRight
            color: cyan
        }
    }
    Timer {
        id: click
        interval: 260
        onTriggered: buddy.openPage("Commands")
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
            if (mouse.button === Qt.MiddleButton && !s.live) {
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
            if (mouse.button === Qt.MiddleButton && !s.live)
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
        onCanceled: if (!s.live) host.stop_audio()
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
    ListModel {
        id: chats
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
                        percent: progress.value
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
                        model: ["Commands", "Wellness", "Models", "Settings"]
                        Btn {
                            required property string modelData
                            Layout.fillWidth: true
                            primary: page === modelData
                            text: modelData
                            onClicked: buddy.openPage(modelData)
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
                        text: page === "Models" ? "Model manager" : page
                        font.pixelSize: 29
                        font.bold: true
                        Layout.fillWidth: true
                    }
                    Txt {
                        color: cyan
                        text: s.live ? "● Live · " + buddy.liveStatus : s.recording ? "● Listening" : s.job ? s.job + "…" : s.quiet ? "Paused" : s.focus ? "Focus  " + s.focus : "●  Local"
                        font.pixelSize: 14
                    }
                    Btn {
                        visible: !!s.job && !s.live
                        text: "Stop"
                        onClicked: host.action("stop")
                    }
                }
                Rule {}
                StackLayout {
                    currentIndex: ["Commands", "Wellness", "Models", "Settings"].indexOf(page)
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    ColumnLayout {
                        spacing: 12
                        RowLayout {
                            Hint {
                                text: s.modelName || "Essentials · built-in commands"
                                maximumLineCount: 1
                                elide: Text.ElideMiddle
                            }
                            Btn {
                                text: s.live ? "End Live" : "Live"
                                objectName: "liveToggle"
                                primary: true
                                enabled: !!s.live || (!s.job && !s.recording)
                                onClicked: host.action("Live")
                            }
                            Btn {
                                text: "Clear"
                                enabled: !s.job && !s.live
                                onClicked: {
                                    chats.clear();
                                    host.action("clear");
                                }
                            }
                        }
                        ListView {
                            id: chatView
                            model: chats
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            spacing: 12
                            clip: true
                            onCountChanged: Qt.callLater(positionViewAtEnd)
                            ScrollBar.vertical: ScrollBar {}
                            header: Column {
                                width: chatView.width
                                spacing: 10
                                visible: chats.count === 0
                                height: visible ? implicitHeight : 0
                                Heading {
                                    text: "Give a command"
                                }
                                Txt {
                                    text: "Press Ctrl+Alt+F to speak from any app. Press again to run."
                                    color: muted
                                    width: parent.width
                                    wrapMode: Text.Wrap
                                }
                                Repeater {
                                    model: ["Remind me to stretch in 20 minutes", "Find project brief", "Start focus", "Status"]
                                    Btn {
                                        required property string modelData
                                        text: modelData
                                        onClicked: {
                                            input.text = text;
                                            input.forceActiveFocus();
                                        }
                                    }
                                }
                            }
                            delegate: Item {
                                required property bool mine
                                required property string body
                                width: chatView.width - 14
                                height: msg.implicitHeight + 24
                                Rectangle {
                                    width: Math.min(parent.width * 0.87, msg.implicitWidth + 32)
                                    height: parent.height
                                    x: mine ? parent.width - width : 0
                                    radius: 14
                                    color: mine ? "#1a547e" : "#192d47"
                                    TextEdit {
                                        id: msg
                                        text: body
                                        width: parent.width - 32
                                        anchors.centerIn: parent
                                        readOnly: true
                                        selectByMouse: true
                                        wrapMode: TextEdit.Wrap
                                        textFormat: TextEdit.PlainText
                                        color: "white"
                                        font.family: "Segoe UI"
                                        font.pixelSize: 15
                                    }
                                }
                            }
                            footer: Txt {
                                width: chatView.width - 14
                                wrapMode: Text.Wrap
                                text: buddy.stream
                            }
                        }
                        ListView {
                            visible: buddy.matches.length > 0 && chats.count > 0
                            Layout.fillWidth: true
                            Layout.preferredHeight: visible ? 104 : 0
                            clip: true
                            model: buddy.matches
                            ScrollBar.vertical: ScrollBar {}
                            delegate: RowLayout {
                                required property var modelData
                                required property int index
                                width: ListView.view.width - 14
                                Hint {
                                    text: (index+1) + ".  " + modelData.name + "   ·   " + modelData.folderName
                                    maximumLineCount: 1
                                    elide: Text.ElideMiddle
                                }
                                Btn { text: "Folder"; onClicked: host.open_result(index,true) }
                                Btn { text: "Open"; onClicked: host.open_result(index,false) }
                            }
                        }
                        RowLayout {
                            Field {
                                id: input
                                placeholderText: "Enter a command"
                                onAccepted: buddy.send()
                            }
                            Btn {
                                text: s.recording ? "Listening" : "Hold mic"
                                enabled: !s.job && !s.live
                                onPressed: host.record()
                                onReleased: host.stop_audio()
                                onCanceled: if (!s.live) host.stop_audio()
                            }
                            Btn {
                                text: "Run"
                                primary: true
                                enabled: !s.job && !s.recording && !s.live
                                onClicked: buddy.send()
                            }
                        }
                        Hint {
                            text: s.live ? "Kokoro · Pause to send. Say “stop listening” or press Ctrl+Alt+L to end." : "Live · Ctrl+Alt+L for conversation. Hold mic for a single command."
                        }
                    }
                    ScrollView {
                        id: well
                        clip: true
                        contentWidth: availableWidth
                        ColumnLayout {
                            width: well.availableWidth
                            spacing: 12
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
                                        buddy.openPage("Commands");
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
                            spacing: 16
                            Heading {
                                text: "Hugging Face"
                            }
                            Hint {
                                text: "Choose a public repository or enter its owner/name. Only download models you trust."
                            }
                            RowLayout {
                                Picker {
                                    id: presets
                                    objectName: "presets"
                                    model: ["Qwen3 4B", "Qwen3 1.7B", "Custom ID"]
                                    Layout.preferredWidth: 140
                                    Layout.fillWidth: false
                                    enabled: !s.job
                                    onActivated: index => {
                                        repo.text = ["Qwen/Qwen3-4B-GGUF", "Qwen/Qwen3-1.7B-GGUF", ""][index];
                                        repo.forceActiveFocus();
                                    }
                                }
                                Field {
                                    id: repo
                                    objectName: "hubRepo"
                                    text: "Qwen/Qwen3-4B-GGUF"
                                    placeholderText: "owner/model-GGUF"
                                    enabled: !s.job
                                    onTextEdited: presets.currentIndex = 2
                                    onTextChanged: {
                                        files.model = [];
                                        feedback.text = "";
                                    }
                                    onAccepted: if (text.trim())
                                        host.lookup(text)
                                }
                                Btn {
                                    text: "List GGUFs"
                                    enabled: !!repo.text.trim() && !s.job
                                    onClicked: host.lookup(repo.text)
                                }
                            }
                            RowLayout {
                                visible: files.count > 0
                                Picker {
                                    id: files
                                    objectName: "hubFiles"
                                    enabled: !s.job
                                }
                                Btn {
                                    text: "Download"
                                    primary: true
                                    enabled: files.currentIndex >= 0 && !s.job
                                    onClicked: host.download(repo.text, files.currentIndex)
                                }
                            }
                            RowLayout {
                                visible: s.job === "Downloading"
                                ProgressBar {
                                    id: progress
                                    Layout.fillWidth: true
                                    from: 0
                                    to: 100
                                }
                                Txt {
                                    text: progress.value + "%"
                                    color: cyan
                                }
                            }
                            Hint {
                                id: feedback
                                objectName: "hubFeedback"
                                visible: !!text
                                color: cyan
                            }
                            Rule {}
                            RowLayout {
                                Heading {
                                    text: "Local models"
                                    Layout.fillWidth: true
                                }
                                Btn {
                                    text: "Open folder"
                                    onClicked: host.open_models()
                                }
                            }
                            RowLayout {
                                visible: library.count > 0
                                Picker {
                                    id: library
                                    objectName: "library"
                                    enabled: !s.job
                                }
                                Btn {
                                    text: "Use model"
                                    primary: true
                                    enabled: !s.job && library.currentIndex >= 0
                                    onClicked: host.choose_model(library.currentIndex)
                                }
                            }
                            Hint {
                                text: s.modelName ? (s.loaded ? "Loaded · " : "Selected · ") + s.modelName : "No model selected. Reminders, timers and search still work."
                            }
                            RowLayout {
                                Btn {
                                    text: "Import GGUF"
                                    enabled: !s.job
                                    onClicked: host.action("model")
                                }
                                Btn {
                                    text: "Check Ollama"
                                    enabled: !s.job
                                    onClicked: host.action("ollama")
                                }
                                Btn {
                                    text: "Unload"
                                    enabled: !!s.loaded && !s.job
                                    onClicked: host.action("unload")
                                }
                            }
                            Hint {
                                text: s.status
                                visible: !!text
                            }
                            Repeater {
                                model: s.tags
                                Btn {
                                    required property string modelData
                                    text: modelData
                                    enabled: !s.job
                                    onClicked: host.change("ollama", modelData)
                                }
                            }
                            Hint {
                                text: "Use local-only Ollama with cloud features disabled."
                            }
                            RowLayout {
                                Txt {
                                    text: "Unload GGUF after"
                                    Layout.fillWidth: true
                                }
                                Repeater {
                                    model: [2, 10, 30]
                                    Btn {
                                        required property int modelData
                                        primary: s.unload === modelData
                                        text: modelData + " min"
                                        onClicked: host.change("unload", modelData)
                                    }
                                }
                            }
                            Rule {}
                            Heading {
                                text: "Voice input"
                            }
                            Hint {
                                text: s.voiceName || "Select the multilingual Whisper Small file (ggml-small.bin) to enable push-to-talk."
                            }
                            Btn {
                                text: "Choose Whisper model"
                                enabled: !s.job
                                onClicked: host.action("whisper")
                            }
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
                            Hint {
                                text: "Live uses Whisper, your selected chat model and Kokoro. Hold the desktop mic or press Ctrl+Alt+L to start. The red stop button ends the session."
                            }
                            SwitchRow {
                                label: "Read standard replies aloud"
                                pref: "speech"
                            }
                            SwitchRow {
                                label: "Voice mouse and keyboard control"
                                pref: "controls"
                            }
                            Hint {
                                text: "Use Ctrl+Alt+T to dictate text or Ctrl+Alt+F for commands. Press again to finish. Try “move right 50”, “click”, “scroll down”, “press tab” or “type hello”. Commands run immediately."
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
                                text: "Drag to move. Click for commands. Double-click for Wellness. Right-click for quick actions."
                            }
                        }
                    }
                }
            }
        }
    }
}
