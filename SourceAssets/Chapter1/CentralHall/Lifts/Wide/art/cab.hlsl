// Plane is authored in cm. Local X is screen right, local Y points down.
float2 q = Pos.xy * float2(.44,.158);
float aa = clamp(fwidth(q.x)*.6,.04,1.05);
int level = (int)round(Level);
float2 pt=q;
pt.x += level<0 ? (q.x<0 ? 4.95:-4.95):0;
int k=(level<0 && q.x<0)?9:abs(level);
int2 cell = int2(floor(pt / 1.61 + float2(2.5,3.5)));
int r=clamp(cell.y,0,6);
int c=clamp(cell.x,0,4);
int glyph[70]={
14,17,17,17,17,17,14, 4,12,20,4,4,4,31, 14,17,1,6,8,16,31, 30,1,1,14,1,1,30,
2,6,10,18,31,2,2, 31,16,16,30,1,1,30, 14,16,16,30,17,17,14, 31,1,2,4,8,8,8,
14,17,17,14,17,17,14, 30,17,17,30,17,17,30};
float ink = (abs(pt.x)<4.025 && abs(pt.y)<5.635) ? float((glyph[clamp(k,0,9)*7+r]>>(4-c))&1) : 0.;
float2 u=abs(frac(pt/1.61+.5)-.5)*1.61;
float dist=length(max(u-.49,0))-.26;
float emit=lerp(1.-smoothstep(-aa,aa,dist),.87,smoothstep(.24,.65,aa))*ink;
float side=q.x<0?1.:-1.;
float2 a=float2(abs(abs(q.x)-16.65),side*q.y);
float edge=max(abs(a.y-a.x+2.1)-1.38,a.x-4.55);
float arrow=1-smoothstep(-aa,aa,edge);
float lit=side*Dir>.5 ? 1.:0.;
float3 cyan=float3(.16,.78,1.);
float3 lamp=side>0?float3(.12,1.,.76):float3(1.,.51,.19);
float rule=1.-smoothstep(.08,.18+aa,abs(abs(q.x)-10.95));
float3 bg=float3(.46,1.53,2.78)*(1.+.42*exp(-.37*abs(q.y+4.7)));
return bg+rule*float3(9.,25.,36.)+emit*float3(.37,.83,1.)*Flux+arrow*lerp(cyan*68.0,lamp*Flux,lit);


