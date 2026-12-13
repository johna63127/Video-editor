"""v3: cinematic long-form. Real footage only, your two on-camera clips in full, minimal type."""
import json
import gfx2 as X
import engine as E

g = {}
g['title'] = X.title('title')
g['loc'] = X.location('loc')
g['ch1'] = X.chapter('ch1', '01', 'Speed & pumping')
g['ch2'] = X.chapter('ch2', '02', 'Attacking the lip')
g['ch3'] = X.chapter('ch3', '03', 'Air & landing')
g['ch4'] = X.chapter('ch4', '+', 'Progression')
g['ch5'] = X.chapter('ch5', '!', '3 biggest mistakes')
L = lambda k, t, sub=None: g.__setitem__(k, X.lower(k, t, sub))
L('l_speed', 'Speed + pumping', 'where most people mess up')
L('l_rollers', 'Use the rollers to set your speed')
L('l_mash', "Don't mash into the lip", 'unless a flat run-in calls for it')
L('l_momentum', 'Let momentum do the work')
L('l_eyes', 'Eyes up, down the line')
L('l_loose', 'Stay loose', 'let the bike track straight')
L('l_extend', 'Then let your legs extend', 'the lip lifts you')
L('l_arc', 'Let the jump shape your arc')
L('l_bent', 'Knees and elbows bent + active', 'stiff = every bump pushes you off line')
L('l_spot', 'Spot your landing early')
L('l_quiet', 'Quiet landing = speed dialed')
L('l_h1', 'Landing harsh?', 'dial it back')
L('l_h2', 'Landing harsh?', 'check your speed')
L('l_h3', 'Landing harsh?', 're-run it until it feels quiet')
L('l_scr', 'Smooth. Controlled. Relaxed.', 'then move up')
L('l_roll', 'Start on small rollers')
L('l_table', 'Then small tabletops', "mistakes don't punish as hard")
L('l_consist', 'Consistency first', 'style, tricks and gaps come after')
g['t_pedals'] = X.tag('t_pedals', [dict(pt=(994, 668), at=(1260, 820), label='Pedals level')])
g['t_feet'] = X.tag('t_feet', [dict(pt=(913, 690), at=(1180, 820), label='Push feet into the transition')])
g['t_chest'] = X.tag('t_chest', [dict(pt=(1057, 262), at=(1300, 200), label='Chest up'),
                                 dict(pt=(951, 600), at=(1260, 760), label='Centered over the BB')])
g['t_grip'] = X.tag('t_grip', [dict(pt=(786, 429), at=(1150, 300), label='Firm grip, not a death grip')])
g['t_angle'] = X.tag('t_angle', [dict(pt=(586, 755), at=(900, 900), label='Match the landing angle')])
g['t_absorb'] = X.tag('t_absorb', [dict(pt=(729, 448), at=(420, 300), label='Arms', anchor='r'),
                                   dict(pt=(1099, 340), at=(1350, 230), label='Legs')])
for n in (1, 2, 3): g[f'run{n}'] = X.run_tag(f'run{n}', n)
g['m1'] = X.mistake('m1', 1, 'Pulling with your arms', 'ride through your feet and legs')
g['m2'] = X.mistake('m2', 2, 'Too fast, too soon', 'get clean takeoff timing first')
g['m3'] = X.mistake('m3', 3, 'Staring at your front tire', 'look ahead to the landing')
g['end'] = X.end('end')
g['wm'] = X.watermark('wm')
O = lambda k, a=0.0, b=None: (g[k], a, b)

SPEECH = 'highpass=f=90,afftdn=nf=-25,acompressor=threshold=-26dB:ratio=3:attack=5:release=120,'


def J(src, ss, out, sp=1.0, z=1.0, z1=None, nat=None, ov=(), **k):
    d = dict(src=src, ss=ss, out=out, speed=sp, zoom=(z, z1 if z1 else z), track=src in ('J1', 'J2'), ov=list(ov), **k)
    d['nat'] = (sp == 1.0) if nat is None else nat
    d.setdefault('natvol', 0.6)
    return d


def V(src, ss, out, sp=1.0, z=1.0, z1=None, ov=(), nat=None, **k):
    d = dict(src=src, ss=ss, out=out, speed=sp, zoom=(z, z1 if z1 else z), ov=list(ov), **k)
    d['nat'] = (sp == 1.0) if nat is None else nat
    d.setdefault('natvol', 0.5)
    return d


def F(src, t, dur, z=2.6, ov=(), **k):
    k.setdefault('track', src in ('J1', 'J2'))
    return dict(src=src, freeze=t, dur=dur, zoom=(z, z * 1.02), ov=list(ov), **k)


def SYNC(src, ss, out, **k):
    return V(src, ss, out, natvol=3.6, afx=SPEECH, sync=True, **k)


def RAMP(src, a, b, c, d_, slow=0.25, z=2.2):
    """real a->b, slow-mo b->c, real c->d (same framing => seamless speed ramp)"""
    return [J(src, a, b, z=z), J(src, b, c, sp=slow, z=z), J(src, c, d_, z=z)]


S = []
# ---- HOOK ----
S.append((45, [
    *RAMP('J1', 0.0, 0.75, 1.35, 2.3, slow=0.25, z=1.6),
    V('HIP', 0.9, 4.3),                      # includes "Good one."
    J('J2', 2.3, 4.4, z=1.4),
    V('VPJ', 6.8, 9.7),
    SYNC('LIP', 0.0, 4.1, z=1.0, z1=1.06),   # "Well today I'm going to show you how to fix that with three quick and easy steps."
    V('PAN', 0.0, 4.2, z=1.0, z1=1.1, ov=[O('title', 0.4, 3.9)]),
    V('FOL', 0.0, 3.6, ov=[O('loc', 0.3)]),
    V('COMP', 0.0, 3.8, nat=False),
    J('J1', 0.3, 2.2, sp=0.5, z=2.2),
    V('LOW', 4.4, 8.4, z=1.0, z1=1.06),
    V('LOW', 23.4, 25.6, z=1.1, center=(.5, .55)),
    V('APPR', 3.0, 6.7, nat=False),
    V('ROLL', 2.3, 6.1, flex=True),
]))
# ---- 01 SPEED ----
S.append((52, [
    V('POV', 2.0, 6.0, ov=[O('ch1', 0.2, 3.7)]),
    V('ROLL', 2.3, 6.1, ov=[O('l_speed', 0.4)]),
    V('APPR', 3.0, 6.7, ov=[O('l_rollers', 0.3)]),
    V('LOW', 23.4, 25.6, sp=0.5, z=1.1, center=(.5, .55)),
    J('J2', 2.3, 2.75, z=2.6),
    F('J2', 2.75, 4.5, z=2.6, ov=[O('t_pedals', 0.2)]),
    J('J2', 2.75, 4.4, z=2.6),
    V('POV', 6.0, 12.8, ov=[O('l_eyes', 0.6, 4.5)]),
    V('FOL', 0.0, 3.6, sp=0.6, ov=[O('l_mash', 0.3)]),
    V('VPJ', 4.6, 9.7, ov=[O('l_momentum', 0.4, 4.6)]),
    V('HIP', 0.9, 3.4, sp=0.5, nat=False, ov=[O('l_loose', 0.4)]),
    J('J1', 0.0, 2.3, z=1.2, flex=True),
]))
# ---- 02 LIP ----
S.append((58, [
    J('J2', 1.0, 2.4, z=1.15, ov=[O('ch2', 0.0)]),
    SYNC('STAND', 0.0, 11.4, z=1.0, z1=1.12),  # "Now we're at the lip... yank with their arms. That's not what you're supposed to do."
    *RAMP('J1', 0.3, 0.65, 1.1, 2.3, slow=0.2, z=2.2),
    J('J2', 2.6, 3.0, z=2.6),
    F('J2', 3.0, 4.5, z=2.6, ov=[O('t_feet', 0.2)]),
    J('J2', 3.0, 3.8, sp=0.25, z=2.4, ov=[O('l_extend', 0.3)]),
    J('J2', 3.8, 4.4, z=2.4),
    F('J1', 0.95, 4.5, z=2.6, ov=[O('t_chest', 0.2)]),
    V('HIP', 0.9, 3.4, sp=0.5, nat=False, ov=[O('l_arc', 0.4)]),
    V('FOL', 0.0, 3.6, sp=0.5, ov=[O('l_bent', 0.4)]),
    V('COMP', 4.0, 7.4, nat=False),
    V('POV', 9.0, 12.8),
    V('VPJ', 7.2, 9.7, sp=0.5, flex=True),
    J('J2', 2.3, 4.4, z=1.3),
]))
# ---- 03 AIR & LANDING ----
S.append((46, [
    J('J1', 0.9, 1.7, sp=0.25, z=2.4, ov=[O('ch3', 0.2, 2.9)]),
    F('J1', 1.3, 4.0, z=2.6, ov=[O('t_grip', 0.2)]),
    J('J2', 3.2, 4.3, sp=0.25, z=2.2, ov=[O('l_spot', 0.3)]),
    J('J1', 1.3, 1.5, z=2.4),
    F('J1', 1.5, 4.0, z=2.4, ov=[O('t_angle', 0.2)]),
    J('J1', 1.5, 1.7, sp=0.3, z=2.4),
    F('J1', 1.7, 4.0, z=2.4, ov=[O('t_absorb', 0.2)]),
    J('J1', 1.7, 2.3, z=2.4),
    V('HIP', 2.0, 4.3, sp=0.5, nat=False, ov=[O('l_quiet', 0.4)]),
    V('VPJ', 7.4, 9.7),
    V('COMP', 7.4, 14.9, nat=False, ov=[O('l_h1', 0.2, 2.5), O('l_h2', 2.5, 4.9), O('l_h3', 4.9, None)]),
    V('PAN', 0.0, 4.2, z=1.1, z1=1.0, flex=True),
    J('J2', 2.3, 4.4, z=1.3),
]))
# ---- PROGRESSION ----
S.append((34, [
    V('LOW', 9.0, 12.5, z=1.0, z1=1.06, ov=[O('ch4', 0.2)]),
    V('HIP', 0.5, 2.6, nat=False),
    V('COMP', 4.0, 14.9, nat=False, ov=[O('run1', 0.2, 3.3), O('run2', 3.4, 6.9), O('run3', 7.0, 10.6), O('l_scr', 1.5, 10.4)]),
    V('ROLL', 2.3, 6.1, ov=[O('l_roll', 0.3)]),
    J('J2', 2.3, 4.4, z=1.4, ov=[O('l_table', 0.1)]),
    V('LIP', 0.0, 4.1, sp=0.7, nat=False, z=1.1, z1=1.0),
    J('J1', 0.0, 2.3, sp=0.5, z=1.8, ov=[O('l_consist', 0.3)], flex=True),
]))
# ---- MISTAKES + WRAP ----
S.append((42, [
    V('LOW', 12.0, 15.0, z=1.06, z1=1.0, ov=[O('ch5', 0.2)]),
    J('J2', 2.6, 3.6, sp=0.25, z=2.4, ov=[O('m1', 0.2)]),
    V('POV', 5.0, 10.0, ov=[O('m2', 0.2)]),
    V('POV', 12.3, 13.9, sp=0.32, ov=[O('m3', 0.2)]),
    J('J1', 0.2, 2.2, z=1.4),
    V('HIP', 0.9, 3.3, nat=False),
    J('J2', 2.4, 4.4, z=1.4),
    V('VPJ', 7.3, 9.7),
    V('FOL', 0.0, 3.0),
    V('COMP', 0.0, 3.5, nat=False),
    V('PAN', 0.0, 4.2, z=1.0, z1=1.12, ov=[O('end', 0.8)], flex=True),
]))


def finalize():
    shots, marks, t = [], [], 0.0
    for target, sh in S:
        fixed = sum(E.shot_dur(s) for s in sh if not s.get('flex'))
        flex = [s for s in sh if s.get('flex')][0]
        need = target - fixed
        if need < 1.5:
            raise SystemExit(f'section {len(marks)} overfull: fixed={fixed:.1f} target={target}')
        if flex.get('freeze') is not None:
            flex['dur'] = need
        else:
            flex['speed'] = round((flex['out'] - flex['ss']) / need, 4)
            if abs(flex['speed'] - 1) > 1e-3: flex['nat'] = False
        marks.append((round(t, 2), target, round(fixed, 1), round(need, 1), flex['src'], flex.get('speed')))
        t += sum(E.shot_dur(s) for s in sh)
        shots += sh
    return shots, marks


if __name__ == '__main__':
    shots, marks = finalize()
    for m in marks: print('section', m)
    print('total', round(sum(E.shot_dur(s) for s in shots), 2), 'shots', len(shots))
    json.dump(shots, open('shots3.json', 'w'), indent=1)
