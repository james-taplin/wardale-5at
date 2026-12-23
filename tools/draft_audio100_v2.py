"""Second OFFLINE 1.0 voicing, responding to James's rejected first draft.

One phase-coherent hooter note; twelve distinct field-recorded exhaust events;
lighter bass, explicit jet energy and non-granular running beds. Uses actual
production speed/pressure envelopes in previews. No Unity or installed edits.
"""
from pathlib import Path
import hashlib
import json
import wave
import numpy as np

import draft_audio100 as v1
import synthesize_5at_exhaust_hiss098 as hiss
import check_exhaust_beds098 as playback

ROOT=v1.ROOT
OUT=ROOT/'audio_work/100_timbre_v2'
RATE=48000
PREVIOUS=ROOT/'audio_work/100_timbre'
OLD=ROOT/'audio_work/098_physics'
PRESSURES=('low','medium','high')
PEAKS=(46.58,47.57,48.37,49.18,49.91,50.59,51.19,51.82,52.43,52.97,53.49,54.04)


def rms(x):return v1.rms(x)
def match(x,target):return v1.match(x,target)
def db(x):return v1.db(x)
def sha(p):return v1.sha(p)


def mono(path):
    x,sr=v1.read(path);assert sr==RATE
    return x[:,0]


def periodic_slow(x,points=192):
    """Keep low time harmonics, removing long-term DC and drift."""
    n=len(x);spec=np.fft.rfft(x);spec[0]=0;spec[points:]=0
    y=np.fft.irfft(spec,n)
    return y/max(np.std(y),1e-12)


def one_note_hooter():
    path=PREVIOUS/'sources/ChurchOrganEmulation-SFZ-20190924/samples/C5.wav'
    channels,sr=v1.read(path);src=channels[35840:334721,0]
    # Demodulate the emulator sample to recover slow amplitude motion and fixed
    # relative harmonic phase. Reject its independently detuned/octave registers.
    t=np.arange(len(src))/sr;f0=526.6802787780762
    frames=src[:len(src)//441*441].reshape(-1,441)
    env=np.sqrt(np.mean(frames**2,axis=1))
    n=6*RATE;time=np.arange(n)/RATE
    env=env[:min(len(env),600)]
    slow=np.interp(np.linspace(0,len(env),n,endpoint=False),np.arange(len(env)),env)
    motion=periodic_slow(slow,31)
    # Every partial follows ONE common phase trajectory. Periodic low-level
    # shared wander cannot become a separate voice, fifth or octave stop.
    common_phase=2*np.pi*450*time + .0018*periodic_slow(slow,19)
    amplitudes={1:1.0,2:.045,3:.22,4:.012,5:.095,6:.006,7:.045,9:.020,11:.009}
    tone=np.zeros(n);relative={}
    phase0=np.angle(np.sum(src*np.exp(-2j*np.pi*f0*t)*np.hanning(len(src))))
    for h,gain in amplitudes.items():
        coefficient=np.sum(src*np.exp(-2j*np.pi*f0*h*t)*np.hanning(len(src)))
        # Retain captured relative phase, but not a separate oscillator frequency.
        offset=float(np.angle(coefficient)-h*phase0)
        relative[h]=offset
        a=1+(.009+.0006*h)*motion
        tone+=gain*a*np.sin(h*common_phase+offset)
    noise=hiss.sharp_noise(n,1002001)
    noise=v1.filter_fft(noise,lambda f:1/np.sqrt(1+(f/6500)**8))
    tone+=match(noise,rms(tone)*.018)
    old=mono(OLD/'whistle_bright/5at_hooter_bright_loop.wav')
    tone=match(tone,rms(old))
    return tone,dict(
        method='Analysis/resynthesis from Aeolus capture: recorded harmonic phase and slow envelope, one shared 450Hz phase trajectory, explicitly controlled partial amplitudes; not unchanged sample playback',
        fundamental_hz=450,partial_amplitudes=amplitudes,relative_phase_radians=relative,
        required_fundamental_over_second_db=20*np.log10(1/.045),
        independent_voices=1,suboctave=False,fifths=False,chorus=False,
        note='Harmonics are not extra notes. Bass/fundamental must dominate upper octave, unlike the rejected preset-derived draft.')


def extract_events():
    source=mono(PREVIOUS/'sources/freesound_125211_preview_mono48.wav')
    events=[];records=[]
    for index,peak in enumerate(PEAKS):
        start=peak-.10;n=round(.48*RATE)
        x=source[round(start*RATE):round(start*RATE)+n].copy()
        assert len(x)==n
        x=v1.filter_fft(x,lambda f:(f/(f+105))**3/np.sqrt(1+(f/8500)**10))
        # Keep the individual recorded release rather than squeezing every
        # leading swell into the same short percussive transient.
        tt=np.arange(n)/RATE
        x*=np.sin(np.pi/2*np.clip(tt/.012,0,1))**2
        x*=np.sin(np.pi/2*np.clip((.48-tt)/.11,0,1))**2
        x[0]=x[-1]=0
        events.append(x)
        records.append(dict(take=index,source_peak_s=peak,start_s=start,end_s=start+.48))
    return events,records


def band(x,center,width):
    return v1.filter_fft(x,lambda f:np.exp(-.5*(np.log(np.maximum(f,1)/center)/width)**2))


def balanced_recording(x,profile,seed):
    # Distinct broad body and throat bands: recorded character without the
    # first draft's excessive 100–700Hz power or sub-bass/kick-like front.
    low=band(x,340,.46)
    mid=band(x,1550,.57)
    t=np.arange(len(x))/RATE
    env=(1-np.exp(-t/.006))**1.25*np.exp(-t/.115)
    env*=np.sin(np.pi/2*np.clip((.48-t)/.07,0,1))**2
    jet=hiss.sharp_noise(len(x),seed)*env
    # Independent hiss has an explicit substantial energy budget. It cannot
    # disappear merely because the donor recording rolls off at high frequency.
    low_energy={'low':.34,'medium':.32,'high':.30}[profile]
    hiss_energy={'low':.22,'medium':.25,'high':.28}[profile]
    y=match(low,np.sqrt(low_energy))+match(mid,np.sqrt(1-low_energy-hiss_energy))+match(jet,np.sqrt(hiss_energy))
    # Gentle cutoff below audible rumble; no waveshaping, clipping or saturation.
    y=v1.filter_fft(y,lambda f:(f/(f+85))**2)
    y*=np.sin(np.pi/2*np.clip(t/.006,0,1))**2*np.sin(np.pi/2*np.clip((.48-t)/.055,0,1))**2
    bed=np.sin(np.pi*np.arange(len(y))/(len(y)-1))**2
    y-=y.sum()/bed.sum()*bed;y[0]=y[-1]=0
    return y


def one_shots(events):
    bank={}
    for profile in PRESSURES:
        for phase in range(4):
            for take in range(3):
                event=events[phase*3+take]
                y=balanced_recording(event,profile,1002100+phase*37+take*23+PRESSURES.index(profile)*1000)
                old=mono(OLD/f'exhaust_hiss/oneshots/5at_{profile}_phase{phase}_take{take}.wav')
                bank[profile,phase,take]=match(y,rms(old))
    return bank


def spectral_bed(events,profile,hz):
    n=4*RATE;f=np.fft.rfftfreq(n,1/RATE)
    # Average spectral envelope of twelve separate releases. Smooth at ~100Hz
    # resolution, then excite continuously with dense independent phases.
    # No repeated recorded grains, hidden grain rate or repeated gun-like attacks.
    shapes=[abs(np.fft.rfft(x*np.hanning(len(x))))**2 for x in events]
    p=np.sqrt(np.mean(shapes,axis=0));source_f=np.fft.rfftfreq(len(events[0]),1/RATE)
    p=np.convolve(p,np.ones(51)/51,mode='same')
    shape=np.interp(f,source_f,p)
    rng=np.random.default_rng(1003100+hz+PRESSURES.index(profile)*1000)
    z=rng.normal(size=len(f))+1j*rng.normal(size=len(f))
    z*=shape;z[0]=z[-1]=0
    raw=np.fft.irfft(z,n)
    low=match(band(raw,340,.46),np.sqrt(.27))
    mid=match(band(raw,1650,.58),np.sqrt(.43))
    jet=match(hiss.sharp_noise(n,1004100+hz+PRESSURES.index(profile)*1000),np.sqrt(.30))
    phase=np.arange(n)/RATE*hz
    depth={12:.16,24:.055,36:.025}[hz]
    env=1+depth*np.cos(2*np.pi*(phase-.18))
    # Let high-speed steam merge naturally; hiss remains continuous and has
    # shallower beat modulation than the body. Native source frequency remains.
    x=(low+mid)*env+jet*(1+.4*depth*np.cos(2*np.pi*(phase-.14)))
    x=v1.filter_fft(x,lambda f:(f/(f+70))**2/np.sqrt(1+(f/10000)**12))
    previous=mono(OLD/f'exhaust_beds_fix/loops/5at_{profile}_{hz}chuffs_loop.wav')
    return match(x,rms(previous))


def write(name,x,loop=False):
    # Reuse only output writer/measurement helper; direct its writes to new root.
    previous=v1.OUT;v1.OUT=OUT
    try:return v1.write(name,x,loop)
    finally:v1.OUT=previous


def gate(x):
    x=x.copy();k=min(len(x)//2,round(.075*RATE))
    x[:k]*=np.linspace(0,1,k);x[-k:]*=np.linspace(1,0,k)
    return x


def compare_pair(name,a,b,records):
    # Loudness comparison with equal whole-passage RMS, common headroom and no
    # limiter. Do not use limiting to hide a defective transient or clipped mix.
    target=min(.14,.78*rms(a)/max(abs(a).max(),1e-12),.78*rms(b)/max(abs(b).max(),1e-12))
    aa=gate(match(a,target));bb=gate(match(b,target))
    x=np.r_[aa,np.zeros(round(.65*RATE)),bb]
    records.append(write(name,x))
    return x,dict(A_seconds=len(a)/RATE,B_starts_s=len(a)/RATE+.65,
                  B_seconds=len(b)/RATE,matched_rms_dbfs=db(target))


def spectral_report(x):
    return dict(body_100_700_fraction=v1.band_fraction(x,100,700),
                middle_700_3000_fraction=v1.band_fraction(x,700,3000),
                sharp_3000_9500_fraction=v1.band_fraction(x,3000,9500),
                sub100_fraction=v1.band_fraction(x,0,100),
                peak_dbfs=db(abs(x).max()),rms_dbfs=db(rms(x)))


def hooter_report(x):
    f=np.fft.rfftfreq(len(x),1/RATE);p=abs(np.fft.rfft(x))**2
    def energy(h):return float(p[abs(f-450*h)<4].sum())
    fundamental=energy(1);other=max(energy(h) for h in range(2,12))
    return dict(fundamental_over_strongest_upper_partial_db=10*np.log10(fundamental/max(other,1e-20)),
                octave_over_fundamental_db=10*np.log10(energy(2)/fundamental),
                near_fundamental_hz=float(f[np.flatnonzero((f>420)&(f<480))[np.argmax(p[(f>420)&(f<480)])]]))


def main():
    protected=[p for p in OLD.rglob('*') if p.is_file()]
    protected+=[p for p in PREVIOUS.rglob('*') if p.is_file()]
    protected+=list((ROOT/'PROTO 5AT/Assets/5AT/Electrical').glob('*.wav'))
    protected+=[ROOT/'runtime/Wardale5ATAudio.cs',ROOT/'unity_src/Editor/Proto5ATExhaustAudio098.cs',ROOT/'build_out/release099/Wardale 5AT 0.9.9.zip']
    before={str(p):sha(p) for p in protected};records=[];checks=[]
    def check(ok,text):checks.append(dict(passed=bool(ok),check=text))
    events,extraction=extract_events();bank=one_shots(events)
    loops={(profile,hz):spectral_bed(events,profile,hz) for profile in PRESSURES for hz in [12,24,36]}
    for (profile,phase,take),x in bank.items():records.append(write(f'chuffs/oneshots/5at_{profile}_phase{phase}_take{take}.wav',x))
    for (profile,hz),x in loops.items():records.append(write(f'chuffs/loops/5at_{profile}_{hz}chuffs_loop.wav',x,True))
    tone,method=one_note_hooter();records.append(write('hooter/5at_single_note_hooter_loop.wav',tone,True))
    hr=hooter_report(tone)
    check(hr['fundamental_over_strongest_upper_partial_db']>12,'Hooter fundamental dominates every upper partial by at least12dB')
    check(hr['octave_over_fundamental_db']<-23,'Hooter upper octave at least23dB below fundamental')
    check(abs(hr['near_fundamental_hz']-450)<.2,'Hooter is one nominal450Hz note')
    new_call=v1.hooter_audition(tone)
    rejected=mono(PREVIOUS/'hooter/rounded/5at_hooter_loop.wav')
    old_call=v1.hooter_audition(rejected)
    _,hooter_cue=compare_pair('previews/01_hooter_A_rejected_B_single_note.wav',old_call,new_call,records)
    records.append(write('previews/hooter_single_note.wav',match(new_call,.14)))

    contract=playback.production_contract();check(all(c['passed'] for c in playback.checks),'Current production control path parsed without changing it')
    cases=[];joined=[];cursor=0
    for kmh in (8,35,115):
        scenario=dict(name=f'steady_{kmh}',seconds=5,speed=[(0,kmh),(5,kmh)],pressure=[(0,6.5),(5,6.5)],phase_offset_cycles=.25)
        playback.OLD=PREVIOUS/'chuffs';a,state_a=playback.render(PREVIOUS/'chuffs',scenario,contract)
        playback.OLD=OUT/'chuffs';b,state_b=playback.render(OUT/'chuffs',scenario,contract)
        check(state_a==state_b,f'Comparison uses identical native-model source starts and event delivery at{kmh}kmh')
        check(abs(b).max()<.90,f'Raw production-model mix retains headroom at{kmh}kmh')
        x,cue=compare_pair(f'previews/chuffs_{kmh}kmh_A_rejected_B_revised.wav',a,b,records)
        joined.extend([x,np.zeros(round(.5*RATE))]);cases.append(dict(kmh=kmh,starts_s=cursor,cue=cue,
            rejected=spectral_report(a),revised=spectral_report(b),playback=state_b))
        cursor+=len(x)/RATE+.5
        if kmh==115:
            before_metric=playback.metrics(a,playback.kph_to_hz(kmh));after_metric=playback.metrics(b,playback.kph_to_hz(kmh))
            check(after_metric['5ms_energy_envelope_coefficient_of_variation']<before_metric['5ms_energy_envelope_coefficient_of_variation'],'High-speed energy-envelope variation reduced against rejected granular bed')
    records.append(write('previews/02_chuffs_A_rejected_B_revised_at_each_speed.wav',np.concatenate(joined)))
    sweep=dict(name='acceleration',seconds=16,speed=[(0,35),(12,170),(16,170)],pressure=[(0,6.5),(16,6.5)],phase_offset_cycles=.25)
    playback.OLD=OUT/'chuffs';accel,accel_state=playback.render(OUT/'chuffs',sweep,contract)
    check(abs(accel).max()<.90,'Raw multibank acceleration mix has headroom')
    records.append(write('previews/03_acceleration_35_to_170kmh_revised.wav',gate(accel)))
    # Stress speed and pressure overlaps/restarts before any file-level preview gain.
    stress=[]
    for pressure in [3,5,6.5,8,10]:
        scenario=dict(name=f'pressure_{pressure}',seconds=8,speed=[(0,65),(4,125),(8,170)],pressure=[(0,pressure),(8,pressure)],phase_offset_cycles=.5)
        audio,state=playback.render(OUT/'chuffs',scenario,contract)
        check(np.isfinite(audio).all() and abs(audio).max()<.90,f'Unnormalised native-model mix safe through speed-bank overlap at{pressure}bar gauge')
        stress.append(dict(pressure_gauge_bar=pressure,peak_dbfs=db(abs(audio).max()),playback=state))
    for item in records:
        check(item['clipped_samples']==0,'No clipped PCM: '+item['path'])
        check(abs(item['dc'])<.001,'Bounded DC: '+item['path'])
        if 'seam_vs_p99_step' in item:check(item['seam_vs_p99_step']<2,'Ordinary-step loop boundary: '+item['path'])
    # Direct criteria for the user's spectral complaint; not a listening verdict.
    for item in cases:
        new=item['revised'];old=item['rejected']
        check(.18<new['body_100_700_fraction']<.35,'Body remains fuller without bass dominance at '+str(item['kmh']))
        check(new['sharp_3000_9500_fraction']>.18,'Sharp hiss has explicit measurable energy at '+str(item['kmh']))
    check(before=={str(p):sha(p) for p in protected},'Previous drafts, releases, native sources and burner/fan files byte-identical')
    report=dict(status='OFFLINE revision2, awaiting James listening; not imported built or installed',
        user_feedback='First draft rejected: chord-like hooter, bass-heavy chuffs, lost hiss, machinegun-like medium speed and mushy high speed',
        hooter_method=method,hooter_measurements=hr,hooter_cue=hooter_cue,
        source_recording='Existing CC0 keithpeter public HQ MP3 preview, twelve distinct releases, not the cleaned single event reused twelve times',
        source_file=str(PREVIOUS/'sources/freesound_125211_preview_mono48.wav'),source_sha256=sha(PREVIOUS/'sources/freesound_125211_preview_mono48.wav'),
        source_extractions=extraction,chuff_cases=cases,acceleration_state=accel_state,
        high_speed_envelope_comparison=dict(rejected=before_metric,revised=after_metric),stress_cases=stress,
        source_contract=contract,checks=len(checks),failures=sum(not c['passed'] for c in checks),results=checks,
        files=records,protected_hashes=before,
        limitations=['No subjective listening pass or real game audio renderer claimed',
                    'Donor recording remains lossy public preview with distant/station sound; final WAV source preferable',
                    'Recorded releases are field-extracted candidates, not measured 5AT/Lempor sounds',
                    'Running beds are recording-spectrum reconstruction with independent continuous turbulence, not direct original recording playback',
                    'Offline native control model omits Unity DSP, Doppler, cab acoustics, input scheduling and device behaviour',
                    'Only draft outputs authored; burner/fan, production curves, runtime, Unity assets and installation untouched'])
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'generation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(output=str(OUT),files=len(records),checks=len(checks),failures=report['failures'],
        hooter=hr,chuff_bands=[dict(kmh=c['kmh'],revised=c['revised']) for c in cases]),indent=2))
    for c in checks:
        if not c['passed']:print('FAIL',c['check'])
    if report['failures']:raise SystemExit(1)


if __name__=='__main__':main()
