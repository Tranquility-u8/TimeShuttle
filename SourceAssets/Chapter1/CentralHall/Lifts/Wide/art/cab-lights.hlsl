bool cab = abs(Pos.x+100.)<15. && abs(Pos.y+11.)<3. && abs(Pos.z-119.)<22.;
float3 panel=Pos.z>275.?float3(520,774,845):float3(36,242,330);
if (!cab) return panel;
bool strip=Pos.z<108.;
float3 off=float3(6,22,30);
if (!strip && (Pos.z-123.)*To<0.) return off;
float3 active=strip ? float3(62,305,393) : float3(120,660,760);
return lerp(active,float3(1520,654,48),saturate(Picked));
