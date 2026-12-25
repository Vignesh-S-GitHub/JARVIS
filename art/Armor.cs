public partial class Studio {
    // World coordinates use Y up, +Z toward the viewer. Left and right
    // share mirrored hard parts but receive independent wrist and foot targets.
    void body(M tr,int glow){
        part(tr,D,0,65,0,21,25,14);
        part(tr,R,0,77,0,25,17,15,1);
        part(tr,G,0,52,8,10,6,11,1);
        part(tr,R,0,55,0,22,7,13,2);
        part(tr,D,0,94,0,14,11,11,2);
        for(int side=-1;side<=1;side+=2){
            link(new V(side*6,76,17),new V(side*22,84,13),tr,G,4,3,2);
            link(new V(side*9,68,12),new V(side*21,76,11),tr,R,6,5);
            part(tr,D,side*16,77,-17,9,16,8,2);
        }
        shell(T(0,75,13)*tr,Chest,651,688,145,110,24,18.3f,12,18);
    }
    void trShoulder(M tr,V a,int side){
        var pauldron=Z(-side*22)*T(a.X,a.Y,a.Z)*tr;
        part(pauldron,R,0,1,0,12,11,12);
        part(pauldron,G,0,-3,3,12,6,10);
        part(pauldron,R,0,2,3,12,8,10);
    }
    void arm(M tr,int side,V target,float spread,int gesture) {
        var a=new V(side*29,80,0);
        var delta=target-a;
        if(delta.Length()>39)target=a+39*V.Normalize(delta);
        var b=joint(a,target,new V(side*.85f,-1,-.4f),20);
        link(a,b,tr,D,7);
        ball(tr,D,a,11);
        trShoulder(tr,a,side);

        ball(tr,S,b,7);
        link(b,target,tr,D,7);
        link(V.Lerp(b,target,.16f),V.Lerp(b,target,.78f),tr,R,9,9,2);
        link(V.Lerp(b,target,.65f),V.Lerp(b,target,.88f),tr,R,8,8,2);
        link(V.Lerp(b,target,.18f)+vec(0,0,7),V.Lerp(b,target,.57f)+vec(0,0,7),tr,G,3.2f,3,2);
        float angle=Atan2(target.X-b.X,b.Y-target.Y)/deg;
        M palm=Z(angle)*T(target.X,target.Y,target.Z)*tr;
        part(palm,D,0,-4,0,9,7,6,1);
        part(palm,D,0,-4,3,8,5,4,1);
        if(gesture==2)link(new V(-6,0,0),new V(-9,13,2),palm,G,3.6f);

        for(int i=-1;i<=1;i++) {
            float extension=gesture==1?1:spread;
            var finger=X(25*(1-extension))*Z(i*17*extension)*T(i*5.8f,-7,0)*palm;
            part(finger,D,0,-3,1,2.8f,3.7f,3.2f,1);
            part(finger,D,0,-7.2f-extension*2,1.4f,2.68f,3.6f+extension-Abs(i)*.6f,2.9f,1);
        }
        link(new V(-side*7,-2,2),new V(-side*(9+spread*4),-6,4),palm,D,3);
    }
    void foot(M tr,int side,V a,V heel,float pitch,float jets){
        var k=joint(a,heel,new V(side*.35f,0,1),18.5f);
        link(a,k,tr,D,9);link(V.Lerp(a,k,.14f),V.Lerp(a,k,.7f),tr,R,10);
        ball(tr,D,k,8);
        part(tr,G,k.X,k.Y-3,k.Z+6,7,4,4,1);
        link(k,heel,tr,D,9);
        link(V.Lerp(k,heel,.27f),heel,tr,R,11,10,2);
        M boot=X(pitch)*Y(side*7)*T(heel.X,heel.Y,heel.Z)*tr;
        part(boot,R,0,4,2,15,10,15,1);
        part(boot,G,0,-4,2,14.7f,5.3f,14,2);
        part(boot,D,0,-8,2,12,3,13,1);
        part(boot,Ice,0,-9,4,9,2,10,0);
        shell(T(0,2,10)*boot,Boot,500,1007,103,87,16,13.7f,10,18);
        nozzle(boot,jets);
    }
}
