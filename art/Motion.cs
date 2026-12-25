public partial class Studio {
    static V vec(float x,float y,float z)=>new V(x,y,z);
    void render(string clip,float t){
        Array.Fill(z,-1000f);
        float a=t*2*PI,s=Sin(a),c=Cos(a),q=Sin(a*2),b=Sin(a*3);
        // Approach a pose with anticipation and let the wrist settle after the shoulder.
        float move=ease(t*5)*ease((1-t)*5);
        float follow=ease((t-.04f)*5)*ease((1-t)*7);
        float turn=0,roll=0,nod=-2,yaw=0,lean=0,up=0,step=0,slide=0,jets=0,hip=0;
        float mouth=0,spread=.1f,gaze=1.4f,blink=1-.93f*sat(1-Abs(t-.71f)*24);
        string face="normal";
        int glow=Ice,gesture=0;
        V l=vec(-44,48,8),r=vec(42,48,10);
        V left=vec(-16,20,0),right=vec(16,20,0);
        pulse=.97f+.06f*s;
        float breath=.85f*s;
        float pitchL=0,pitchR=0;
        switch(clip) {
        case "idle":
            face="smile";
            yaw=s*4; roll=-3*c; lean=1.8f*s; gaze=1.2f+1.5f*q;
            l+=vec(1.4f*c,0,1.3f*s);r=vec(55+s*2,91+2*q,11);gesture=1; break;
        case "blink":
            blink=1-.92f*(sat(1-Abs(t-.36f)*9)+sat(1-Abs(t-.65f)*10));nod=5*move;break;
        case "look":
            yaw=17*s;turn+=4*s;gaze=3*Sin(a+.34f);nod=3*c;break;
        case "left":case "right":
            float sign=clip=="left"?-1:1;
            turn=6*sign;yaw=sign*10;roll=sign*4;gaze=sign*3;nod=2*s;break;
        case "curious":
            roll=move*(-17+3*q);nod=move*(-8+4*s);yaw=move*14;gaze=2*move;
            r=V.Lerp(r,vec(29,69,23),follow);face="wide";break;
        case "wave":
            face="smile"; gesture=1;roll=-7*move;lean=4*move;
            r=V.Lerp(r,vec(61+4*b,91+6*q,13),move);spread=follow;break;
        case "fly":
            turn=-19+4*s;lean=9;nod=-10;face="smile";up=10+2*s;jets=14+b;
            l=vec(-40,83,32);r=vec(48,59,-20);right+=vec(0,10,-15);pitchR=36;break;
        case "takeoff":case "land":
            float phase=clip=="takeoff"?t:1-t;
            float lift=ease((phase-.27f)*1.7f);
            up=lift*12;hip=-7*sat(1-Abs(phase-.24f)*5);jets=lift*15;
            l.X-=lift*16;r.X+=lift*17;nod=-lift*9;roll=lift*4;break;
        case "sleep":case "quiet":
            face="closed";glow=clip=="quiet"?Purple:Ice;pulse=.54f+s*.16f;
            hip=-11;nod=12+s*2;roll=-9; yaw=-6;
            l=vec(-13,54,21);r=vec(13,55,22);left.Z=right.Z=12;break;
        case "wake":
            hip=-10*(1-ease(t*4));nod=11-11*ease(t*4)-11*move;roll=s*7;face=t<.2?"closed":"smile";
            l=V.Lerp(l,vec(-57,96,12),move);r=V.Lerp(r,vec(57,90,12),follow);break;
        case "drag":
            up=10+2*q; lean=6*s;turn=-2+7*c;face="wide";jets=12+3*b;
            left+=vec(-3,6+5*s,6);right+=vec(4,6-5*s,-5);
            l=vec(-55,64+4*q,10);r=vec(55,66-6*q,12);spread=.9f;break;
        case "celebrate":case "focusDone":
            float hop=Max(0,Sin(PI*(t-.18f)/.58f));
            up=13*hop;hip=-6*sq(sat(1-Abs(t-.15f)*9))-3*sat(1-Abs(t-.8f)*11);
            face="smile";roll=8*s;glow=Green;spread=.9f;
            l=V.Lerp(l,vec(-57,96,13),move);r=V.Lerp(r,vec(56,99,11),follow);
            right.Y+=hop*8;pitchR=-hop*18;jets=hop*11;
            if(clip=="focusDone"){turn+=22*s;lean=8*hop;}
            break;
        case "listen":
            glow=Ice;roll=-8+q*2;nod=-2+q*2; yaw=10;gaze=2;
            r=vec(59,103+1.5f*s,10);break;
        case "think":
            face="dots";glow=Purple;mouth=2*a;nod=-7+2*c;roll=8;gaze=-2+2*s;
            r=vec(13,91+1.2f*q,28);l=vec(-6,68,25);break;
        case "speak":
            face="audio";mouth=5*a;nod=q*3;roll=s*4;gaze=1;
            r=vec(47+3*s,72+9*s,24);l=vec(-38,55+4*q,15);spread=.65f;break;
        case "search":
            r=vec(35+9*s,98+2*c,36);yaw=12*s;nod=5*c;gaze=2+2*s;break;
        case "read":
            l=vec(-22,74,28);r=vec(22,74,28);nod=12+2*q;gaze=3*s;yaw=s*6;break;
        case "process":
        case "download":
            nod=9+q*3; yaw=5*s; l=vec(-22,67+2*q,27);r=vec(23,68+3*b,27);
            glow=clip=="process"?Purple:Ice;break;
        case "success":
            face="smile"; glow=Green;gesture=2;r=V.Lerp(r,vec(45,83,27),move);nod=move*6*q;break;
        case "oops":
            face="oops";glow=Orange;roll=move*12;mouth=1;
            l=V.Lerp(l,vec(-57,78,15),move);r=V.Lerp(r,vec(55,77,19),follow);break;
        case "load":
            pulse=.35f+.7f*sq(Sin(PI*t));yaw=move*8;nod=8-15*move;
            l=vec(-25,70,25);r=vec(28,70,26);break;
        case "wait":
            nod=1+3*q;roll=2*c;gaze=s*3;
            l=vec(-12,58,23);r=vec(10,58,24);right.Y+=2*Max(0,b);break;
        case "water":
            face="smile";turn=4;roll=4*s;nod=3*c;
            l=vec(-37,73+12*move,29);r=vec(28,62,16);break;
        case "break":
            face="smile";r=V.Lerp(r,vec(62,87,12),move);l=V.Lerp(l,vec(-57,72,20),follow);
            lean=7*s; hip=-3*move;spread=.8f;break;
        case "eyes":
            face=t>.17f&&t<.84f?"closed":"normal";l=vec(-30,86+5*move,29);
            r=vec(31,85+6*move,28);nod=5*move;break;
        case "posture":
            hip=-6+6*move;nod=11-19*move;lean=-4+4*move;turn=-17+17*move;
            r=vec(32,61,-10);l=vec(-32,61,-10);breath=3*move;break;
        case "walk":
            turn=19;step=11*s;hip=-3+2*Abs(c);yaw=-8;
            left+=vec(0,8*Max(0,c),step);right+=vec(0,8*Max(0,-c),-step);
            pitchL=-16*Max(0,c);pitchR=-16*Max(0,-c);
            l=vec(-34,50,-step*1.65f);r=vec(34,50,step*1.65f);break;
        case "stretch":
            lean=10*s;roll=5*s;face="smile";
            l=V.Lerp(l,vec(-58,95,12),move);r=V.Lerp(r,vec(58,95,12),follow);spread=1;break;
        case "lunch":
            yaw=6*s;nod=8+3*q;face="smile";l=vec(-20,68,27);r=vec(20,68,27);break;
        case "yawn":
            face="wide";mouth=3*move;blink=1-.94f*move;
            nod=-10*move;roll=-5*move;r=V.Lerp(r,vec(14,97,33),follow);break;
        case "focus":
            nod=7+2*q;roll=2*s;gaze=2*s;
            l=vec(-17,62+3*b,26);r=vec(16,62-3*b,26);break;
        case "low":
            pulse=.65f+.18f*c;hip=-7;face="closed";glow=Orange;nod=11;roll=-8+3*s;
            r=vec(38,55,22);break;
        case "charge":
            pulse=.85f+.18f*q;glow=Green;up=6+4*s;jets=10+3*s;face="smile";nod=-6;
            l.X=-47;r.X=47;break;
        case "hot":
            face="wide";glow=Orange;mouth=2;lean=3*s;nod=-3;
            r=vec(54,84+9*b,20);spread=1;break;
        case "offline":
            face="oops";glow=Orange;yaw=20*s;roll=4*c;r=vec(44,67,23);break;
        case "timer":
            gaze=3;nod=7+3*move;r=vec(42,81+4*s,26);l=vec(-15,67,24);break;
        case "startup":
            pulse=.3f+.7f*ease(t*3);nod=14-17*ease(t*3);face=t<.24?"closed":"smile";
            turn=-15+15*ease(t*3);gesture=1;r=V.Lerp(r,vec(61,91+4*b,14),follow);break;
        case "exit":
            pulse=1-.72f*ease((t-.52f)*2);face=t<.6?"smile":"closed";
            hip=-8*ease(t);nod=11*ease(t);l=V.Lerp(l,vec(-60,93+4*b,13),move);spread=1;break;
        case "pet":
            face="pet";roll=q*7;nod=5+3*b;hip=-2+2*q;
            l=vec(-9,66,24);r=vec(9,66,24);break;
        case "dance":
            face="smile";lean=9*q;roll=-11*q;hip=-4+3*Abs(q);
            l=vec(-52,75+22*q,15);r=vec(52,75-22*q,15);slide=7*q;spread=.96f;
            left.Y+=10*Max(0,q);right.Y+=10*Max(0,-q);break;
        case "reminder":
            glow=Orange;roll=3*q;gesture=1;nod=4*s;
            r=vec(62,86+6*b,13);l=vec(-34,58,14);break;
        default: throw new ArgumentException(clip);
        }
        bool grounded=clip=="walk"||clip=="sleep"||clip=="quiet"||clip=="low"||clip=="posture";
        float hover=grounded?0:1;
        if(clip=="land"||clip=="takeoff"){hover=up/12;up=0;}
        if(clip=="startup"||clip=="wake")hover=ease(t*2.5f);
        if(clip=="exit"||clip=="yawn")hover=1-ease(t*1.65f);
        up=up*.35f+hover*(13+1.4f*s);
        jets=hover*(25+1.35f*Sin(5*a)+1.2f*Sin(7*a)+jets*.45f);
        var world=Y(turn)*T(0,up,0)*X(2)*T(0,-100,0)*M.CreateScale(.90f)*T(0,100,0);
        var pelvis=T(slide,hip,0)*world;
        var trunk=T(0,-54,0)*Z(lean)*T(0,54,0)*pelvis;
        var head=Z(roll)*X(nod)*Y(yaw)*T(-2,138+breath,0)*trunk;
        body(trunk,glow);
        portrait(head,glow,blink,gaze,face,mouth);
        arm(trunk,-1,l,spread,0);arm(trunk,1,r,spread,gesture);
        foot(world,-1,vec(-13+slide,54+hip,0),left,pitchL,jets*(1+.065f*Sin(a*6)));
        foot(world,1,vec(13+slide,54+hip,0),right,pitchR,jets*(1+.05f*Cos(a*5)));
        props(clip,trunk,head,l,r,a);
    }
    void props(string clip,M tr,M head,V l,V r,float a){
        float s=Sin(a),c=Cos(a);
        void ring(M frame,int m,float radius,float thickness,float arc=2*PI,float start=0){
            V point(float v)=>vec(radius*Cos(v),radius*Sin(v),0);
            int n=(int)(24*arc/(2*PI))+1;
            for(int i=0;i<n;i++)link(point(start+i*arc/n),point(start+(i+1)*arc/n),frame,m,thickness);
        }
        void flash(float x,float y,int m,float size){
            if(size<.5f)return;
            part(M.Identity,m,x,y,80,size,size*.2f,.8f);
            part(M.Identity,m,x,y,80,size*.23f,size*1.4f,.8f);
        }
        switch(clip){
        case "listen":case "reminder":
            for(int j=0;j<2;j++)ring(T(59,0,10)*head,clip=="listen"?Ice:Orange,13+6*j+3*s,1.6f,1.7f,-.85f);
            break;
        case "search":
            var lens=T(r.X-11,r.Y+22,58)*tr;
            link(r,vec(r.X,r.Y+9,55),tr,D,4);
            ring(lens,G,16,2.8f);ring(lens,Ice,13,1.2f,1.2f,.9f);
            break;
        case "water":
            M bottle=Z(6+8*s)*T(l.X-4,l.Y+2,l.Z+6)*tr;
            part(bottle,Blue,0,0,0,10,17,9,2);part(bottle,W,0,18,0,7,4,7,3);
            part(bottle,A,0,-1,0,10.4f,7,9.4f,3);part(bottle,Ice,-4,1,9,1,8,1);
            part(bottle,D,9,-4,5,5,7,5);
            break;
        case "read":
            for(int j=-1;j<=1;j+=2){
                var page=Y(-j*22)*T(j*13,73,36)*tr;
                part(page,Blue,0,0,0,14,17,2,3);
                part(page,W,0,1,-1,13,17,2,3);
                for(int k=0;k<3;k++)part(page,A,0,6-k*4,2,9,.7f,1);
            }
            break;
        case "lunch":
            part(tr,G,0,71,36,22,10,10,3);part(tr,R,0,80,36,23,4,11,3);
            part(tr,S,0,76,47,5,4,2,2);
            break;
        case "focus":
            for(int j=-1;j<=1;j+=2){
                part(head,D,j*58,0,0,9,22,18);
                part(head,Ice,j*63,0,0,6,16,13);
                part(head,D,j*66,0,0,5,13,12);
            }
            ring(T(0,-7,0)*head,D,56,3,.94f*PI,.03f*PI);
            part(tr,Glass,0,62,36,26,14,2,2);part(tr,Ice,0,62,39,4,4,1);
            break;
        case "download":case "process":
            var tab=T(0,68,35)*tr;
            part(tab,S,0,0,0,24,15,3,2);part(tab,B,0,0,2,23,14,3,2);
            if(clip=="process")ring(T(0,0,6)*tab,Purple,8,2,4.2f,-2*a);
            else{
                var arrow=T(0,3*s,6)*tab;
                link(vec(0,8,0),vec(0,-6,0),arrow,Ice,2);
                for(int i=-1;i<=1;i+=2)link(vec(i*7,1,0),vec(0,-6,0),arrow,Ice,2);
                part(tab,A,0,-10,6,13,.9f,1);
            }
            break;
        case "load":ring(T(0,75,29)*tr,Ice,15,1.8f,4.6f,-a);break;
        case "low":case "charge":
            var batt=T(49,68+3*s,39)*tr;
            part(batt,D,0,0,0,15,9,3,2);part(batt,S,16,0,0,2,4,2);
            for(int j=0;j<(clip=="low"?1:2+(int)(1.9f+1.9f*s));j++)part(batt,clip=="low"?Orange:Green,-10+5*j,0,3,2,6,2,2);
            break;
        case "timer":
            var clock=T(r.X,r.Y+7,38)*tr;
            part(clock,B,0,0,0,15,15,4,0);ring(T(0,0,3)*clock,G,14,2);
            link(vec(0,0,6),vec(0,10,6),clock,W,1.6f);
            link(vec(0,0,6),vec(9*s,9*c,6),clock,Ice,2);break;
        case "offline":
            var wifi=T(46,78,32)*tr;
            for(int k=0;k<3;k++)ring(wifi,Ice,5+6*k,1.7f,1.8f,.67f);
            link(vec(-14,-2,3),vec(14,21,3),wifi,Pink,2.5f);break;
        case "hot":
            for(int k=0;k<3;k++){
                var line=T(55+8*k,148+3*Sin(2*a+k),50);
                for(int j=0;j<6;j++)link(vec(2*Sin(a+j),j*4,0),vec(2*Sin(a+j+1),j*4+4,0),line,Orange,1.25f);
            }break;
        case "sleep":case "yawn":case "quiet":
            for(int i=0;i<2;i++){
                var zed=T(62+i*13,146+i*19+4*s,50);
                link(vec(-5,5,0),vec(5,5,0),zed,Ice,1.6f);
                link(vec(5,5,0),vec(-5,-5,0),zed,Ice,1.6f);
                link(vec(-5,-5,0),vec(5,-5,0),zed,Ice,1.6f);
            }break;
        case "success":case "focusDone":
            var mark=T(53,96+4*s,49);
            link(vec(-9,0,0),vec(-2,-7,0),mark,Green,3);link(vec(-2,-7,0),vec(12,9,0),mark,Green,3);break;
        case "pet":
            var heart=Z(-14)*T(68,158+6*s,60);
            for(int j=-1;j<=1;j+=2)part(Z(-j*40)*T(j*3,0,0)*heart,Pink,0,0,0,5.5f,10,4);
            break;
        case "celebrate":case "dance":case "startup":
            for(int j=0;j<6;j++)flash((j%2==0?-1:1)*(65+9*Sin(a+j)),53+j*22,j%2==0?Ice:Orange,6*Abs(Sin(a+j)));
            break;
        }
    }
}
