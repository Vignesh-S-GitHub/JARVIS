// The skeleton uses a 200 x 210 artboard. Feet plant at y=189.
// Arms and legs have fixed segment lengths. Blend joint angles, not bitmaps.
const red = ["#ff9182","#f43939","#bb102b","#660e27"]
const gold = ["#fffbb6","#ffd660","#ec9225","#93401a"]
const steel = ["#8993ae","#40455e","#27283e","#111125"]
const ink = "#2b1020"
const cyan = "#55f6ff"

function pose(mode, t, age, look, lean) {
    const wave = Math.sin(t * 3.2), beat = Math.sin(t * 9)
    const p = {x:0, y:0, neck:wave*1.35, tilt:wave*1.5, lean:0,
        gaze:look.x, pitch:look.y, left:0.32, right:0.32, elbowL:-0.25, elbowR:-0.25,
        hipL:0.24, hipR:0.24, kneeL:-0.17, kneeR:-0.17, jets:0, open:0, palm:0}
    switch (mode) {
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
    case "dance":
    case "celebrate":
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
    case "drag":
    case "fly":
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
    c.translate(100+side*13,150)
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
    curve(c,-8,-4,-5,-7,2,-6,"#ffd0ab",2)
    c.restore()
}

function hand(c,open) {
    box(c,-10,-6,20,16,6,metal(c,steel,-6,16),ink)
    for(let i=-1;i<=1;i++){
        c.save();c.translate(i*6,5);c.rotate(-open*i*0.28)
        box(c,-3,0,6,5+open*7,3,metal(c,steel,0,10),ink)
        c.restore()
    }
    oval(c,-9,1,4,6,metal(c,steel,-5,12),ink)
    if(open>0.5)oval(c,0,1,4,4,cyan)
}

function arm(c,p,side,mode,t) {
    const shoulder=side<0?p.left:p.right, elbow=side<0?p.elbowL:p.elbowR
    c.save(); c.translate(100+side*29,120)
    c.rotate(-side*shoulder)
    box(c,-7,2,14,21,5,metal(c,steel,0,20),ink)
    oval(c,0,1,13,12,metal(c,red,-10,22),ink)
    oval(c,0,0,10,8,metal(c,gold,-8,16),ink)
    c.translate(0,20);c.rotate(-side*elbow)
    oval(c,0,0,8,8,metal(c,steel,-8,16),ink)
    box(c,-10,1,20,18,6,metal(c,red,1,18),ink)
    box(c,-10,12,20,6,3,metal(c,gold,12,6),ink)
    c.translate(0,22)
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
        hand(c,side<0 && mode==="wave"?0:p.palm)
    }
    c.restore()
}

function torso(c,color,t) {
    box(c,77,128,46,29,11,metal(c,steel,128,29),ink)
    polygon(c,[76,139,124,139,118,153,82,153],metal(c,red,139,14),ink)
    polygon(c,[67,111,133,111,124,137,100,145,76,137],metal(c,red,111,34),ink)
    curve(c,77,118,100,133,123,118,"#f7b545",4)
    polygon(c,[85,127,93,115,107,115,115,127,107,140,93,140],metal(c,gold,115,25),ink)
    polygon(c,[90,127,95,119,105,119,110,127,105,136,95,136],color,"#12304b")
    oval(c,100,127,5+Math.sin(t*5),5+Math.sin(t*5),"#ffffffb0")
}
function face(c,p,mode,t,blink,color) {
    c.save()
    c.translate(100+p.gaze*3,63+p.neck)
    c.rotate(p.tilt*Math.PI/180)
    for(let side of [-1,1]){
        oval(c,side*56,2,15,23,metal(c,red,-20,44),ink)
        oval(c,side*61,1,10,19,metal(c,gold,-18,38),ink)
        curve(c,side*64,-11,side*68,-5,side*67,2,"#fff7c8",2)
        if(mode==="focus") {
            box(c,side*66-6,-15,12,32,6,metal(c,steel,-15,32),ink)
            box(c,side*67-2,-8,4,15,2,cyan)
        }
    }
    const shell=metal(c,red,-49,99)
    c.beginPath()
    c.moveTo(-60,4)
    c.bezierCurveTo(-60,-33,-33,-49,0,-49)
    c.bezierCurveTo(33,-49,60,-33,60,4)
    c.bezierCurveTo(60,40,32,49,0,49)
    c.bezierCurveTo(-32,49,-60,40,-60,4)
    finish(c,shell,ink,2.6)
    curve(c,-47,-25,-34,-43,-8,-45,"#ffe3c7",3)
    curve(c,26,-39,42,-33,48,-22,"#ffb4a8",2)
    polygon(c,[-17,-46,-10,-29,10,-29,17,-46,0,-48],metal(c,gold,-48,20),"#942528")
    curve(c,-32,39,0,51,32,39,"#ff6765",2)
    c.translate(p.gaze*4,5+p.pitch*2)
    box(c,-53,-34,106,70,32,metal(c,["#ff696a","#711326","#731124","#ff5b52"],-34,70),ink)
    box(c,-50,-31,100,64,30,metal(c,["#283956","#101d3a","#071329","#142844"],-31,64),"#170f23")
    curve(c,-42,-15,-36,-27,-17,-27,"#6c88a6",2)
    curve(c,32,25,42,21,44,12,"#315477",2)
    c.translate(3.2*p.gaze,3*p.pitch)
    const happy=["wave","dance","celebrate","pet","stretch","water"].includes(mode)
    for(let side of [-1,1]){
        const x=side*22
        if(mode==="sleep" || blink){
            curve(c,x-10,0,x,7,x+10,0,color,4)
        }else if(happy){
            curve(c,x-10,2,x,-15,x+10,2,color,5)
            if(mode==="pet")oval(c,side*32,11,7,3,"#ff7499")
        }else{
            const h=mode==="focus"?7:mode==="curious" && side===1?14:11
            oval(c,x,-2,13,h+3,"#0cdfff35")
            oval(c,x,-2,9,h,"#155c99",color,3)
            oval(c,x+2*p.gaze,-2+2*p.pitch,5.8,h*0.7,"#03142f")
            oval(c,x-2+p.gaze,-5+p.pitch,3,3,"white")
            curve(c,x-6,-17+side*2,x,-21,x+7,-17-side*2,color,2)
        }
    }
    if(mode==="speak" || mode==="listen"){
        for(let i=-3;i<=3;i++) {
            let h=3+Math.abs(Math.sin(t*12+i*1.2))*11
            box(c,i*5-1.6,15-h/2,3.2,h,1.5,color)
        }
    }else if(mode==="oops" || mode==="drag" || mode==="sleep"){
        oval(c,0,15,4,3+Math.abs(Math.sin(t*3))*2,"#091526",color,2)
    }else if(mode==="think"){
        for(let i=-1;i<=1;i++) oval(c,i*8,14,2.7,2.7,Math.sin(t*5-i)>0?color:"#28617f")
    }else{
        curve(c,-10,12,0,happy?26:21,10,12,color,3.5)
    }
    c.restore()
}

function effects(c,mode,t,age,progress){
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

function draw(c,p,mode,t,age,blink,progress) {
    const color=({sleep:"#84afd2",think:"#c998ff",oops:"#ffb442",celebrate:"#64ffc0",listen:"#63ccff"})[mode]||cyan
    c.lineCap="round";c.lineJoin="round"
    oval(c,100,191,40+p.y*0.45,6,"#08112445")
    oval(c,100,190,31+p.y*0.45,3,"#00000044")
    c.save();c.translate(p.x,p.y)
    leg(c,p,-1,t);leg(c,p,1,t)
    c.translate(100,149);c.rotate(p.lean*Math.PI/180);c.translate(-100,-149)
    torso(c,color,t)
    if(mode!=="water")arm(c,p,-1,mode,t)
    if(!["search","listen","think"].includes(mode))arm(c,p,1,mode,t)
    face(c,p,mode,t,blink,color)
    if(mode==="water")arm(c,p,-1,mode,t)
    if(["search","listen","think"].includes(mode))arm(c,p,1,mode,t)
    effects(c,mode,t,age,progress)
    c.restore()
}
