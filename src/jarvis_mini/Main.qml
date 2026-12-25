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
    property string page: "Chat"
    property string alertText: ""
    property string stream: ""
    property var matches: []
    readonly property color cyan: "#4ae8f4"
    readonly property color panel: "#0c192d"
    readonly property color muted: "#abc1db"
    readonly property color edge: "#29415f"
    color: "transparent"
    width: s.size
    height: Math.ceil(s.size * 1.05) + (badge.visible ? 20 : 0)
    flags: Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus | (s.passthrough ? Qt.WindowTransparentForInput : 0) | (s.top ? Qt.WindowStaysOnTopHint : 0)
    visible: s.visible
    title: "JARVIS Mini"
    onVisibleChanged: if (visible)
        locate()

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
        if (page === "Chat")
            input.forceActiveFocus();
        if (page === "Files")
            query.forceActiveFocus();
    }
    function send() {
        if (!input.text.trim() || s.job || s.recording)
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
                let network = ["Finding models", "Checking Ollama", "Downloading"].includes(previous.job);
                avatar.react(data.failed ? (network ? "offline" : "oops") : "success", 1750);
            } else if (data.onPower && previous.onPower === false)
                avatar.react("charge", 2250);
            else if (data.lowBattery && !previous.lowBattery)
                avatar.react("low", 2800);
            else if (data.highLoad && !previous.highLoad)
                avatar.react("hot", 1800);
            else if (data.countdown && !previous.countdown)
                avatar.react("timer", 2000);
            if (previous.sleeping && !data.sleeping)
                avatar.react("wake", 2100);
            if (!data.visible || !data.motion || !data.roam || data.locked)
                buddy.stopWalk();
            buddy.locate();
        }
        function onShowPage(name) {
            buddy.openPage(name);
        }
        function onNotice(title) {
            buddy.alertText = title;
        }
        function onReply(text) {
            buddy.stream = "";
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
            if (text.startsWith("file:"))
                query.text = text.slice(5);
            else {
                input.text = text;
                input.forceActiveFocus();
            }
        }
    }
    Pet {
        id: avatar
        width: parent.width
        height: width * 1.05
        stateData: buddy.s
        playing: buddy.visible
        held: drag.pressed && drag.moved
        hovered: drag.containsMouse
        pointer: Qt.point(drag.mouseX, drag.mouseY)
        reminder: buddy.alertText
        returning: stroll.running && (buddy.walkingBack ? outward.to > 0 : outward.to < 0)
        roaming: stroll.running
    }
    property bool walkingBack: false
    property real walkOffset: 0
    onWalkOffsetChanged: if (!drag.pressed && s.x !== undefined)
        buddy.x = s.x + Math.round(walkOffset)
    Timer {
        running: buddy.visible && s.motion && !!s.roam && !s.locked && !drag.pressed && !avatar.demo
        interval: 6400
        repeat: true
        onTriggered: {
            if (!["idle", "left", "right"].includes(avatar.activity))
                return;
            let start = buddy.screen.virtualX;
            let edge = start + buddy.screen.width - buddy.width;
            let distance = Math.min(130, buddy.width * 1.2);
            let direction = buddy.x - start > edge - buddy.x ? -1 : 1;
            if (buddy.x + direction * distance >= start && buddy.x + direction * distance <= edge) {
                outward.to = direction * distance;
                buddy.walkingBack = false;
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
        ScriptAction {
            script: buddy.walkingBack = true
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
        id: badge
        visible: !!(s.focus || s.job || s.recording || avatar.demo)
        anchors.horizontalCenter: parent.horizontalCenter
        y: avatar.height
        color: panel
        radius: 9
        width: Math.min(parent.width, stateText.implicitWidth + 12)
        height: 18
        Txt {
            id: stateText
            anchors.centerIn: parent
            width: parent.width - 6
            horizontalAlignment: Text.AlignHCenter
            text: s.recording ? "Listening" : avatar.demo ? avatar.tour[avatar.demoIndex][1] : s.job === "Downloading" ? progress.value + "%" : s.job || s.focus || ""
            font.pixelSize: 11
            elide: Text.ElideRight
            color: cyan
        }
    }
    Timer {
        id: click
        interval: 260
        onTriggered: buddy.openPage("Chat")
    }
    MouseArea {
        id: drag
        anchors.fill: parent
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
                buddy.openPage("Chat");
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
    ListModel {
        id: chats
    }
    Window {
        id: dash
        transientParent: null
        title: "JARVIS Mini"
        width: Math.min(880, Screen.desktopAvailableWidth - 40)
        height: Math.min(630, Screen.desktopAvailableHeight - 60)
        minimumWidth: 710
        minimumHeight: 490
        color: panel
        onClosing: close => {
            close.accepted = false;
            hide();
            host.stop_audio();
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
                        returning: avatar.returning
                        activity: avatar.activity
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: avatar.react("dance", 1900)
                        }
                    }
                    Heading {
                        text: "JARVIS Mini"
                        Layout.alignment: Qt.AlignHCenter
                        Layout.bottomMargin: 14
                    }
                    Repeater {
                        model: ["Chat", "Files", "Wellness", "Models", "Settings"]
                        Btn {
                            required property string modelData
                            Layout.fillWidth: true
                            primary: page === modelData
                            text: modelData === "Files" ? "Find files" : modelData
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
                        text: page === "Files" ? "Find files" : page === "Models" ? "Model manager" : page
                        font.pixelSize: 29
                        font.bold: true
                        Layout.fillWidth: true
                    }
                    Txt {
                        color: cyan
                        text: s.recording ? "● Listening" : s.job ? s.job + "…" : s.quiet ? "Paused" : s.focus ? "Focus  " + s.focus : "●  Local"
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
                    currentIndex: ["Chat", "Files", "Wellness", "Models", "Settings"].indexOf(page)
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
                                text: "Clear"
                                enabled: !s.job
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
                                    text: "How can I help?"
                                }
                                Txt {
                                    text: "Try a command or import a local model for conversation."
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
                        RowLayout {
                            Field {
                                id: input
                                placeholderText: "Ask JARVIS"
                                onAccepted: buddy.send()
                            }
                            Btn {
                                text: s.recording ? "Listening" : "Hold mic"
                                enabled: !s.job
                                onPressed: host.record()
                                onReleased: host.stop_audio()
                                onCanceled: host.stop_audio()
                            }
                            Btn {
                                text: "Send"
                                primary: true
                                enabled: !s.job && !s.recording
                                onClicked: buddy.send()
                            }
                        }
                        Hint {
                            text: "Hold to dictate, then review before sending. Chat stays in this session."
                        }
                    }
                    ColumnLayout {
                        spacing: 12
                        RowLayout {
                            Hint {
                                text: s.folder || "Choose a folder to allow filename search."
                                maximumLineCount: 2
                                elide: Text.ElideMiddle
                            }
                            Btn {
                                text: "Choose folder"
                                enabled: !s.job
                                onClicked: host.action("folder")
                            }
                        }
                        RowLayout {
                            Field {
                                id: query
                                placeholderText: "Filename or extension"
                                onAccepted: host.find(text)
                            }
                            Btn {
                                text: "Search"
                                primary: true
                                enabled: !!s.folder && !!query.text.trim() && !s.job
                                onClicked: host.find(query.text)
                            }
                        }
                        Hint {
                            text: s.fileStatus || "Only names are searched. File contents stay private."
                        }
                        ListView {
                            id: results
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            model: buddy.matches
                            clip: true
                            spacing: 6
                            ScrollBar.vertical: ScrollBar {}
                            delegate: Rectangle {
                                required property var modelData
                                required property int index
                                width: results.width - 14
                                height: 66
                                radius: 10
                                color: results.currentIndex === index ? "#145270" : "#12253c"
                                Column {
                                    anchors.centerIn: parent
                                    width: parent.width - 28
                                    spacing: 4
                                    Txt {
                                        width: parent.width
                                        text: modelData.name
                                        font.weight: 600
                                        elide: Text.ElideMiddle
                                    }
                                    Txt {
                                        width: parent.width
                                        text: modelData.folderName
                                        color: muted
                                        font.pixelSize: 13
                                        elide: Text.ElideMiddle
                                    }
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: results.currentIndex = index
                                }
                            }
                        }
                        RowLayout {
                            Item {
                                Layout.fillWidth: true
                            }
                            Btn {
                                text: "Open folder"
                                enabled: results.currentIndex >= 0
                                onClicked: host.open_result(results.currentIndex, true)
                            }
                            Btn {
                                text: "Open file"
                                primary: true
                                enabled: results.currentIndex >= 0
                                onClicked: host.open_result(results.currentIndex, false)
                            }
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
                                        buddy.openPage("Chat");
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
                                    text: "Find files"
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
                                text: avatar.demo ? "Previewing   " + avatar.labels[avatar.demoIndex] : "40 moves plus 6 extras. Rub the helmet to pet JARVIS or drag to fly."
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
                                label: "Hide in fullscreen"
                                pref: "fullscreen"
                            }
                            Rule {}
                            Heading {
                                text: "Voice & privacy"
                            }
                            SwitchRow {
                                label: "Read replies aloud"
                                pref: "speech"
                            }
                            Hint {
                                text: s.folder || "No search folder selected."
                            }
                            RowLayout {
                                Btn {
                                    text: "Choose folder"
                                    enabled: !s.job
                                    onClicked: host.action("folder")
                                }
                                Btn {
                                    text: "Remove access"
                                    enabled: !!s.folder && !s.job
                                    onClicked: host.action("forget")
                                }
                            }
                            Hint {
                                text: s.hotkeys ? "Ctrl + Alt +   " + s.hotkeys : "Global shortcuts unavailable"
                            }
                            Hint {
                                text: "Drag to move. Click for chat. Double-click for Wellness. Right-click for quick actions."
                            }
                        }
                    }
                }
            }
        }
    }
}
