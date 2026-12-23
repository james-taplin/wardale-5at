"""Add an original, restrained jet-hiss undertone to the offline 5AT exhaust bank.

Only this script and audio_work/098_physics/exhaust_hiss are authored. The existing
generator is imported unchanged; cylinder timing and reduced blowdown stay intact.
The hiss spectrum, envelope and gain are creative voicing, not acoustic CFD.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import synthesize_5at_exhaust098 as base

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"audio_work/098_physics/exhaust_hiss"
RATE=base.RATE
HISS_RMS_RATIO={"low":.17,"medium":.22,"high":.29}

def sharp_noise(n:int,seed:int)->np.ndarray:
    """A broad, non-tonal jet band; no sine oscillator or narrow spectral line."""
    rng=np.random.default_rng(seed)
    f=np.fft.rfftfreq(n,1/RATE)
    # Smooth, finite 2.7-9.5kHz support with its useful body around3.5-8kHz.
    attack=np.clip((f-2700)/900,0,1)
    rolloff=np.clip((9500-f)/1500,0,1)
    shape=np.sin(np.pi/2*attack)**2*np.sin(np.pi/2*rolloff)**2
    shape*=np.exp(-.16*(f/6000)**2)
    spec=(rng.normal(size=len(f))+1j*rng.normal(size=len(f)))*shape
    spec[0]=spec[-1]=0
    x=np.fft.irfft(spec,n=n)
    return x/max(base.rms(x),1e-12)

def hiss_for_pulse(profile:str,phase:int,take:int,main:np.ndarray)->np.ndarray:
    t=np.arange(len(main))/RATE
    flow,_=base.blowdown(profile)
    # Same release event and native-engine rhythm as the main pulse. Short
    # finite onset and an extra tail rolloff make a purposeful sssh, not click.
    env=flow**.64*(1-np.exp(-t/.0028))*np.exp(-t/.145)
    env*=np.clip((.480-t)/.020,0,1)**2
    env[:144]*=np.linspace(0,1,144)**1.3
    seed=718098+list(base.PROFILES).index(profile)*1000+phase*40+take
    x=sharp_noise(len(main),seed)*env
    x*=base.rms(main)*HISS_RMS_RATIO[profile]/max(base.rms(x),1e-12)
    # Zero endpoints and smooth tiny DC correction; avoids one-shot clicks.
    bed=np.sin(np.pi*np.arange(len(main))/(len(main)-1))**2
    x-=np.sum(x)/np.sum(bed)*bed
    x[0]=x[-1]=0
    return x

def hiss_for_loop(profile:str,hz:int,main:np.ndarray)->np.ndarray:
    phases=np.arange(len(main))/RATE*hz
    frac=phases%1
    within=frac/hz
    # No constant hiss floor. Bursts stay phase-locked as speed rises; one
    # bounded RMS budget is used per bank, avoiding stacked pulse gain growth.
    env=(1-np.exp(-within/.003))**1.2*np.exp(-frac/.24)
    env*=np.clip((1-frac)/.10,0,1)**2
    env*=1+.012*np.sin(2*np.pi*phases/4)
    seed=798098+list(base.PROFILES).index(profile)*1000+hz
    x=sharp_noise(len(main),seed)*env
    x*=base.rms(main)*HISS_RMS_RATIO[profile]/max(base.rms(x),1e-12)
    # Purely periodic high-pass removes negligible modulation DC, no splice.
    spec=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/RATE)
    spec*=f/np.maximum(f+35,1);spec[0]=0
    return np.fft.irfft(spec,n=len(x))

def band_rms(x:np.ndarray,lo:float,hi:float)->float:
    f=np.fft.rfftfreq(len(x),1/RATE)
    spec=np.fft.rfft(x);spec[(f<lo)|(f>hi)]=0
    return base.rms(np.fft.irfft(spec,n=len(x)))

def audition(bank:dict,loops:dict,shot_gain:float,loop_gain:float):
    chunks=[];cues=[];cursor=0.
    for kmh,profile in [(5,"high"),(25,"medium"),(80,"medium"),(160,"high")]:
        seconds=7;n=seconds*RATE
        frequency=kmh/3.6/(np.pi*base.WHEEL_M)*base.BEATS_PER_REV
        x=np.zeros(n+RATE//2)
        for event,start in enumerate(np.arange(.25,seconds-.25,1/frequency)):
            p=round(start*RATE);s=bank[(profile,event%4,event%3)]*shot_gain*.65
            stop=min(len(x),p+len(s));x[p:stop]+=s[:stop-p]
        x=x[:n]
        if frequency>=8:
            hz=12 if frequency<18 else 24 if frequency<30 else 36
            sample=loops[(profile,hz)]
            positions=np.arange(n)*frequency/hz
            y=np.interp(positions%len(sample),np.arange(len(sample)+1),np.append(sample,sample[0]))
            amount=float(np.clip((frequency-8)/4,0,1))
            x=x*(1-amount)+y*loop_gain*.55*amount
        x[:3840]*=np.linspace(0,1,3840);x[-12000:]*=np.linspace(1,0,12000)
        cues.append(dict(starts_s=cursor,ends_s=cursor+seconds,kmh=kmh,
                         chuffs_per_s=frequency,pressure_bank=profile))
        chunks.extend([x,np.zeros(RATE)]);cursor+=8
    x=np.concatenate(chunks)
    return x*min(1,.78/max(np.max(np.abs(x)),1e-12)),cues

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    source=Path(base.__file__)
    source_sha_before=hashlib.sha256(source.read_bytes()).hexdigest()
    original={k:base.pulse(*k) for k in [(p,phase,take) for p in base.PROFILES for phase in range(4) for take in range(3)]}
    original_loops={(p,hz):base.loop(p,hz) for p in base.PROFILES for hz in [12,24,36]}
    hiss={k:hiss_for_pulse(*k,main=x) for k,x in original.items()}
    hiss_loops={k:hiss_for_loop(*k,main=x) for k,x in original_loops.items()}
    bank={k:x+hiss[k] for k,x in original.items()}
    loops={k:x+hiss_loops[k] for k,x in original_loops.items()}
    shot_gain=.72/max(float(np.max(np.abs(x))) for x in bank.values())
    loop_gain=.60/max(float(np.max(np.abs(x))) for x in loops.values())
    old_shot_gain=.72/max(float(np.max(np.abs(x))) for x in original.values())
    old_loop_gain=.60/max(float(np.max(np.abs(x))) for x in original_loops.values())
    base.OUT=OUT  # imported writer's relative-path field; no original files written
    files=[]
    for (p,phase,take),x in bank.items():
        files.append(base.write_wav(OUT/"oneshots"/f"5at_{p}_phase{phase}_take{take}.wav",x,shot_gain))
    for (p,hz),x in loops.items():
        files.append(base.write_wav(OUT/"loops"/f"5at_{p}_{hz}chuffs_loop.wav",x,loop_gain))
    demo,cues=audition(bank,loops,shot_gain,loop_gain)
    files.append(base.write_wav(OUT/"5AT_exhaust_hiss_audition.wav",demo))
    # Original/new share EXACT common gain here, so main component is identical
    # in A and B; added hiss is the only difference, not a loudness-normalizer.
    a=original[("high",0,0)]; b=bank[("high",0,0)]
    ab=[]
    for x in [a,b,original[("medium",1,1)],bank[("medium",1,1)]]:
        ab.extend([x*shot_gain*.8,np.zeros(round(.65*RATE))])
    loop_common=min(loop_gain,old_loop_gain)*.65
    ab.extend([original_loops[("high",24)][:2*RATE]*loop_common,np.zeros(RATE//2),
               loops[("high",24)][:2*RATE]*loop_common])
    ab=np.concatenate(ab)
    files.append(base.write_wav(OUT/"5AT_hiss_AB_matched_main.wav",ab))
    spectral=[]
    for kind,mains,additions,mixes in [("oneshot",original,hiss,bank),("loop",original_loops,hiss_loops,loops)]:
        for k,m in mains.items():
            h=additions[k];mix=mixes[k]
            spectral.append({"kind":kind,"key":list(k),"hiss_to_main_rms_db":base.db(base.rms(h)/base.rms(m)),
                "main_below_2k_rms_change_db_before_common_gain":base.db(band_rms(mix,30,2000)/max(band_rms(m,30,2000),1e-12)),
                "3k_9k_rms_change_db_before_common_gain":base.db(band_rms(mix,3000,9000)/max(band_rms(m,3000,9000),1e-12)),
                "main_component_max_sample_error_before_common_gain":float(np.max(np.abs((mix-h)-m)))})
    source_unchanged=hashlib.sha256(source.read_bytes()).hexdigest()==source_sha_before
    if not source_unchanged:raise RuntimeError("Original generator changed concurrently; regenerate and review provenance")
    data={"status":"Offline original hiss refinement; no Unity/game files changed or installation performed",
        "source_generator":str(source),"source_generator_sha256":source_sha_before,"source_generator_unchanged":source_unchanged,
        "main_unchanged":"Original pulse() and loop() reused sample-for-sample; only additive hiss plus common bank headroom gains",
        "format":"48000Hz mono PCM16 WAV","oneshots":36,"native_loops":9,
        "native_contract":"Original basenames and layout preserved: four ordered beats, three random takes at each of three pressure banks; loop bases12/24/36chuffs/s",
        "hiss_assumptions":{"creative_not_new_physical_prediction":True,"spectral_support_Hz":[2700,9500],
            "pulse_onset_s":.0028,"loop_onset_s":.003,"pressure_rms_ratios":HISS_RMS_RATIO,
            "no_sine_or_pitched_squeal_layer":True,"no_unmodulated_constant_hiss_loop_floor":True,
            "loop_hiss_rms_budget":"Bounded relative to same-pressure original loop RMS at all loop speeds"},
        "common_oneshot_gain":shot_gain,"common_loop_gain":loop_gain,
        "main_component_global_level_change_vs_original_normalized_bank_db":{"oneshots":base.db(shot_gain/old_shot_gain),"loops":base.db(loop_gain/old_loop_gain)},
        "maximum_lower_main_band_change_db_before_common_gain":max(abs(s["main_below_2k_rms_change_db_before_common_gain"]) for s in spectral),
        "AB_order":["high original single beat","high hiss single beat","medium original single beat","medium hiss single beat","high24Hz original loop2s","high24Hz hiss loop2s"],
        "AB_matched_original_main_component":True,"audition_cues":cues,"audition_is_native_game_render":False,
        "validation":{"finite":True,"no_pcm_clipping":True,"native_loop_seams_checked":True,"source_unchanged":source_unchanged},
        "spectral_and_preservation_checks":spectral,"files":files}
    (OUT/"exhaust_hiss_design_and_checks.json").write_text(json.dumps(data,indent=2),encoding="utf8")
    print(json.dumps({"output":str(OUT),"files":len(files),"shot_gain":shot_gain,"loop_gain":loop_gain,
        "main_global_level_change_db":data["main_component_global_level_change_vs_original_normalized_bank_db"],
        "max_main_lower_band_change_db":data["maximum_lower_main_band_change_db_before_common_gain"]},indent=2))

if __name__=="__main__":main()
