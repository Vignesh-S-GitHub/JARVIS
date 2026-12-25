// Offline animation baker. Run render.ps1 with PowerShell 7. No runtime dependency.
using System;
using System.IO;
using System.Collections.Generic;
using System.Threading.Tasks;
using System.Numerics;
using static System.MathF;
using V=System.Numerics.Vector3;
using M=System.Numerics.Matrix4x4;

public partial class Studio {
    const float deg=PI/180;
    static M T(float x,float y,float z)=>M.CreateTranslation(x,y,z);
    static M X(float d)=>M.CreateRotationX(d*deg);
    static M Y(float d)=>M.CreateRotationY(d*deg);
    static M Z(float d)=>M.CreateRotationZ(d*deg);
    static float sat(float a)=>Math.Clamp(a,0,1);
    static float pow(float a,float b)=>CopySign(Pow(Abs(a),b),a);
    static float ease(float x){x=sat(x);return x*x*(3-2*x);}
    static float sq(float x)=>x*x;
    struct Vertex {
        public V p,n;
        public Vertex(V p,V n){this.p=p;this.n=n;}
    }
    // Rounded plates use superellipsoids with analytic surface normals.
    static Vertex[] Mesh(int m,float e){
        var v=new Vertex[(m+1)*(2*m+1)];
        for(int i=0,k=0;i<=m;i++)for(int j=0;j<=2*m;j++,k++){
            float a=PI*(i/(float)m-.5f), b=PI*j/m;
            var u=new V(Cos(a)*Sin(b),Sin(a),Cos(a)*Cos(b));
            v[k]=new Vertex(new V(pow(u.X,e),pow(u.Y,e),pow(u.Z,e)),
                            new V(pow(u.X,2-e),pow(u.Y,2-e),pow(u.Z,2-e)));
        }
        return v;
    }
    static readonly int[] quality={7,12,22};
    static readonly float[] bevel={1,.8f,.54f,.3f};
    static readonly Vertex[][] meshes=BuildMeshes();
    static Vertex[][] BuildMeshes(){
        var lib=new List<Vertex[]>();
        foreach(int m in quality)foreach(float e in bevel)lib.Add(Mesh(m,e));
        return lib.ToArray();
    }
    readonly int size;
    readonly float zoom;
    readonly float[] z;
    readonly V[] normal;
    readonly int[] mat;
    readonly Vertex[] verts=new Vertex[2200];
    public Studio(int s){size=s;zoom=s/200f;z=new float[s*s];normal=new V[s*s];mat=new int[s*s];}
    void part(M tr,int material,float x,float y,float d,float w,float h,float l,int shape=1){
        if(Min(w,Min(h,l))<0.01f)return;
        M world=T(x,y,d)*tr;
        V scale=new V(w,h,l);
        int q=Max(w,Max(h,l))>30?2:Max(w,Max(h,l))>9?1:0;
        int stride=quality[q]*2+1;
        var mesh=meshes[q*4+shape];
        for(int i=0;i<mesh.Length;i++){
            V p=V.Transform(mesh[i].p*scale,world);
            p.X=(100+p.X)*zoom;p.Y=(200-p.Y)*zoom;
            V n=V.Normalize(V.TransformNormal(mesh[i].n/scale,world));
            verts[i]=new Vertex(p,n);
        }
        for(int i=stride;i<mesh.Length;i++){
            if(i%stride==0)continue;
            tri(i-stride-1,i-stride,i,material);
            tri(i-stride-1,i,i-1,material);
        }
    }
    void tri(int ia,int ib,int ic,int material){
        Vertex a=verts[ia],b=verts[ib],c=verts[ic];
        V u=b.p-a.p,v=c.p-a.p;
        float det=u.X*v.Y-u.Y*v.X;
        if(det>=-0.000001f)return;
        int x0=Math.Max(0,(int)Ceiling(Min(a.p.X,Min(b.p.X,c.p.X))));
        int x1=Math.Min(size-1,(int)Max(a.p.X,Max(b.p.X,c.p.X)));
        int y0=Math.Max(0,(int)Ceiling(Min(a.p.Y,Min(b.p.Y,c.p.Y))));
        int y1=Math.Min(size-1,(int)Max(a.p.Y,Max(b.p.Y,c.p.Y)));
        for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
            float dx=x-a.p.X,dy=y-a.p.Y;
            float f=(dx*v.Y-dy*v.X)/det,g=(dy*u.X-dx*u.Y)/det;
            if(f<-.0001f||g<-.0001f||f+g>1.0001f)continue;
            int i=y*size+x;
            float depth=a.p.Z+u.Z*f+v.Z*g;
            if(depth<=z[i])continue;
            V interpolated=a.n*(1-f-g)+b.n*f+c.n*g;
            if(material<0 && !covered(material,interpolated))continue;
            z[i]=depth;normal[i]=material<0?interpolated:V.Normalize(interpolated);mat[i]=material;
        }
    }
    // Directional studio lighting, two strip softboxes, edge bounce and contact shading.
    const int R=1,G=2,D=3,B=4,S=5,W=6,A=7,Blue=8,Glass=9,Ice=10,Pink=11,Orange=12,Green=13,Purple=14;
    static readonly V[] colors={V.Zero,new V(206,15,35),new V(247,165,53),new V(45,48,67),new V(9,15,34),new V(150,162,181),new V(223,237,245),new V(60,212,255),new V(21,114,205),new V(12,31,60),new V(105,251,255),new V(255,73,131),new V(255,181,38),new V(71,255,164),new V(183,133,255)};
    static readonly V key=V.Normalize(new V(-.5f,.82f,.52f));
    static readonly V strip=V.Normalize(new V(.9f,.4f,.2f));
    static float soft(float x,float k)=>1/(1+sq(x/k)*sq(x/k));
    static float light(V n,float x,float y,float w,float h)=>soft(n.X-x,w)*soft(n.Y-y,h);
    V shade(int i,int x,int y){
        int m=mat[i];V n=normal[i];
        if(m<0)return texel(m,n);
        if(m>=Ice)return colors[m]*pulse;
        V color=colors[m];
        float fres=sq(1-sat(n.Z));
        float ao=0;
        for(int a=0;a<8;a++) {
            int step=(int)(zoom*(a<4?2:6));
            int j=i+((a%4==0)?step:(a%4==1)?-step:(a%4==2)?step*size:-step*size);
            if(j>=0 && j<z.Length && z[j]>z[i]+2)ao+=.067f;
        }
        float spec=light(n,-.32f,.61f,.28f,.082f)+.47f*light(n,-.4f,.49f,.23f,.11f)
            +.9f*light(n,.87f,.12f,.07f,.39f)+.55f*light(n,-.9f,-.08f,.045f,.23f);
        float lambert=sat(.42f+.67f*V.Dot(n,key))+.4f*sat(V.Dot(n,strip));
        if(m==B) {
            color+=new V(15,26,50)*sat(n.Y+.1f);
            spec*=.32f;
        }
        else {
            float reflection=.21f*soft(n.Y+.58f,.1f);
            color*=.48f+.68f*lambert+reflection;
            if(m==G)color+=new V(63,60,54)*sq(sat(n.Y+.25f));
            if(m==D)spec*=.57f;
            if(m==R || m==G){
                float grain=((x*131+y*71+x*y*3)%23-11)*.29f;
                color+=new V(grain,grain,grain);
            }
        }
        V rim=V.Lerp(new V(255,135,108),new V(102,194,255),sat(.52f+n.X));
        color+=rim*(.62f*fres)+new V(255,236,225)*(spec*.58f+.28f*Pow(sat(V.Dot(n,key)),24));
        return color*(1-ao);
    }
    float pulse;
    byte[] pixels(){
        int s=size/2;
        var rgba=new byte[s*s*4];
        for(int y=0;y<s;y++)for(int x=0;x<s;x++){
            V color=V.Zero;int count=0;
            for(int j=0;j<4;j++){
                int i=(y*2+j/2)*size+x*2+j%2;
                if(mat[i]==0)continue;
                color+=shade(i,x,y);count++;
            }
            float alpha=count*.25f;
            color/=Max(1,count);
            V bloom=V.Zero;
            for(int n=0;n<16;n++){
                int j=(y*2+(n/4*2-3)*(int)zoom)*size+x*2+(n%4*2-3)*(int)zoom;
                if(j>=0 && j<mat.Length && mat[j]>=Ice) bloom+=colors[mat[j]]*.045f*pulse;
            }
            if(count>0)color+=bloom;
            else if(bloom.Y>0){alpha=Min(.55f,bloom.Y/300); color=V.Normalize(bloom)*310;}
            else{
                float shadow=1-sq((x*2/zoom-100)/44)-sq((y*2/zoom-188)/6);
                alpha=.34f*sat(shadow);
            }
            exhaust(ref color,ref alpha,x,y);
            int k=4*(y*s+x);
            rgba[k]=(byte)Math.Clamp(color.X,0,255);rgba[k+1]=(byte)Math.Clamp(color.Y,0,255);
            rgba[k+2]=(byte)Math.Clamp(color.Z,0,255);rgba[k+3]=(byte)(255*alpha);
        }
        return rgba;
    }
    void link(V a,V b,M tr,int m,float width,float depth=0,int shape=1){
        var v=b-a;
        var axis=V.Normalize(v);
        var r=V.Normalize(V.Cross(axis,Abs(axis.Z)>.98f?V.UnitY:V.UnitZ));
        var d=V.Cross(r,axis);var p=(a+b)/2;
        M frame=new M(r.X,r.Y,r.Z,0,axis.X,axis.Y,axis.Z,0,d.X,d.Y,d.Z,0,p.X,p.Y,p.Z,1);
        part(frame*tr,m,0,0,0,width,v.Length()*.5f+width*.32f,depth>0?depth:width,shape);
    }
    void ball(M tr,int m,V p,float r)=>part(tr,m,p.X,p.Y,p.Z,r,r,r,0);
    static V joint(V start,V end,V bend,float length){
        var delta=end-start;
        var unit=V.Normalize(delta);
        var axis=V.Normalize(bend-V.Dot(bend,unit)*unit);
        return (start+end)*.5f+axis*Sqrt(Max(0,length*length-delta.LengthSquared()*.25f));
    }
    public static void Bake(string clip,int frames,int resolution,string dest){
        var output=new byte[frames][];
        Parallel.For(0,frames,new ParallelOptions{MaxDegreeOfParallelism=6},i=>{
            var renderer=new Studio(resolution*2);
            renderer.render(clip,i/(float)frames);
            output[i]=renderer.pixels();
        });
        using(var file=File.Create(dest)) foreach(var data in output)file.Write(data);
    }
}
