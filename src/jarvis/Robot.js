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

// The skeleton uses a 200 x 210 artboard. Feet plant at y=189.
// Arms and legs have fixed segment lengths. Blend joint angles, not bitmaps.
const red = ["#ff9182","#f43939","#bb102b","#660e27"]
const gold = ["#fffbb6","#ffd660","#ec9225","#93401a"]
const steel = ["#8993ae","#40455e","#27283e","#111125"]
const ink = "#2b1020"
const cyan = "#55f6ff"

function pose(mode, t, age, look, lean) {
    const wave = Math.sin(t * 3.2), beat = Math.sin(t * 9)
    const p = {x:0, y:0, neck:wave*0.92, tilt:wave*0.4, lean:0,
        gaze:look.x, pitch:look.y, left:0.38, right:0.38, elbowL:-0.34, elbowR:-0.34,
        hipL:0.24, hipR:0.24, kneeL:-0.17, kneeR:-0.17, jets:0, open:0, palm:0}
    switch (mode) {
    case "blink":
        p.neck=1+Math.sin(age*12)*1.6; p.left=p.right=0.46; break
    case "look":
        p.gaze=Math.sin(age*3); p.tilt=p.gaze*6; p.pitch=0.4*Math.cos(age*5); break
    case "left":
    case "right":
        p.gaze=(mode==="left"?-1:1)*(0.91+wave*.09); p.tilt=p.gaze*4; p.lean=p.gaze*2; break
    case "takeoff":
        p.jets=Math.min(1,Math.max(0,(age-.22)*4))
        p.y=5*(1-p.jets)-p.jets*8; p.hipL=p.hipR=.6-.4*p.jets
        p.kneeL=p.kneeR=-1+.85*p.jets; p.left=p.right=.65+p.jets*.26; p.pitch=-p.jets; break
    case "wake":
        p.neck=6*Math.exp(-age*3); p.tilt=wave*5; p.pitch=1-age
        p.left=p.right=.35+1.48*Math.sin(Math.min(Math.PI,age*1.5)); p.palm=1;break
    case "read":
        p.pitch=.85; p.gaze=wave*.65; p.tilt=wave*3
        p.elbowL=p.elbowR=-1.65; p.neck=1.6+wave; break
    case "process":
        p.left=.65+wave*.2; p.right=.65-wave*.2
        p.elbowL=-1.7+wave*.4; p.elbowR=-1.7-wave*.4; p.gaze=wave; break
    case "success":
        p.right=1.35; p.elbowR=1.31+wave*.32; p.tilt=-5; p.neck=2*beat; p.palm=1; break
    case "load":
        p.pitch=.6; p.right=.98; p.elbowR=-1.95+wave*.4; p.lean=wave*4; break
    case "wait":
        p.right=.52; p.elbowR=-1.79; p.gaze=.65; p.pitch=wave*.7; p.kneeL=-.28+.18*beat; break
    case "break":
        p.lean=wave*6; p.tilt=wave*5; p.left=p.right=1.24; p.elbowL=p.elbowR=wave*.28;p.palm=1;break
    case "eyes":
        p.neck=wave*2; p.left=p.right=.72; p.elbowL=p.elbowR=-1.38; p.tilt=wave*3;break
    case "posture":
        p.neck=2+wave*3; p.lean=0; p.left=p.right=.75-wave*.25; p.elbowL=p.elbowR=-1.29;break
    case "lunch":
        p.left=.78; p.elbowL=1.75+wave*.62; p.pitch=.45; p.right=.47; p.elbowR=-1.78;break
    case "yawn":
        p.tilt=wave*5; p.neck=2-wave*3; p.right=.68; p.elbowR=2.2+wave*.3; p.pitch=-.6;break
    case "focusDone":
        p.y=-Math.abs(wave)*8; p.left=p.right=1.84; p.elbowL=p.elbowR=.48+wave*.28;p.palm=1; break
    case "low":
        p.neck=5+wave; p.tilt=9; p.left=p.right=.18; p.elbowL=p.elbowR=.12; p.pitch=.9; p.y=4;break
    case "charge":
        p.jets=.45+wave*.24; p.y=-5-wave*3; p.left=p.right=.82; p.pitch=-.7;break
    case "hot":
        p.lean=beat*3; p.right=1.25; p.elbowR=1.3+.6*beat; p.palm=1; p.tilt=-7;break
    case "offline":
        p.left=p.right=1.24; p.elbowL=p.elbowR=wave*.27; p.tilt=8*wave;p.palm=1;break
    case "timer":
        p.elbowL=-1.6; p.pitch=wave*.8; p.gaze=-.6; p.right=.6+.3*beat;break
    case "quiet":
        p.tilt=-5; p.elbowL=-1.6; p.left=.45; p.pitch=.4; p.y=wave*1.5;break
    case "startup":
        p.y=6*Math.exp(-age*3); p.left=.48; p.right=.38+Math.min(1,age*2)
        p.elbowR=-.34+Math.min(1,age*2)*(1.59+beat*.45);p.tilt=-wave*4;p.palm=1;break
    case "exit":
        p.neck=age*3; p.tilt=age*7; p.pitch=age; p.left=1.25; p.elbowL=1.45+beat*.52; p.palm=1;break
    case "curious":
        p.tilt=look.x*11+3; p.neck=-3; p.right=0.65; p.elbowR=-1.25; p.lean=look.x*4
        break
    case "wave":
    case "reminder":
        p.right=1.13; p.elbowR=1.45+beat*0.45; p.tilt=-6+3*wave
        p.palm=1; p.neck=-2; p.lean=-4
        break
    case "pet":
        p.tilt=wave*8; p.neck=2+beat*1.6; p.left=p.right=0.35; p.elbowL=p.elbowR=-1.6
        break
    case "stretch":
        p.right=p.left=2.12; p.elbowL=p.elbowR=0.45
        p.lean=wave*9; p.tilt=wave*4; p.palm=1; p.neck=-3
        break
    case "celebrate":
        p.y=-Math.abs(wave)*9;p.left=p.right=1.68+wave*.35;p.elbowL=p.elbowR=.8;p.palm=1;p.tilt=wave*5;break
    case "dance":
        p.lean=beat*7; p.tilt=-beat*9; p.neck=-2
        p.left=1.25+beat*0.84; p.right=1.25-beat*0.84
        p.elbowL=p.elbowR=0.55; p.palm=1
        p.y=-Math.abs(beat)*6; p.hipL+=beat*0.4; p.hipR-=beat*0.4
        break
    case "walk":
        p.lean=beat*4; p.tilt=-beat*5; p.y=-Math.abs(beat)*3
        p.hipL+=0.58*Math.max(0,beat); p.hipR+=0.58*Math.max(0,-beat)
        p.kneeL-=0.96*Math.max(0,beat); p.kneeR-=0.96*Math.max(0,-beat)
        p.left+=0.34-beat*0.32; p.right+=0.34+beat*0.32
        break
    case "fly":
        p.jets=1; p.lean=wave*7;p.tilt=-wave*4;p.left=.7;p.right=1.7;p.elbowR=.55;p.y=-8+wave*2;p.kneeL=-.8;break
    case "drag":
        p.y=-7+wave*2; p.lean=lean*12; p.tilt=lean*5+3*wave; p.neck=-2
        p.left=1.1+beat*0.27; p.right=1.1-beat*0.27; p.palm=1
        p.hipL=0.23+wave*0.36; p.hipR=0.23-wave*0.36; p.jets=1
        break
    case "land":
        p.neck=6*Math.exp(-age*4);p.left=p.right=0.7
        p.hipL=p.hipR=0.56; p.kneeL=p.kneeR=-1.04; p.y=3
        break
    case "sleep":
        p.neck=7+wave*1.4; p.tilt=10; p.y=9
        p.hipL=p.hipR=0.95; p.kneeL=p.kneeR=-1.65
        p.elbowL=p.elbowR=-0.75; p.pitch=1
        break
    case "listen":
    case "think":
        p.tilt=mode==="listen"?9:-7; p.right=1.45; p.elbowR=1.45+wave*0.13
        p.gaze=mode==="listen"?0.4:-0.7; p.pitch=-0.6
        break
    case "water":
        p.left=0.74;p.elbowL=1.85+wave*0.40;p.tilt=-6;p.gaze=-0.8;p.pitch=0.65
        break
    case "search":
        p.tilt=wave*6; p.gaze=wave; p.right=0.92; p.elbowR=2.14+wave*0.30
        break
    case "focus":
    case "download":
        p.pitch=0.8; p.neck=2; p.elbowL=p.elbowR=-1.38; p.tilt=wave*2
        p.gaze=wave*0.65
        break
    case "speak":
        p.right=0.95; p.elbowR=0.73+wave*0.35; p.neck=2*beat; p.tilt=4*wave
        p.open=0.45+0.55*Math.abs(Math.sin(t*13))
        break
    case "oops":
        p.left=p.right=1.08; p.elbowL=p.elbowR=1.15; p.tilt=-10; p.palm=1
        break
    }
    return p
}

function approach(previous,target,dt) {
    if (!previous) return target
    const blend=1-Math.exp(-dt*16)
    for (let k in target) target[k]=previous[k]+(target[k]-previous[k])*blend
    return target
}

function metal(c,palette,y,h) {
    let g=c.createLinearGradient(0,y,0,y+h)
    g.addColorStop(0,palette[0]); g.addColorStop(0.24,palette[1])
    g.addColorStop(0.68,palette[2]); g.addColorStop(1,palette[3])
    return g
}
function finish(c,fill,edge,width) {
    if(fill){c.fillStyle=fill;c.fill()}
    if(edge){c.strokeStyle=edge;c.lineWidth=width||2;c.stroke()}
}
function oval(c,x,y,rx,ry,fill,edge,width) {
    c.beginPath(); c.ellipse(x-rx,y-ry,2*rx,2*ry); finish(c,fill,edge,width)
}
function box(c,x,y,w,h,r,fill,edge) {
    c.beginPath(); c.roundedRect(x,y,w,h,r,r); finish(c,fill,edge)
}
function polygon(c,coords,fill,edge) {
    c.beginPath(); c.moveTo(coords[0],coords[1])
    for(let i=2;i<coords.length;i+=2)c.lineTo(coords[i],coords[i+1])
    c.closePath();finish(c,fill,edge)
}
function curve(c,x,y,a,b,u,v,color,width) {
    c.beginPath(); c.moveTo(x,y); c.quadraticCurveTo(a,b,u,v); finish(c,null,color,width)
}
function spark(c,x,y,r,color) {
    c.save();c.translate(x,y);c.scale(r,r)
    polygon(c,[0,-1,0.24,-0.22,0.88,0,0.24,0.22,0,1,-0.24,0.22,-0.88,0,-0.24,-0.22],color)
    c.restore()
}

function leg(c,p,side,t) {
    const hip=side<0?p.hipL:p.hipR, knee=side<0?p.kneeL:p.kneeR
    c.save()
    c.translate(100+side*13,148)
    c.scale(1.06,1.02)
    c.rotate(-side*hip)
    box(c,-8,-3,16,23,6,metal(c,steel,0,18),ink)
    box(c,-10,0,20,13,5,metal(c,red,0,13),ink)
    c.translate(0,17); c.rotate(-side*knee)
    oval(c,0,0,10,9,metal(c,gold,-9,18),ink)
    box(c,-11,3,22,16,5,metal(c,red,3,16),ink)
    c.translate(0,15); c.rotate(side*(hip+knee)*0.85)
    if (p.jets>0.04) {
        const flame=p.jets*(16+Math.sin(24*t+side)*4)
        oval(c,0,8+flame*0.42,9,flame*0.75,"#19eaff42")
        polygon(c,[-7,5,0,9+flame,7,5],cyan)
        polygon(c,[-4,5,0,6+flame*0.8,4,5],"#efffff")
    }
    box(c,side*2-15,-3,30,11,5,metal(c,steel,-2,10),ink)
    box(c,side*2-15,-9,30,14,7,metal(c,red,-9,14),ink)
    curve(c,side*10,-4,side*7,-7,0,-6,"#ffd0ab",1.6)
    curve(c,side*12,4,side*2,6,-side*9,4,"#ffbe4f",1.7)
    c.restore()
}

function hand(c,open) {
    oval(c,0,1,9.5,9,metal(c,steel,-7,16),ink,1.3)
    for(let i=-1;i<=1;i++){
        c.save();c.translate(i*6,5);c.rotate(-open*i*0.28)
        box(c,-2.7,0,5.4,5+open*7,2.7,metal(c,steel,0,11),"#110e21")
        curve(c,-1,4,0,5,1,4,"#838496",.8)
        c.restore()
    }
    oval(c,-9,1,4,6,metal(c,steel,-5,12),ink)
    if(open>0.5)oval(c,0,1,4,4,cyan)
}

function arm(c,p,side,mode,t) {
    const shoulder=side<0?p.left:p.right, elbow=side<0?p.elbowL:p.elbowR
    c.save(); c.translate(100+side*26,121)
    c.scale(.94,.98)
    c.rotate(-side*shoulder)
    box(c,-7,2,14,21,5,metal(c,steel,0,20),ink)
    oval(c,0,1,14,13,metal(c,red,-10,22),ink)
    oval(c,0,0,10,8,metal(c,gold,-8,16),ink)
    c.translate(0,20);c.rotate(-side*elbow)
    oval(c,0,0,8,8,metal(c,steel,-8,16),ink)
    box(c,-11,1,22,18,6,metal(c,red,1,18),ink)
    box(c,-11,12,22,6,3,metal(c,gold,12,6),ink)
    c.translate(0,22)
    wrist(c,p,side,mode,t,shoulder,elbow)
    c.restore()
}

function wrist(c,p,side,mode,t,shoulder,elbow) {
    if(mode==="water" && side===-1) {
        c.rotate(side*(shoulder+elbow)-0.2)
        box(c,-13,-23,26,38,8,"#308cd9","#082652")
        box(c,-8,-30,16,9,3,"#b8faff","#0c4c82")
        box(c,-12,-12,24,12,3,cyan)
        curve(c,-7,-17,-9,-9,-7,7,"#efffff",3)
        oval(c,8,4,7,9,metal(c,steel,-5,18),ink)
    }else if(mode==="search" && side===1){
        c.rotate(side*(shoulder+elbow))
        c.translate(-19-7*Math.sin(t*3.2),-25)
        curve(c,6,13,12,21,19,28,"#11233c",10)
        oval(c,0,0,17,17,"#4beeff70","#f7b83c",5)
        curve(c,-11,0,-9,-10,0,-11,"#ffffff",3)
        oval(c,14,22,8,8,metal(c,steel,14,16),ink)
    }else{
        c.scale(side,1)
        hand(c,side<0 && mode==="wave"?0:p.palm)
    }
}

function torso(c,color,t) {
    box(c,77,128,46,29,10,metal(c,steel,128,29),ink)
    polygon(c,[74,140,126,140,120,154,110,158,90,158,80,154],metal(c,red,140,18),ink)
    polygon(c,[88,146,112,146,107,155,93,155],metal(c,gold,146,10),ink)
    polygon(c,[71,109,129,109,126,135,114,145,86,145,74,135],metal(c,red,109,36),ink)
    for(let side of [-1,1]) {
        c.save(); c.translate(100,128); c.scale(side,1)
        polygon(c,[8,-9,25,-17,23,-11,13,-3],metal(c,gold,-17,14),"#751323")
        curve(c,14,10,19,8,21,4,"#ff8370",1.5)
        c.restore()
    }
    polygon(c,[85,128,92.5,115,107.5,115,115,128,107.5,141,92.5,141],metal(c,gold,115,26),ink)
    polygon(c,[89,128,94.5,118.5,105.5,118.5,111,128,105.5,137.5,94.5,137.5],color,"#12304b")
    oval(c,100,128,7,7,"#a5ffff")
    oval(c,100,128,4+Math.sin(t*5),4+Math.sin(t*5),"white")
}
// Each limb is drawn in its own joint frame. The offsets undo the
// reference pose so the same shoulder and knee angles drive all moves.
function armorLeg(c,image,p,side,t) {
    const hip=side<0?p.hipL:p.hipR, knee=side<0?p.kneeL:p.kneeR
    c.save()
    c.translate(100+side*13,148)
    c.rotate(-side*hip)
    box(c,-9,-6,18,26,7,metal(c,steel,-6,26),ink)
    c.translate(0,14)
    c.rotate(-side*knee)
    c.save()
    c.scale(-side*.19,.19)
    c.translate(-506,-934)
    c.beginPath()
    c.moveTo(448,960);c.quadraticCurveTo(451,898,508,904)
    c.quadraticCurveTo(555,908,565,963);c.lineTo(562,1001)
    c.lineTo(451,1000);c.closePath();c.clip()
    c.drawImage(image,445,898,125,108,445,898,125,108)
    c.restore()
    c.translate(0,18)
    c.rotate(side*(hip+knee)*.85)
    if(p.jets>.04) {
        const flame=p.jets*(16+Math.sin(24*t+side)*4)
        oval(c,0,8+flame*.42,9,flame*.75,"#19eaff42")
        polygon(c,[-7,5,0,9+flame,7,5],cyan)
        polygon(c,[-4,5,0,6+flame*.8,4,5],"#efffff")
    }
    c.scale(-side*.19,.19)
    c.translate(-499,-1046)
    c.beginPath();c.moveTo(402,1085)
    c.bezierCurveTo(402,1001,436,974,493,970)
    c.bezierCurveTo(563,966,577,1005,575,1080)
    c.quadraticCurveTo(511,1106,402,1085);c.closePath();c.clip()
    c.drawImage(image,396,963,190,140,396,963,190,140)
    c.restore()
}

function armorChest(c,image,t) {
    c.save();c.translate(100,126);c.scale(.19,.19);c.translate(-596,-742)
    c.beginPath()
    c.moveTo(469,648); c.lineTo(722,648); c.lineTo(737,776)
    c.lineTo(724,871);c.lineTo(690,852);c.lineTo(620,898)
    c.lineTo(562,898);c.lineTo(495,850);c.lineTo(457,867)
    c.lineTo(448,779);c.closePath();c.clip()
    c.drawImage(image,444,645,298,260,444,645,298,260)
    oval(c,602,742,37+Math.sin(5*t)*5,37+Math.sin(5*t)*5,"#acffff75")
    polygon(c,[575,742,588,719,616,719,629,742,616,765,588,765],"#feffff")
    c.restore()
}

function armorArm(c,image,p,side,mode,t) {
    const shoulder=side<0?p.left:p.right, elbow=side<0?p.elbowL:p.elbowR
    c.save();c.translate(100+side*29,120)
    c.rotate(-side*shoulder)
    box(c,-7,-1,14,25,6,metal(c,steel,0,20),ink)
    c.save();c.rotate(side*.38);c.scale(-side*.19,.19);c.translate(-436,-711)
    c.beginPath();c.moveTo(383,726)
    c.bezierCurveTo(382,674,443,634,476,689)
    c.quadraticCurveTo(489,717,467,759)
    c.quadraticCurveTo(406,756,383,726);c.closePath();c.clip()
    c.drawImage(image,380,656,110,110,380,656,110,110)
    c.restore()
    c.translate(0,19);c.rotate(-side*elbow)
    oval(c,0,0,8,8,metal(c,steel,-8,16),ink)
    c.save();c.rotate(side*.04);c.scale(-side*.19,.19);c.translate(-394,-808)
    c.beginPath();c.moveTo(358,776)
    c.quadraticCurveTo(390,782,443,809)
    c.lineTo(433,875)
    const prop=(side<0 && mode==="water") || (side>0 && mode==="search")
    const closed=!prop && (p.palm<.4 || (side<0 && mode==="wave"))
    if(closed) {
        c.bezierCurveTo(459,942,382,984,333,925)
        c.lineTo(329,869)
    } else c.lineTo(328,875)
    c.quadraticCurveTo(322,808,358,776);c.closePath();c.clip()
    c.drawImage(image,320,770,136,190,320,770,136,190)
    c.restore()
    c.translate(0,19)
    if(!closed) wrist(c,p,side,mode,t,shoulder,elbow)
    c.restore()
}

// Coordinates here are in the 1199 x 1312 reference. Use the shell as
// a rigid part, with an independent glass display for gaze and speech.
function helmet(c,image) {
    c.save()
    c.scale(.19,.19)
    c.translate(-593,-410)
    c.beginPath()
    c.moveTo(515,170)
    c.bezierCurveTo(518,153,660,150,682,167)
    c.lineTo(688,175)
    c.bezierCurveTo(780,194,845,269,868,338)
    c.quadraticCurveTo(884,336,888,359)
    c.bezierCurveTo(945,378,948,526,880,559)
    c.quadraticCurveTo(871,578,854,567)
    c.bezierCurveTo(829,636,725,665,590,663)
    c.bezierCurveTo(449,662,357,638,325,568)
    c.quadraticCurveTo(305,574,300,558)
    c.bezierCurveTo(235,542,233,389,291,354)
    c.lineTo(301,349)
    c.quadraticCurveTo(307,325,324,326)
    c.bezierCurveTo(344,256,441,180,504,174)
    c.closePath()
    c.clip()
    c.drawImage(image,245,150,690,518,245,150,690,518)
    // Retain the original rim lighting and two highlights along the glass.
    c.beginPath()
    c.moveTo(597,283)
    c.bezierCurveTo(740,281,825,322,825,461)
    c.bezierCurveTo(825,578,752,622,597,622)
    c.bezierCurveTo(443,622,371,573,371,456)
    c.bezierCurveTo(371,331,456,282,597,283)
    let glass=c.createRadialGradient(595,444,50,595,438,260)
    glass.addColorStop(0,"#030c21")
    glass.addColorStop(.57,"#08122b")
    glass.addColorStop(.9,"#172039")
    glass.addColorStop(1,"#314670")
    finish(c,glass)
    c.beginPath()
    c.moveTo(396,392);c.lineTo(395,324);c.lineTo(524,281)
    c.lineTo(530,311);c.lineTo(452,344);c.lineTo(425,383);c.closePath()
    c.clip()
    c.drawImage(image,390,280,144,116,390,280,144,116)
    c.restore()
}

function face(c,p,mode,t,blink,color,image) {
    c.save()
    c.translate(100+p.gaze*1.3,62+p.neck)
    c.rotate(p.tilt*Math.PI/180)
    if(image){
        helmet(c,image)
        if(mode==="focus"){
            for(let side of [-1,1]){
                box(c,side*61-6,-10,12,32,6,metal(c,steel,-10,32),ink)
                box(c,side*61-2,-3,4,15,2,cyan)
            }
        }
        c.translate(2,11)
    }else{
        c.scale(.94,.94)
        for(let side of [-1,1]){
            oval(c,side*49,2,13,22,metal(c,red,-20,44),ink)
            oval(c,side*55,1,9,18,metal(c,gold,-18,38),ink)
            curve(c,side*58,-11,side*62,-5,side*61,2,"#fff7c8",2)
            if(mode==="focus") {
                box(c,side*59-6,-15,12,32,6,metal(c,steel,-15,32),ink)
                box(c,side*59-2,-8,4,15,2,cyan)
            }
        }
        // Nested rounded squares keep a straight rim along all four sides.
        box(c,-54,-53,108,106,26,metal(c,red,-53,106),ink)
        box(c,-51,-50,102,100,23,null,"#ff7169")
        for(let side of [-1,1]) {
            c.save(); c.scale(side,1)
            curve(c,15,-48,34,-48,37,-46,"#ffe2c7",2.1)
            curve(c,37,-46,46,-42,48,-32,"#ffb599",2.1)
            curve(c,29,47,44,47,48,32,"#820d24",2.2)
            c.restore()
        }
        polygon(c,[-12,-53,12,-53,8,-43,-8,-43],metal(c,gold,-53,10),"#851523")
        c.translate(p.gaze*1.2,2+p.pitch)
        box(c,-45,-44,90,88,19,metal(c,["#66071b","#410b1d","#72172a","#ff816a"],-44,88),ink)
        box(c,-42,-41,84,82,16,metal(c,["#3e567a","#14213f","#061229","#19345a"],-41,82),"#130f21")
        curve(c,-38,-23,-38,-37,-24,-37,"#92b5cb",2.2)
        curve(c,24,37,38,37,38,23,"#365779",1.8)
    }
    c.translate(3*p.gaze,3*p.pitch)
    blink = blink || mode==="eyes" || mode==="quiet" || mode==="yawn" ||
        (mode==="blink" && Math.sin(t*13)>.4)
    const happy=["wave","dance","celebrate","pet","stretch","water","success","focusDone","startup","exit"].includes(mode)
    for(let side of [-1,1]){
        const x=side*19
        if(mode==="sleep" || blink){
            curve(c,x-10,0,x,7,x+10,0,color,4)
        }else if(happy){
            curve(c,x-10,2,x,-15,x+10,2,color,5)
            if(mode==="pet")oval(c,side*32,11,7,3,"#ff7499")
        }else{
            const h=mode==="focus"?7:mode==="curious" && side===1?14:11
            let light=c.createRadialGradient(x,-1,5,x,-1,18)
            light.addColorStop(0,"#03eaff50");light.addColorStop(1,"#03eaff00")
            oval(c,x,-1,18,18,light)
            oval(c,x,-1,9,h*.91,"#07172f",color,3.5)
            oval(c,x+1.5*p.gaze,-2+1.6*p.pitch,6.3,h*.61,"#020b21")
            oval(c,x+1.6+p.gaze,-4+p.pitch,2.6,2.6,"white")
            curve(c,x-6,-17-side,x,-21,x+6,-17+side,color,2.2)
        }
    }
    if(mode==="speak" || mode==="listen"){
        for(let i=-3;i<=3;i++) {
            let h=3+Math.abs(Math.sin(t*12+i*1.2))*11
            box(c,i*5-1.6,15-h/2,3.2,h,1.5,color)
        }
    }else if(mode==="oops" || mode==="drag" || mode==="sleep" || mode==="yawn"){
        oval(c,0,15,4,3+Math.abs(Math.sin(t*3))*2,"#091526",color,2)
    }else if(mode==="think"){
        for(let i=-1;i<=1;i++) oval(c,i*8,14,2.7,2.7,Math.sin(t*5-i)>0?color:"#28617f")
    }else{
        curve(c,-8,11,0,happy?24:19,8,11,color,3.5)
    }
    c.restore()
}

function effects(c,mode,t,age,progress){
    const pulse=(1+Math.sin(t*5))/2
    if(mode==="read"){
        for(let side of [-1,1]){
            c.save(); c.translate(100,140); c.scale(side,1)
            polygon(c,[0,-8,22,-15,23,9,0,15],"#227899","#091b34")
            for(let row=0;row<3;row++) curve(c,5,-4+row*5,11,-6+row*5,18,-8+row*5,"#b3f9ff",1.6)
            c.restore()
        }
    }
    if(mode==="lunch"){
        const y=139-pulse*6
        oval(c,100,y,19,8,"#fff5bb",ink)
        box(c,87,y-6,26,6,3,"#55d986",ink)
        box(c,87,y-12,26,8,4,"#ffb535",ink)
    }
    c.save()
    c.translate(166,104-3*pulse)
    if(["load","process"].includes(mode)){
        for(let k=0;k<8;k++){
            let a=t*4+k*Math.PI/4
            oval(c,12*Math.cos(a),12*Math.sin(a),1.3+k*.32,1.3+k*.32,cyan)
        }
    }else if(mode==="timer" || mode==="wait"){
        oval(c,0,0,14,14,"#112544","#ffc752",2.5)
        curve(c,0,-9,0,0,0,0,cyan,2)
        curve(c,0,0,4*Math.cos(t*4),4*Math.sin(t*4),9*Math.cos(t*4),9*Math.sin(t*4),"white",2)
    }else if(mode==="charge" || mode==="low"){
        box(c,-12,-8,24,16,3,"#10192c","white")
        box(c,12,-4,4,8,2,"white")
        box(c,-9,-5,mode==="low"?4:5+13*pulse,10,2,mode==="low"?"#ff5454":"#55ffbb")
    }else if(mode==="hot"){
        for(let n=-1;n<2;n++)curve(c,n*8,8,n*8+8*pulse,-2,n*8,-12,"#ff924b",3)
    }else if(mode==="quiet"){
        oval(c,0,0,12,12,"#ff697c","white")
        box(c,-7,-2,14,4,2,"white")
    }else if(mode==="offline"){
        for(let n=1;n<4;n++)curve(c,-5*n,7-5*n,0,4-9*n,5*n,7-5*n,"#77deff",3)
        curve(c,-13,-16,0,0,13,11,"#ff4a68",4)
    }else if(mode==="success" || mode==="focusDone"){
        polygon(c,[-15,0,-11,-5,-4,2,10,-13,15,-9,-4,10],"#63ffc3","#123e48")
    }else if(mode==="startup" || mode==="wake"){
        spark(c,0,-46,pulse*10,"#ffda72")
        spark(c,-131,-61,9-pulse*7,cyan)
    }
    c.restore()
    if(mode==="download" || mode==="focus"){
        box(c,66,132,68,27,7,"#091b34","#6796bb")
        if(mode==="download"){
            const y=139+3*Math.sin(t*6)
            curve(c,78,y-2,78,y+3,78,y+8,cyan,3)
            polygon(c,[71,y+5,85,y+5,78,y+12],cyan)
            box(c,90,142,37,7,3,"#334962")
            if(progress>0)box(c,90,142,37*progress/100,7,3,cyan)
        }else{
            curve(c,77,145,100,148,123,145,"#55d4fc",2)
            oval(c,100,144,4,4,cyan)
        }
    }
    if(mode==="celebrate" || mode==="dance"){
        for(let i=0;i<6;i++){
            const k=(t*1.3+i*0.36)%1
            spark(c,(i%2?182:18)+6*Math.sin(t*6+i),130-k*106,Math.sin(k*Math.PI)*9,i%2?cyan:"#ffdf75")
        }
    }
    if(mode==="pet"){
        for(let i=0;i<2;i++){
            const k=(t*0.9+i*0.5)%1
            c.save(); c.translate(167+16*k,70-50*k)
            c.scale(Math.sin(Math.PI*k),Math.sin(Math.PI*k))
            c.beginPath();c.moveTo(0,10)
            c.bezierCurveTo(-23,-6,-8,-17,0,-7)
            c.bezierCurveTo(8,-17,23,-6,0,10)
            finish(c,"#ff526e","white",1.8);c.restore()
        }
    }
    if(mode==="sleep"){
        for(let i=0;i<2;i++){
            let k=(t*0.52+i*0.5)%1
            c.save();c.translate(22+6*Math.sin(k*5),76-60*k)
            c.globalAlpha=Math.sin(Math.PI*k)
            polygon(c,[-8,-8,8,-8,8,-5,-3,5,8,5,8,9,-8,9,-8,5,3,-4,-8,-4],cyan)
            c.restore()
        }
    }
    if(mode==="listen" || mode==="reminder"){
        for(let i=0;i<2;i++){
            let k=(age*1.4+i*0.5)%1
            c.save();c.globalAlpha=1-k
            curve(c,174+k*12,47,186+k*12,60,174+k*12,73,cyan,4)
            c.restore()
        }
    }
}

function draw(c,p,mode,t,age,blink,progress,image) {
    const color=({sleep:"#84afd2",think:"#c998ff",oops:"#ffb442",celebrate:"#64ffc0",listen:"#63ccff"})[mode]||cyan
    c.lineCap="round";c.lineJoin="round"
    oval(c,100,191,40+p.y*0.45,6,"#08112445")
    oval(c,100,190,31+p.y*0.45,3,"#00000044")
    c.save();c.translate(p.x,p.y)
    for(let side of [-1,1]) {
        if(image) armorLeg(c,image,p,side,t)
        else leg(c,p,side,t)
    }
    c.translate(100,149);c.rotate(p.lean*Math.PI/180);c.translate(-100,-149)
    if(image) armorChest(c,image,t)
    else {
        c.save(); c.translate(100,132); c.scale(.8,.88); c.translate(-100,-132)
        torso(c,color,t); c.restore()
    }
    const drawArm=side=>image?armorArm(c,image,p,side,mode,t):arm(c,p,side,mode,t)
    const raised=["search","listen","think"].includes(mode)
    if(mode!=="water")drawArm(-1)
    if(!raised)drawArm(1)
    face(c,p,mode,t,blink,color,image)
    if(mode==="water")drawArm(-1)
    if(raised)drawArm(1)
    effects(c,mode,t,age,progress)
    c.restore()
}
