Shader "Hidden/5AT127ReviewConversion" {
 Properties { _MainTex("Source",2D)="white"{} _Kind("Kind",Float)=0 _Gloss("Gloss",Float)=1 }
 SubShader { Cull Off ZWrite Off ZTest Always Pass { CGPROGRAM
 #pragma vertex vert_img
 #pragma fragment frag
 #include "UnityCG.cginc"
 sampler2D _MainTex;float _Kind,_Gloss;
 fixed4 frag(v2f_img i):SV_Target {fixed4 c=tex2D(_MainTex,i.uv);if(_Kind>1.5)return fixed4(0,1-c.a*_Gloss,c.r,1);if(_Kind>.5){half3 n=UnpackNormal(c);return fixed4(n*.5+.5,1);}return c;}
 ENDCG } } }
