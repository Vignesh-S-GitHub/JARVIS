public partial class Studio {
    // Camera-projected texture coordinates on convex shells. The original
    // 1254 square portrait is the material atlas, not a composited sprite.
    static byte[] texture;
    public static void Load(string path){
        texture=File.ReadAllBytes(path);
        if(texture.Length!=1254*1254*4)throw new InvalidDataException("Unexpected portrait size.");
    }
    const int Visor=-1,Chest=-2,Boot=-3;
    float eyelid,eyeOffset;
    int lightColor;
    string expression;
    // Silhouette seam between the chin and pauldrons in atlas space.
    static readonly int[] chin={0,470,280,501,360,545,419,564,505,580,590,586,707,585,783,568,858,528,930,462,970,407,1254,405};
    static float boundary(float u){
        for(int i=2;i<chin.Length;i+=2)if(u<=chin[i])
            return chin[i-1]+(u-chin[i-2])*(chin[i+1]-chin[i-1])/(chin[i]-chin[i-2]);
        return 405;
    }
    static int pixel(float x,float y)=>4*(Math.Clamp((int)y,0,1253)*1254+Math.Clamp((int)x,0,1253));
    static V sample(float x,float y){
        int i=pixel(x,y);
        return new V(texture[i],texture[i+1],texture[i+2]);
    }
    bool covered(int m,V uv){
        float u=uv.X,v=uv.Y;
        if(texture[pixel(u,v)+3]<140)return false;
        if(m==Visor)return v<boundary(u);
        if(m==Chest)return v>boundary(u)-6 && Abs(u-650)<(v<700?139:139-(v-700)*.5f);
        if(m==Boot)return v>927 && v<1092;
        return true;
    }
    V texel(int m,V uv){
        float x=uv.X,y=uv.Y;
        V rgb=sample(x,y);
        if(m==Visor){
            bool right=x>660;
            float ex=x-(right?795:520),ey=y-(right?326:363)+ex*.18f;
            if(Abs(ex)<126 && Abs(ey)<84){
                float amount=1-ease((Abs(ex)-98)/28);
                amount*=1-ease((Abs(ey)-59)/23);
                float lid=Max(.095f,eyelid);
                float u=ex-eyeOffset,v=ey/lid;
                if(expression=="closed")v=-ey;
                V emit=sample((right?795:520)+u,(right?326:363)+v-u*.18f);
                if(Abs(v)>71||Abs(u)>109)emit=new V(10,20,43);
                if(emit.Y>65 && lightColor!=Ice)emit=V.Lerp(emit,colors[lightColor],.65f);
                rgb=V.Lerp(rgb,emit*pulse,amount);
            }
        }
        if(m==Chest && Abs(x-660)<43 && Abs(y-688)<42 && rgb.Z>160)
            rgb=V.Lerp(rgb,colors[lightColor],.25f)*pulse;
        return rgb*(.96f+.04f*uv.Z);
    }
    void shell(M frame,int material,float cx,float cy,float w,float h,float rx,float ry,float depth,int steps=30){
        // Surface normals face outwards. Back-facing triangles are culled by tri().
        int stride=steps+1;
        for(int j=0;j<=steps;j++)for(int i=0;i<=steps;i++){
            float u=i*2f/steps-1,v=j*2f/steps-1;
            float bulge=Sqrt(Max(.015f,1-.83f*u*u-.81f*v*v));
            V p=V.Transform(new V(u*rx,v*ry,depth*bulge),frame);
            p.X=(100+p.X)*zoom;p.Y=(200-p.Y)*zoom;
            verts[j*stride+i]=new Vertex(p,new V(cx+u*w,cy-v*h,bulge));
        }
        for(int j=1;j<=steps;j++)for(int i=1;i<=steps;i++){
            int k=j*stride+i;
            tri(k-stride-1,k-stride,k,material);
            tri(k-stride-1,k,k-1,material);
        }
    }
    void portrait(M head,int glow,float blink,float gaze,string mood,float mouth){
        eyelid=blink;eyeOffset=gaze*4;lightColor=glow;expression=mood;
        // Rear dome is revealed on the far side during turns.
        part(head,R,0,1,-3,53,39,35,1);
        shell(head,Visor,608,296,424,296,69.3f,48.4f,42,44);
        if(mood=="audio"){
            for(int i=-3;i<=3;i++)part(head,Ice,10+i*4,-23,40,1.1f,1.3f+Abs(Sin(mouth+i*2))*4,2);
        }else if(mood=="dots"){
            for(int i=-1;i<=1;i++)ball(head,glow,new V(10+i*6,-22+2*Sin(mouth-i*1.4f),41),2);
        }else if(mood=="pet"){
            for(int i=-1;i<=1;i+=2)part(head,Pink,10+i*28,-19+4*i,36,4.8f,1.6f,2);
        }else if(mood=="oops"){
            part(head,glow,10,-20,43,2,3,2);
        }
    }
    // Each nozzle has a separate origin, direction and time-dependent plume length.
    struct Jet {public V origin,axis;public float length;}
    readonly List<Jet> flames=new List<Jet>();
    void nozzle(M boot,float length){
        if(length<.1f)return;
        V start=V.Transform(new V(0,-8,4),boot);
        V down=V.TransformNormal(new V(0,-1,0),boot);
        flames.Add(new Jet{origin=start,axis=V.Normalize(new V(down.X,down.Y,0)),length=length});
    }
    void exhaust(ref V color,ref float alpha,int x,int y){
        if(flames.Count==0)return;
        var point=new V(x*2/zoom-100,200-y*2/zoom,0);
        foreach(var f in flames){
            V v=point-f.origin;
            float distance=V.Dot(v,f.axis);
            if(distance<0 || distance>f.length)continue;
            float fraction=sat(distance/f.length);
            float across=Abs(v.X*f.axis.Y-v.Y*f.axis.X);
            float width=8.5f*(1-.91f*fraction);
            if(across>width*2.2f || across>11)continue;
            float glow=Exp(-sq(across/(width*1.15f)))*(1-fraction)*(1-ease((across-7)/4));
            float core=1-ease((across/width-.26f)/.76f);
            float strength=sat(core*1.35f+glow*.85f)*(1-ease((fraction-.65f)/.35f));
            float white=sat(1.25f-1.6f*fraction-across/width*1.65f);
            V plasma=V.Lerp(new V(0,183+64*core,255),new V(242,255,255),white);
            float combined=alpha+(1-alpha)*strength;
            if(combined>0)color=(color*alpha+(1-alpha)*strength*plasma)/combined;
            color+=new V(0,56,77)*glow*alpha;
            alpha=combined;
        }
    }
}
