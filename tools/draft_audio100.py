"""Offline 1.0 audio studies. Never imports, builds, installs or edits old assets.

Uses the CC0 FreePats Aeolus capture and a CC0 cleaned Hall-class chuff.
Freesound inputs are public MP3 previews, so these are audition masters rather
than claimed lossless recording masters. Existing native bank layout retained.
"""
from pathlib import Path
import hashlib
import json
import math
import wave
import numpy as np

import synthesize_5at_exhaust098 as physics
import synthesize_5at_exhaust_hiss098 as hiss

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'audio_work/100_timbre'
SOURCES = OUT / 'sources'
RATE = 48000
OLD = ROOT / 'audio_work/098_physics'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rms(x): return float(np.sqrt(np.mean(np.asarray(x) ** 2)))
def db(x): return float(20 * np.log10(max(float(x), 1e-12)))


def read(p):
    with wave.open(str(p), 'rb') as w:
        assert w.getsampwidth() == 2
        x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768
        return x.reshape(-1, w.getnchannels()), w.getframerate()


def resample(x, n):
    """Band-limited Fourier resampling; inputs have no useful Nyquist energy."""
    old = len(x)
    spec = np.fft.rfft(x)
    target = np.zeros(n // 2 + 1, complex)
    count = min(len(spec), len(target))
    target[:count] = spec[:count]
    return np.fft.irfft(target, n) * n / old


def filter_fft(x, response):
    freq = np.fft.rfftfreq(len(x), 1 / RATE)
    spec = np.fft.rfft(x) * response(freq)
    spec[0] = 0
    return np.fft.irfft(spec, len(x))


def match(x, target): return x * target / max(rms(x), 1e-12)


def write(name, x, loop=False):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    assert np.isfinite(x).all() and float(abs(x).max()) < .98, (name, float(abs(x).max()))
    pcm = np.rint(x * 32767).astype('<i2')
    with wave.open(str(p), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    q = pcm.astype(float) / 32768
    result = dict(path=name, seconds=len(q) / RATE, rate=RATE, channels=1,
                  format='PCM16', sha256=sha(p), peak_dbfs=db(abs(q).max()),
                  rms_dbfs=db(rms(q)), dc=float(q.mean()), clipped_samples=int(np.sum(abs(q) >= .98)))
    if loop:
        result['seam_step'] = float(abs(q[0] - q[-1]))
        result['seam_vs_p99_step'] = float(abs(q[0] - q[-1]) / max(np.quantile(abs(np.diff(q)), .99), 1e-12))
    return result


def crossloop(x, length, cross=.12):
    n, k = round(length * RATE), round(cross * RATE)
    assert len(x) >= n + k
    y = x[:n].copy()
    a = .5 - .5 * np.cos(np.linspace(0, np.pi, k))
    y[:k] = x[n:n+k] * (1-a) + x[:k] * a
    return y


def sample_hooter():
    path = SOURCES / 'ChurchOrganEmulation-SFZ-20190924/samples/C5.wav'
    channels, sr = read(path)
    # Choose one microphone channel; stereo folding can change harmonic balance.
    source = channels[35840:334721, 0]
    analysis = source[:2*sr]
    nfft = 1 << 20
    spectrum = abs(np.fft.rfft(analysis * np.hanning(len(analysis)), nfft))
    f = np.fft.rfftfreq(nfft, 1/sr)
    region = (f > 510) & (f < 540)
    f0 = float(f[np.flatnonzero(region)[np.argmax(spectrum[region])]])
    y = resample(source, round(len(source) * RATE / sr * f0 / 450))
    # Suppress the preset's lower octave and stop-like off-harmonic components;
    # preserve the captured waveform and its time-varying partial structure.
    def clean_response(freq):
        distance = np.abs(freq / 450 - np.round(freq / 450)) * 450
        harmonic_window = np.exp(-.5 * (distance / 13) ** 4)
        return harmonic_window * (freq / (freq + 250)) ** 3 / np.sqrt(1+(freq/6500)**10)
    clean = filter_fft(y, clean_response)
    clean = match(clean, .20)
    # A restrained asymmetric nonlinear excitation follows the recorded waveform,
    # rather than introducing independent detuned oscillators or tuned chimes.
    saturated = np.tanh(clean * 3.0) + .08 * (clean**2 - np.mean(clean**2))
    saturated = match(saturated, rms(clean))
    variants = {}
    for name, drive, upper in [('rounded', .20, .18), ('bright', .42, .52)]:
        voiced = (1-drive) * clean + drive * saturated
        voiced = filter_fft(voiced, lambda f: (1 + upper * np.exp(-.5*((f-1550)/850)**2))
                           / np.sqrt(1+(f/(5300 if name=='rounded' else 6500))**8))
        # Quiet nonperiodic-in-the-musical-sense jet texture, periodic at file seam.
        rng = np.random.default_rng(100410)
        noise = rng.normal(size=len(voiced))
        noise = filter_fft(noise, lambda f: (f/(f+550))**2 / np.sqrt(1+(f/4000)**8))
        voiced += match(noise, rms(voiced) * (.018 if name=='rounded' else .027))
        variants[name] = crossloop(voiced, 6.0)
    old, _ = read(OLD / 'whistle_bright/5at_hooter_bright_loop.wav')
    target = rms(old[:, 0])
    variants = {name: match(x, target) for name,x in variants.items()}
    return variants, dict(source=str(path), source_channel=0, measured_source_fundamental_hz=f0,
                         output_nominal_hz=450, retune_semitones=12*math.log2(450/f0),
                         source_is_single_pipe=False,
                         method='Recorded Aeolus preset C5 sustain; remove suboctave/off-harmonic components; fixed retune; restrained nonlinear excitation and jet texture; no chord or tremulant added')


def circular(x, positions):
    return np.interp(positions % len(x), np.arange(len(x)+1), np.r_[x,x[0]])


def hooter_blow(loop, duration, strength, old=False):
    t = np.arange(round(duration*RATE))/RATE
    # Offline approximation of one native loop with flow-driven gain/pitch.
    envelope = np.minimum(np.clip(t/.028,0,1),np.clip((duration-t)/.10,0,1))
    envelope = .5-.5*np.cos(np.pi*envelope)
    flow = strength * envelope
    pitch = (.83+.17*np.sqrt(flow)) if old else (.96+.04*np.sqrt(flow))
    positions = np.cumsum(pitch)-pitch[0]
    return circular(loop, positions) * flow**.72


def hooter_audition(loop, old=False):
    x = np.zeros(round(10.8*RATE))
    for at,duration,flow in [(.25,1.5,.30),(2.15,3.5,1.0),(6.0,.23,.85),
                             (6.37,.24,.9),(6.75,.25,.95),(7.14,.32,1.0),(8.1,2.3,.65)]:
        y=hooter_blow(loop,duration,flow,old); start=round(at*RATE)
        x[start:start+len(y)]+=y
    return x


def recorded_pulse(profile, phase, take):
    original, _ = read(SOURCES / 'freesound_623817_preview_mono48.wav')
    original = original[:,0]
    t = np.arange(round(.48*RATE))/RATE
    # Compress the distant recording's slow leading swell into a close exhaust
    # attack. The remaining recorded release retains its turbulent detail.
    rng = np.random.default_rng(100700+list(physics.PROFILES).index(profile)*100+phase*10+take)
    attack = .030 + rng.uniform(-.002,.002)
    peak_source = .120 + rng.uniform(-.005,.005)
    positions = np.interp(t, [0,attack,.48], [.035,peak_source,.52+rng.uniform(-.008,.008)])*RATE
    body = np.interp(positions,np.arange(len(original)),original)
    brightness={'low':3800,'medium':5700,'high':7600}[profile]
    body = filter_fft(body,lambda f: (f/(f+48))**2
                      * (1+1.10*np.exp(-.5*(np.log(np.maximum(f,1)/260)/.80)**2))
                      / np.sqrt(1+(f/brightness)**8))
    # Preserve the independently varied pressure colour without introducing new beats.
    body *= 1 + .055*np.sin(2*np.pi*t/(.14+.01*take)+phase)
    body *= np.clip(t/.003,0,1)**1.4 * np.clip((.48-t)/.065,0,1)**2
    jet = hiss.sharp_noise(len(body),100900+phase*17+take*31+list(physics.PROFILES).index(profile)*1000)
    env=(1-np.exp(-t/.0035))*np.exp(-t/.105)*np.clip((.48-t)/.05,0,1)**2
    jet=match(jet*env,rms(body)*{'low':.12,'medium':.17,'high':.22}[profile])
    mixed=body+jet
    # Smooth DC correction preserves zero endpoints for native event playback.
    bed=np.sin(np.pi*np.arange(len(mixed))/(len(mixed)-1))**2
    mixed-=mixed.sum()/bed.sum()*bed; mixed[0]=mixed[-1]=0
    previous,_=read(OLD/f'exhaust_hiss/oneshots/5at_{profile}_phase{phase}_take{take}.wav')
    return match(mixed,rms(previous[:,0]))


def recorded_bed(profile,hz):
    source,_=read(SOURCES/'freesound_623817_preview_mono48.wav'); source=source[:,0]
    n=4*RATE; x=np.zeros(n); weights=np.zeros(n)
    rng=np.random.default_rng(100800+hz+list(physics.PROFILES).index(profile)*100)
    grain=round(.16*RATE); window=np.sin(np.linspace(0,np.pi,grain,endpoint=False))**2
    # Overlapping grains of the actual release create a continuous body. Only
    # the broad native bank envelope introduces the intended chuff rhythm.
    for at in range(0,n,round(.055*RATE)):
        start=rng.uniform(.065,.17)*RATE
        speed=rng.uniform(.86,1.12)
        values=np.interp(start+np.arange(grain)*speed,np.arange(len(source)),source)
        idx=(at+np.arange(grain))%n
        np.add.at(x,idx,values*window);np.add.at(weights,idx,window)
    x/=np.maximum(weights,1e-8)
    brightness={'low':3700,'medium':5200,'high':7000}[profile]
    x=filter_fft(x,lambda f: (f/(f+52))**2
                 *(1+.85*np.exp(-.5*(np.log(np.maximum(f,1)/260)/.8)**2))
                 /np.sqrt(1+(f/brightness)**8))
    phase=np.arange(n)/RATE*hz
    floor={12:.62,24:.69,36:.75}[hz]
    env=floor+(1-floor)*np.exp(1.5*(np.cos(2*np.pi*(phase-.18))-1))
    x*=env
    jet=hiss.sharp_noise(n,101000+hz+list(physics.PROFILES).index(profile)*1000)*env
    x+=match(jet,rms(x)*{'low':.12,'medium':.17,'high':.22}[profile])
    x=filter_fft(x,lambda f:f/(f+32))
    old,_=read(OLD/f'exhaust_beds_fix/loops/5at_{profile}_{hz}chuffs_loop.wav')
    return match(x,rms(old[:,0]))


def chuff_section(bank,loops,kmh,profile,seconds=5.0):
    n=round(seconds*RATE); x=np.zeros(n)
    hz=kmh/3.6/(np.pi*1.88)*4
    for event,at in enumerate(np.arange(.15,seconds-.15,1/hz)):
        y=bank[(profile,event%4,event%3)];start=round(at*RATE);stop=min(n,start+len(y))
        x[start:stop]+=y[:stop-start]
    if hz>=8:
        base_hz=12 if hz<18 else 24 if hz<30 else 36
        bed=circular(loops[(profile,base_hz)],np.arange(n)*hz/base_hz)
        amount=float(np.clip((hz-8)/4,0,1));x=x*(1-amount)+bed*amount
    x[:round(.07*RATE)]*=np.linspace(0,1,round(.07*RATE))
    x[-round(.16*RATE):]*=np.linspace(1,0,round(.16*RATE))
    return x,hz


def band_fraction(x,lo,hi):
    spec=abs(np.fft.rfft(x))**2;f=np.fft.rfftfreq(len(x),1/RATE)
    return float(spec[(f>=lo)&(f<hi)].sum()/max(spec.sum(),1e-20))


def main():
    protected=[p for p in OLD.rglob('*') if p.is_file()]
    protected+=list((ROOT/'PROTO 5AT/Assets/5AT/Electrical').glob('*.wav'))
    protected+=[ROOT/'build_out/release099/Wardale 5AT 0.9.9.zip']
    before={str(p):sha(p) for p in protected}
    variants,source=sample_hooter();files=[]
    old,_=read(OLD/'whistle_bright/5at_hooter_bright_loop.wav');old=old[:,0]
    audition_old=hooter_audition(old,True)
    comparison=[];cues=[];at=0
    for name,loop in [('current099',old),*variants.items()]:
        if name!='current099':
            files.append(write(f'hooter/{name}/5at_hooter_loop.wav',loop,True))
        y=hooter_audition(loop,name=='current099');y=match(y,.14)
        files.append(write(f'previews/hooter_{name}.wav',y))
        comparison.extend([y,np.zeros(round(.7*RATE))]);cues.append(dict(name=name,start_s=at,end_s=at+len(y)/RATE));at+=len(y)/RATE+.7
    files.append(write('previews/01_hooter_comparison.wav',np.concatenate(comparison)))

    bank={(p,phase,take):recorded_pulse(p,phase,take) for p in physics.PROFILES for phase in range(4) for take in range(3)}
    loops={(p,hz):recorded_bed(p,hz) for p in physics.PROFILES for hz in [12,24,36]}
    for (p,phase,take),x in bank.items():files.append(write(f'chuffs/oneshots/5at_{p}_phase{phase}_take{take}.wav',x))
    for (p,hz),x in loops.items():files.append(write(f'chuffs/loops/5at_{p}_{hz}chuffs_loop.wav',x,True))
    old_bank={key:read(OLD/f'exhaust_hiss/oneshots/5at_{key[0]}_phase{key[1]}_take{key[2]}.wav')[0][:,0] for key in bank}
    old_loops={key:read(OLD/f'exhaust_beds_fix/loops/5at_{key[0]}_{key[1]}chuffs_loop.wav')[0][:,0] for key in loops}
    comparison=[];exhaust_cues=[];at=0;spectral=[]
    # Paired old/new passages at identical rate and matched whole-passage RMS.
    for kmh,profile in [(8,'high'),(35,'medium'),(115,'high')]:
        old_y,hz=chuff_section(old_bank,old_loops,kmh,profile)
        new_y,_=chuff_section(bank,loops,kmh,profile)
        # Sparse low-speed events have much higher crest factor than continuous
        # running beds. Match the pair without peak limiting either waveform.
        pair_rms=min(.12,.70*rms(old_y)/max(abs(old_y).max(),1e-12),
                     .70*rms(new_y)/max(abs(new_y).max(),1e-12))
        spectral.append(dict(kmh=kmh,events_per_second=hz,
            matched_preview_rms_dbfs=db(pair_rms),
            old_body_100_700_fraction=band_fraction(old_y,100,700),
            new_body_100_700_fraction=band_fraction(new_y,100,700)))
        for name,y in [('current099',old_y),('recorded_body',new_y)]:
            y=match(y,pair_rms)
            files.append(write(f'previews/chuffs_{kmh}kmh_{name}.wav',y))
            comparison.extend([y,np.zeros(round(.7*RATE))])
            exhaust_cues.append(dict(name=name,kmh=kmh,events_per_second=hz,start_s=at,end_s=at+5));at+=5.7
    files.append(write('previews/02_chuffs_comparison.wav',np.concatenate(comparison)))
    after={str(p):sha(p) for p in protected};assert before==after
    loops_info=[f for f in files if 'seam_vs_p99_step' in f]
    assert all(f['seam_vs_p99_step']<3 for f in loops_info)
    assert all(f['clipped_samples']==0 for f in files)
    assert all(abs(f['dc'])<.001 for f in files)
    source_registry=[
        dict(name='Church Organ Emulation 2019-09-24',author='Roberto / FreePats; Aeolus by Fons Adriaensen',
            url='https://freepats.zenvoid.org/Organ/pipe-organ.html',license='CC0 1.0',
            local='sources/ChurchOrganEmulation-SFZ-20190924.tar.xz',
            sha256=sha(SOURCES/'ChurchOrganEmulation-SFZ-20190924.tar.xz'),
            kind='Lossless PCM capture of emulator preset, not a real pipe recording'),
        dict(name='single steam train chuff',author='birdOfTheNorth, derived from keithpeter',
            url='https://freesound.org/people/birdOfTheNorth/sounds/623817/',license='CC0 1.0',
            original_url='https://freesound.org/people/keithpeter/sounds/125211/',original_license='CC0 1.0',
            local='sources/freesound_623817_hq_preview.mp3',sha256=sha(SOURCES/'freesound_623817_hq_preview.mp3'),
            kind='Public HQ MP3 preview; one cleaned recorded event; derived takes are not separate field recordings'),
        dict(name='steam-train-leaving-moor-st-station.wav',author='keithpeter',
            url='https://freesound.org/people/keithpeter/sounds/125211/',license='CC0 1.0',
            local='sources/freesound_125211_hq_preview.mp3',sha256=sha(SOURCES/'freesound_125211_hq_preview.mp3'),
            use='Reference/provenance only; full field recording is not mixed into drafts'),
    ]
    report=dict(status='Offline 1.0 draft; not imported built installed or human-listening approved',
        format='48 kHz mono PCM16',sources=source_registry,hooter_source=source,
        hooter_pitch_preview=dict(current099='.83 + .17 * sqrt(flow)',proposed='.96 + .04 * sqrt(flow)',
            note='Illustrative control law only; 432–450 Hz proposed. No production curves changed.'),
        hooter_comparison_cues=cues,chuff_comparison_cues=exhaust_cues,chuff_spectral_comparison=spectral,
        chuff_contract=dict(pressure_banks=3,beat_slots=4,takes_per_slot=3,one_shots=36,
            running_loops=9,base_rates_hz=[12,24,36],native_event_timing_unchanged=True),
        checks=dict(outputs_unclipped=True,dc_bounded=True,loop_seams_bounded=True,
            protected_files_unchanged=len(before),old_release_unchanged=True,burner_and_fan_unchanged=True),
        protected_hashes=before,files=files,
        limitations=[
            'No subjective listening pass claimed; choose voicing by audition',
            'Offline rate examples are not the full native scheduler, bank blending, spatial mix or cab occlusion',
            'Recorded chuff contains legacy exhaust/microphone character, not a measured Lempor/5AT exhaust',
            'Single cleaned source event reused with derived timing/colour variations; extra independent recordings desirable',
            'MP3 preview source for chuffs is acceptable for drafting but lossless original is preferable before final mastering',
            'No reverb baked into drafts; modest original recording room colour may remain',
            'No Unity files, runtime, builds or installed mod changed',
        ])
    (OUT/'generation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    (OUT/'SOURCES.json').write_text(json.dumps(source_registry,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(output=str(OUT),files=len(files),checks=report['checks'],
                         source=source,spectral=spectral,max_peak_dbfs=max(f['peak_dbfs'] for f in files)),indent=2))


if __name__=='__main__':main()
