// Animation IDs follow the design sheet. The last six are interaction variants.
const clips = [
    ["idle", "Idle", 72],
    ["blink", "Blink", 24],
    ["look", "Look around", 66],
    ["curious", "Curious", 42],
    ["wave", "Wave", 50],
    ["fly", "Fly", 48],
    ["land", "Land", 24],
    ["takeoff", "Take off", 28],
    ["sleep", "Sleep", 74],
    ["wake", "Wake up", 52],
    ["drag", "Dragging", 44],
    ["celebrate", "Celebrate", 48],
    ["listen", "Listening", 48],
    ["think", "Thinking", 60],
    ["speak", "Speaking", 48],
    ["search", "File search", 60],
    ["read", "Reading", 64],
    ["process", "Processing", 48],
    ["success", "Success", 42],
    ["oops", "Error", 42],
    ["load", "Model loading", 54],
    ["wait", "Waiting", 66],
    ["water", "Drink water", 66],
    ["break", "Take a break", 54],
    ["eyes", "Eye rest", 68],
    ["posture", "Posture check", 56],
    ["walk", "Walk", 32],
    ["stretch", "Stretch", 70],
    ["lunch", "Lunch", 60],
    ["yawn", "Bedtime", 64],
    ["focus", "Focus", 64],
    ["focusDone", "Focus complete", 56],
    ["low", "Low battery", 68],
    ["charge", "Charging", 54],
    ["hot", "System load", 42],
    ["offline", "Offline", 54],
    ["timer", "Timer", 48],
    ["quiet", "Do not disturb", 66],
    ["startup", "Power up", 60],
    ["exit", "Goodbye", 52],
    ["pet", "Petting", 48],
    ["dance", "Dance", 48],
    ["download", "Download", 56],
    ["reminder", "Reminder", 48],
    ["left", "Look left", 32],
    ["right", "Look right", 32]
]
const catalog=clips.map((clip,i)=>(i<40?String(i+1).padStart(2,'0'):"+")+"   "+clip[1])
function notice(title) {
    if (/water|hydrat/i.test(title)) return "water"
    if (/focus complete/i.test(title)) return "focusDone"
    if (/timer/i.test(title)) return "timer"
    if (/break/i.test(title)) return "break"
    if (/eye/i.test(title)) return "eyes"
    if (/stretch/i.test(title)) return "stretch"
    if (/posture/i.test(title)) return "posture"
    if (/lunch|meal/i.test(title)) return "lunch"
    if (/bedtime|sleep/i.test(title)) return "yawn"
    if (/walk/i.test(title)) return "walk"
    return "reminder"
}
function job(s) {
    switch (s.job) {
    case "Downloading":return "download"
    case "Searching":case "Finding models": return "search"
    case "Transcribing":case "Checking Ollama":return "process"
    case "Thinking":return s.loading?"load":"think"
    default:return "think"
    }
}
