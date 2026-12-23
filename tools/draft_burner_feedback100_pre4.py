"""Original deterministic starting-burner Foley and flame beds, mono48k PCM16.

No recordings, fan assets, whistle, chuffs or existing accepted motor files are edited.
This is sound design, not an acoustic prediction of an actual 5AT burner.
"""
from pathlib import Path
import hashlib
import json
import wave
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'audio_work/100_pre4_burner'
RATE=48000
RNG=np.random.default_rng(51004)


def noise(seconds, seed, bands):
    n=round(seconds*RATE)
    rng=np.random.default_rng(seed)
    spectrum=np.fft.rfft(rng.normal(size=n))
    f=np.fft.rfftfreq(n,1/RATE)
    weight=np.zeros_like(f)
    for centre,width,gain in bands:
        weight+=gain*np.exp(-.5*((f-centre)/width)**2)
    weight[0]=0
    # Avoid ultrasonic energy and preserve continuous derivatives at loop joins.
    weight*=np.exp(-(f/13500)**8)
    x=np.fft.irfft(spectrum*weight,n)
    return x/max(np.std(x),1e-12)


def hit(seconds,seed,mass=1):
    """Short aperiodic steel/chassis contact, no tuned note or falling pitch."""
    t=np.arange(round(seconds*RATE))/RATE
    grain=noise(seconds,seed,[(550,500,1),(1900,1600,.85),(6500,2500,.65)])
    edge=noise(seconds,seed+1,[(4200,2500,1),(9000,2000,.25)])
    body=noise(seconds,seed+2,[(210,110,1),(590,210,.70),(1250,550,.22)])
    y=.50*grain*np.exp(-t/.013)+.31*body*np.exp(-t/(.028*mass))+.22*edge*np.exp(-t/.0017)
    # Very short, heavily damped housing modes add material without a pitched tail.
    for f,d,a in [(413,.006,.035),(761,.008,.030),(1231,.005,.026),(1949,.004,.021),(3271,.003,.018)]:
        y+=a*np.sin(2*np.pi*f*t)*np.exp(-t/d)
    y*=np.minimum(t/.00025,1)
    y*=np.clip((seconds-t)/.015,0,1)
    return y


def add(y,x,start,gain=1):
    s=round(start*RATE); n=min(len(x),len(y)-s)
    if n>0:y[s:s+n]+=x[:n]*gain


def level(x,peak):
    x=x-np.mean(x)
    return x*peak/max(np.max(np.abs(x)),1e-12)


def edge_fade(x,seconds=.006):
    n=min(round(seconds*RATE),len(x)//2)
    x=x.copy();r=.5-.5*np.cos(np.linspace(0,np.pi,n))
    x[:n]*=r;x[-n:]*=r[::-1]
    return x


def quiet_loop_start(x):
    # Keep the periodic spectrum/DC intact; select a quiet, shallow join so a
    # native zero-inertia source also starts close to zero on its first frame.
    score=np.abs(x)+np.abs(np.roll(x,1))
    return np.roll(x,-int(np.argmin(score)))


def write(name,x,loop=False):
    path=OUT/name
    pcm=np.round(np.clip(x,-.9999,.9999)*32767).astype('<i2')
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,RATE,0,'NONE','not compressed'));w.writeframes(pcm.tobytes())
    y=pcm.astype(float)/32768
    row=dict(name=name,seconds=len(y)/RATE,frames=len(y),rate=RATE,channels=1,bits=16,
        peak=float(np.max(np.abs(y))),rms=float(np.sqrt(np.mean(y*y))),dc=float(np.mean(y)),
        clipped_samples=int(np.sum(np.abs(pcm.astype(np.int32))>=32767)),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    if loop:
        row['loop_join_step']=float(abs(y[0]-y[-1]));row['p99_step']=float(np.quantile(np.abs(np.diff(y)),.99))
    return row


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    on=np.zeros(round(.32*RATE))
    # Firm toggle/solenoid pull-in, armature catch, then a small unpitched latch bounce.
    add(on,hit(.14,95101,.8),.004,.58)
    add(on,hit(.16,95102,1.1),.027,1)
    add(on,hit(.10,95103,.65),.050,.22)
    on=edge_fade(level(on,.78))
    off=np.zeros(round(.42*RATE))
    # Heavier disengagement and stop, with an uneven spring/pawl rattle, no electronic chirp.
    for start,gain,seed,mass in [(.004,.25,95201,.6),(.026,1,95202,1.3),(.050,.31,95203,.7),(.071,.12,95204,.6)]:
        add(off,hit(.18,seed,mass),start,gain)
    off=edge_fade(level(off,.76))
    t=np.arange(4*RATE)/RATE
    pump=noise(4,95301,[(170,95,.46),(480,260,1),(1200,650,.55),(3300,1600,.13)])
    slow=noise(4,95302,[(4,3,1),(13,7,.16)])
    pump*=1+.075*np.tanh(slow)+.045*np.sin(2*np.pi*17.25*t)
    # Weak rotor/gear texture is embedded in broadband mechanism noise.
    pump+=.055*np.sin(2*np.pi*147.5*t)+.028*np.sin(2*np.pi*442.5*t)
    pump=quiet_loop_start(level(pump,.60))
    sparks=np.zeros(round(.5*RATE))
    for n,start in enumerate([.004,.081,.164,.244,.332,.414]):
        add(sparks,hit(.035,95401+n,.30),start,1 if n%2==0 else .78)
    sparks=edge_fade(level(sparks,.58),.003)
    t=np.arange(round(.32*RATE))/RATE
    catch=noise(.32,95501,[(260,170,.5),(950,650,1),(3400,1600,.55)])
    envelope=(1-np.exp(-t/.008))*np.exp(-t/.058)
    catch=edge_fade(level(catch*envelope,.66))
    t=np.arange(6*RATE)/RATE
    burn=noise(6,95601,[(160,110,.26),(620,460,1),(1900,1050,.72),(5000,2100,.27)])
    drift=noise(6,95602,[(3,2,1),(10,5,.25)])
    burn*=1+.065*np.tanh(drift)
    burn=quiet_loop_start(level(burn,.66))
    assets={
        '5AT_burner_on.wav':(on,False),'5AT_burner_priming_loop.wav':(pump,True),
        '5AT_burner_sparks_loop.wav':(sparks,True),'5AT_burner_flame_catch.wav':(catch,False),
        '5AT_burner_burning_loop.wav':(burn,True),'5AT_burner_off.wav':(off,False)}
    rows=[write(name,x,loop) for name,(x,loop) in assets.items()]
    # Dry studio listening sequence, not the final Unity spatial/cab mix.
    preview=np.zeros(12*RATE)
    def loop_into(x,start,end,gain,fade=.04):
        n=round((end-start)*RATE);y=np.resize(x,n).copy()*gain
        y=edge_fade(y,fade);add(preview,y,start)
    add(preview,on,.50,.50)
    loop_into(pump,.53,6,.22)
    loop_into(sparks,2.7,3.1,.38)
    add(preview,catch,3.1,.40)
    loop_into(burn,3.1,9,.18)
    add(preview,off,6,.50) # starter off; main flame audibly continues to9s
    # Isolate contactor sounds again at the end for judging their timbre.
    add(preview,on,10,.6);add(preview,off,11,.6)
    preview_row=write('PREVIEW_stages_and_contactor.wav',preview)
    checks=[]
    for row in rows:
        checks += [dict(ok=row['clipped_samples']==0,check=row['name']+' no clipping'),
            dict(ok=abs(row['dc'])<.0005,check=row['name']+' bounded DC'),
            dict(ok=row['peak']<.80,check=row['name']+' transient headroom')]
        if 'loop_join_step' in row:checks.append(dict(ok=row['loop_join_step']<row['p99_step'],check=row['name']+' periodic join within normal sample steps'))
    result=dict(source='Original deterministic filtered-noise mechanical Foley, heavily damped housing modes, pump and turbulent flame synthesis; no borrowed samples',
        format='Mono48000Hz16bitPCM; no mastering limiter or lossy export',
        mix='Conservative source gains; native Engine mixer/spatial settings applied by authoring, preview is dry studio only',
        existing_audio_untouched=['fan','whistle','chuffs','old electrical motor WAVs'],files=rows,preview=preview_row,
        checks=checks,failures=sum(not r['ok'] for r in checks),limits='Numerical checks cannot establish convincing timbre, cab audibility or final game loudness')
    (OUT/'generation.json').write_text(json.dumps(result,indent=2)+'\n')
    assert result['failures']==0,result
    print(json.dumps(dict(files=len(rows),checks=len(checks),failures=result['failures'],preview=str(OUT/preview_row['name'])),indent=2))


if __name__=='__main__':main()
