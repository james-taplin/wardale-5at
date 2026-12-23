using System;
using Wardale5AT;
class HotRelight131 {
 static int count,fail;
 static void Check(bool ok,string name){count++;if(!ok)fail++;Console.WriteLine((ok?"PASS ":"FAIL ")+name);}
 static BurnerLogic.Inputs Input(){return new BurnerLogic.Inputs{MainPower=true,AuxPower=true,ChargeMJ=1,FuelMaster=1,FuelLitres=100,PressureAbs=21,SteamQuality=1,AtomiserControl=1,MainFuel=.3f,WaterLevel=.8f,MinimumWaterLevel=.6f,TemperatureC=215,CombustionAir=6,ExhaustAir=6,ForwardSpeed=60f/3.6f,StartupSetting=1};}
 static void Run(BurnerLogic l,ref BurnerLogic.Inputs i,float time){for(int n=0;n<(int)(time/.02f);n++)l.Tick(.02f,i);}
 static int Main(){
  var input=Input();var l=new BurnerLogic();input.Request=true;l.Tick(.02f,input);input.Request=false;Run(l,ref input,2.5f);
  Check(l.Phase==BurnerPhase.IgnitionTrial&&l.Ignite&&l.StarterRun,"hot fan-off relight uses genuine exhaust airflow");
  input.FlameOn=true;input.Combustion=.3f;input.MainFeed=.3f;Run(l,ref input,2);
  Check(l.MainEnable&&l.MainProven,"fan-off hot ignition proves main feed");input.Request=true;l.Tick(.02f,input);input.Request=false;Run(l,ref input,3);
  Check(l.Phase==BurnerPhase.Off&&l.MainEnable&&!l.Extinguish,"starter off leaves steam main supported without fans");
  foreach(string fault in new[]{"air","cold","atomiser","fuel","battery","water"}){
   input=Input();if(fault=="air")input.CombustionAir=0;if(fault=="cold")input.PressureAbs=1;if(fault=="atomiser")input.AtomiserControl=0;if(fault=="fuel")input.FuelMaster=0;if(fault=="battery")input.ChargeMJ=0;if(fault=="water")input.WaterLevel=.5f;
   l=new BurnerLogic();input.Request=true;l.Tick(.02f,input);input.Request=false;bool grants=l.Ignite||l.StarterRun;for(int n=0;n<600;n++){l.Tick(.02f,input);grants|=l.Ignite||l.StarterRun;}
   Check(!grants&&l.Phase==BurnerPhase.Lockout,"no unsafe fan-off relight with missing "+fault);
  }
  input=Input();input.CombustionAir=.1f;l=new BurnerLogic();input.Request=true;l.Tick(.02f,input);input.Request=false;Run(l,ref input,12);Check(!l.Ignite&&!l.StarterRun,"speed alone never invents airflow");
  Console.WriteLine("checks="+count+" failures="+fail);return fail==0?0:1;
 }
}
