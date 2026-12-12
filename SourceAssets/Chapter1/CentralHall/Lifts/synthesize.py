"""Generate six original, mono one-shots with NumPy. No sampled recordings."""
from pathlib import Path
import json
import math
import wave
import numpy as np

HERE=Path(__file__).resolve().parent
RATE=48000
TAU=2*np.pi
rng=np.random.default_rng(170041)


def seconds(duration):
    return np.arange(round(duration*RATE))/RATE


def sin(p):
    return np.sin(TAU*p)


def rise(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)


def noise(t,low,high):
    # Broad, uncorrelated analogue bands. Smooth shoulders prevent ringing.
    f=np.fft.rfftfreq(len(t),1/RATE)
    w=rise((f-.46*low)/(.83*low))*rise((1.6*high-f)/(.93*high))
    y=np.fft.irfft(w*np.fft.rfft(rng.normal(size=len(t))),n=len(t))
    return y/y.std()


def modal(t,onset,basis,strength,decay,tick=1.):
    # Return spring, roller block and panel modes decay at different rates.
    x=t-onset
    hit=rise(x/(.0023*tick))
    x=np.maximum(x,0)
    body=sum(s*np.exp(-x*d/decay)*sin(basis*h*x+p) for s,d,h,p in
             [(1.,.84,1,.1),(.66,1.4,1.68,.04),(.36,1.36,2.77,.14),(.28,1.9,4.71,.75),
              (.135,1.8,6.73,.33),(.09,3.8,9.42,.46)])
    hiss=noise(t,510,2650)*(.27*np.exp(-x/(.006*tick))+.035*np.exp(-x/(.042*tick)))
    return strength*hit*(body+hiss)


def travel(duration,opening=False,ride=False):
    t=seconds(duration)
    start,end=(.116,duration-.244) if ride else (.093 if opening else .065,duration-.184)
    acc,dec=(.81,.92) if ride else ((.396,.57) if opening else (.52,.74))
    speed=rise((t-start)/acc)*rise((end-t)/dec)
    v=speed**.61
    pedal=rise((t-.011)/.128)*rise((duration-.065-t)/.22)
    motion=np.cumsum(speed)/RATE
    travel=motion/motion[-1]
    y=0.
    if ride:
        # A damped traction motor with two close structural modes and fan airflow.
        revs=25*t+43*motion+.034*sin(1.2*t)+.017*sin(6.12*t)
        y+=pedal*(.052*sin(60*t)+.037*sin(120*t+.28)+.028*sin(180*t-.26))
        y+=v*(.31*sin(revs)+.258*sin(2*revs+.38)+.08*sin(3*revs+.06)+
              .034*sin(revs*5-.17)+.021*sin(revs*7+.2))
        y+=v*((.24+.03*sin(4.3*t))*noise(t,54,118)+.116*noise(t,140,238)+
              .043*noise(t,220,580)+.029*noise(t,460,970))
        y+=.054*v*(1+.6*sin(1.6*t))*sin(169*t+.014*sin(5.8*t))
        for x in (.26,.71):
            y+=np.exp(-((travel-x)/.051)**2)*.13*noise(t,70,138)
        y+=modal(t,.043,82,.247,.068,1.9)+modal(t,.128,152,.106,.04)
        y+=modal(t,end+.015,86,.401,.079,2)+modal(t,end+.092,134,.148,.046)
        return y
    # Door carriage: tyre rumble with slight eccentricity and side-by-side rollers.
    pulse=1+.107*sin(5.17*travel)+.091*sin(9.24*travel+.17)+.047*sin(33.6*travel)
    y+=v*pulse*(.168*noise(t,65,146)+.145*noise(t,148,294)+.093*noise(t,300,645))
    y+=v*(.042*noise(t,620,1330)+.019*noise(t,1260,2350))
    # Motor pitch follows rail speed, while the cavity resonates at fixed pitches.
    revs=(39 if opening else 36)*t+(45 if opening else 39)*motion+.03*sin(5.06*t)
    y+=v*(.11*sin(revs)+.13*sin(2*revs+.076)+.053*sin(3*revs)+
          .031*sin(5*revs+.16)+.013*sin(8*revs+.105))
    y+=v*(.06*sin(193.1*t+.034*sin(4.23*t))+.031*sin(267.6*t))
    y+=pedal*(.034*sin(58*t)+.024*sin(116*t+.35))
    for x in (.14,.46,.71,.89):
        y+=np.exp(-((travel-x)/.015)**2)*(.081*noise(t,145,296)+.045*noise(t,460,890))
    if opening:
        y+=modal(t,.018,131,.32,.044)+modal(t,.079,92,.39,.057)
        y+=.089*rise((t-.059)/.014)*np.exp(-np.maximum(t-.073,0)/.168)*noise(t,385,1560)
        y+=modal(t,end-.04,97,.30,.071,1.3)+modal(t,end+.034,177,.16,.044)
    else:
        y+=modal(t,.028,132,.19,.053)+modal(t,.107,184,.093,.04)
        y+=.083*np.exp(-((t-end+.094)/.088)**2)*noise(t,186,866)
        y+=modal(t,end-.048,82,.51,.062,1.82)+modal(t,end-.022,141,.245,.039)
        y+=modal(t,end+.065,208,.195,.025,.86)
    return y


def chime(t,onset,f0,gain):
    x=t-onset
    env=rise(x/.012)
    x=np.maximum(x,0)
    signal=0.
    # Rounded mallet, two slightly split metal lamella modes and a soft bloom.
    for ratio,weight,life in [(1,.80,.304),(1.003,.23,.279),(2.004,.21,.182),
                              (2.747,.062,.119),(4.06,.045,.099),(5.48,.017,.063)]:
        signal+=weight*np.exp(-x/life)*sin(f0*ratio*x+.01*np.exp(-x/.02))
    return gain*env*(signal+.032*noise(t,610,1600)*np.exp(-x/.017))


def arrival(up):
    t=seconds(1.48 if up else 1.91)
    if up:
        return chime(t,.018,659.255,1.)+modal(t,.013,303,.054,.027)
    return chime(t,.018,659.255,.94)+chime(t,.434,493.883,1.)+modal(t,.013,303,.047,.027)


def press():
    t=seconds(.26)
    return (modal(t,.004,287,.41,.018,.54)+modal(t,.066,263,.135,.012,.53)+
            .76*rise((t-.012)/.005)*np.exp(-np.maximum(0,t-.017)/.049)*
            (sin(784*t)+.09*sin(1568*t+.25)))


def finish(name,y,rms_db,limit):
    t=np.arange(len(y))/RATE
    # Short, filtered early reflections. UE spatialisation remains mono.
    tail=np.zeros_like(y)
    for delay,weight in [(0.0061,.114),(0.0118,-.089),(.0189,.056),(.0319,.043),(.0482,-.026),(.0618,.015)]:
        n=round(delay*RATE)
        tail[n:]+=weight*y[:-n]
    y+=tail
    # Roll off sub-bass and any high partials that would cut through dialogue.
    f=np.fft.rfftfreq(len(y),1/RATE)
    y=np.fft.irfft(np.fft.rfft(y)*rise((f-23.)/27.)*rise((5950.-f)/2600.),n=len(y))
    y*=rise(t/.004)*rise((t[-1]-t)/(.027 if name=='Press' else .082))
    y*=10**(rms_db/20)/np.sqrt(np.mean(y*y))
    y=limit*np.tanh(y/limit)
    pcm=np.rint(y*32767).astype('<i2')
    file=HERE/('SW_Lift'+name+'.wav')
    with wave.open(str(file),'wb') as w:
        w.setparams((1,2,RATE,len(y),'NONE','not compressed'))
        w.writeframes(pcm.tobytes())
    with wave.open(str(file),'rb') as w:
        assert w.getparams()[:4]==(1,2,RATE,len(y))
        x=np.frombuffer(w.readframes(len(y)),'<i2').astype(float)/32768.
    assert not x[0] and not x[-1] and abs(x).max()<.80
    power=np.abs(np.fft.rfft(x))**2
    db=lambda a: round(20*math.log10(max(1e-12,a)),2)
    return file.stem,dict(seconds=len(y)/RATE,rate=RATE,channels=1,frames=len(y),
                          peak_dbfs=db(abs(x).max()),rms_dbfs=db(np.sqrt(np.mean(x*x))),
                          upper_99pct_hz=round(f[np.searchsorted(np.cumsum(power),.99*power.sum())]))


if __name__=='__main__':
    report=dict([finish('Open',travel(2.4,opening=True),-21.8,.74),
                 finish('Close',travel(2.8),-22.1,.74),
                 finish('Ride',travel(3.45,ride=True),-20.4,.71),
                 finish('Up',arrival(True),-22,.67),
                 finish('Down',arrival(False),-21,.67),
                 finish('Press',press(),-24.5,.53)])
    (HERE/'audio.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
