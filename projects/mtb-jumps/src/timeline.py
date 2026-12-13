import json, sys
import gfx as Gx
import engine as E

g = {}
def C(name, *a, **k): g[name] = Gx.callout(name, *a, **k); return g[name]

# ---------- graphics ----------
g['title'] = Gx.title_card('title')
g['loc'] = Gx.location_tag('loc')
for i, s in enumerate(['FEELING *SKETCHY?* 😬', 'CASING *LANDINGS?* 💀', 'BIKE DOING ITS *OWN THING?* 🤔']):
    g[f'q{i}'] = Gx.chip(f'q{i}', s)
C('csc', '*CONSISTENT* · SMOOTH · CONFIDENT')
C('notbrute', 'NOT ~BRUTE STRENGTH~. NOT ~CRAZY SPEED~.')
C('tbh', '*TIMING* · *BODY POSITION* · *HABITS* 🧠')
C('small', '*SMALL FEATURES* FIRST', 'so the big ones feel normal')
for n, t in [(1, 'SPEED CONTROL\n& PUMPING'), (2, 'ATTACKING\nTHE LIP'), (3, 'MID-AIR CALM\n& THE LANDING'), (4, 'PROGRESS WITHOUT\nTHE SKETCHY MOMENTS')]:
    g[f'step{n}'] = Gx.step_card(f'step{n}', n, t)
for s in range(4): g[f'prof{s}'] = Gx.jump_profile(f'profile{s}', s)
for s in range(2): g[f'loose{s}'] = Gx.loose_stiff(f'loose{s}', s)
for s in range(2): g[f'land{s}'] = Gx.landing_angle(f'land{s}', s)
for s in range(3): g[f'lad{s}'] = Gx.ladder(f'ladder{s}', s)
C('mess', 'PEOPLE MESS UP *BEFORE THE JUMP* 👀', 'speed + pumping')
C('rollers', 'USE THE *ROLLERS* TO SET YOUR SPEED')
C('mash', "~DON'T~ MASH THE PEDALS INTO THE LIP ❌", 'unless a flat run-in calls for it')
C('momentum', 'LET *MOMENTUM* DO THE WORK')
C('eyes', '*EYES UP* 👀 DOWN THE LINE')
C('loose_track', 'STAY LOOSE', 'so the bike tracks straight')
g['pedals'] = Gx.pointer('pedals', [dict(pt=(994, 668), at=(1240, 800), label='*PEDALS LEVEL*'),
                                     dict(pt=(1010, 700), at=(1240, 930), label='STRONG FOOT FORWARD 💪', kind='line')])
g['cranks'] = Gx.callout('cranks', 'CRANKS *PARALLEL* TO THE GROUND', 'set it before the transition', pos='tl')
C('clicks', 'WHERE IT *CLICKS*... OR ~STALLS~')
g['yank'] = Gx.pointer('yank', [dict(pt=(903, 410), at=(1150, 300), label='~YANKING THE BARS~ = BUCKED 💀', color=Gx.RED)])
g['pushfeet'] = Gx.pointer('pushfeet', [dict(pt=(913, 690), at=(913, 470), kind='arrow'),
                                         dict(pt=(0, 0), at=(1130, 560), label='*PUSH YOUR FEET* INTO IT', kind='line')])
g['extend'] = Gx.pointer('extend', [dict(pt=(1000, 380), at=(1000, 620), kind='arrow'),
                                     dict(pt=(0, 0), at=(1130, 560), label='THEN *EXTEND* AS IT LIFTS YOU', kind='line')])
C('pushext', '*PUSH* → *EXTEND*')
g['chest'] = Gx.pointer('chest', [dict(pt=(1057, 262), at=(1300, 200), label='*CHEST UP*'),
                                   dict(pt=(951, 600), at=(1300, 820), label='CENTERED OVER *THE BB*')])
C('arc', 'LET THE JUMP *SHAPE YOUR ARC*')
C('bent', 'KNEES & ELBOWS *BENT + ACTIVE*')
C('connected', 'STAY *CONNECTED* TO THE BIKE')
C('decided', 'THE WORK IS DONE *AT THE LIP*')
g['calm'] = Gx.pointer('calm', [dict(pt=(786, 429), at=(1180, 330), label='FIRM GRIP, *NOT A DEATH GRIP*')],
                       header='STAY CALM. NO FLAILING 😤')
g['spot'] = Gx.pointer('spot', [dict(pt=(560, 560), at=(870, 200), kind='arrow'),
                                 dict(pt=(0, 0), at=(1060, 200), label='*SPOT YOUR LANDING* EARLY 👀', kind='line')])
C('match', 'MATCH THE *LANDING ANGLE*')
g['susp'] = Gx.pointer('susp', [dict(pt=(1099, 340), at=(1340, 250), label='*LEGS*'),
                                 dict(pt=(729, 448), at=(330, 300), label='*ARMS*', anchor='r')],
                       header='ARMS + LEGS = EXTRA SUSPENSION')
C('quiet', '*QUIET LANDING* = YOU DIALED IT ✅')
for k in range(4):
    g[f'harsh{k}'] = Gx.list_card(f'harsh{k}', 'LANDING HARSH?', ['DIAL IT BACK', 'CHECK YOUR SPEED', 'RE-RUN UNTIL IT FEELS QUIET'], k)
C('onceno', "CLEARED IT ONCE, ~BARELY HANGING ON?~", "that's not the time to move up", color=Gx.RED)
for n in (1, 2, 3): g[f'rep{n}'] = Gx.rep_tag(f'rep{n}', n)
C('scr', '*SMOOTH* · *CONTROLLED* · *RELAXED*')
C('l1', '1. *SMALL ROLLERS*')
C('l2', '2. *SMALL TABLETOPS*', "mistakes don't punish as hard")
C('consist', '*CONSISTENCY* FIRST 🎯', 'style, tricks & gaps come easier after')
C('baseline', 'LOCK IN YOUR *BASELINE FORM* 🔒'.replace(' 🔒',''))
g['m0'] = Gx.chip('m0', '~3 BIGGEST MISTAKES~ ⚠️', y=430, color=Gx.RED, size=120)
g['m1'] = Gx.mistake_card('m1', 1, 'PULLING WITH\nYOUR ARMS', 'RIDE THROUGH YOUR FEET & LEGS')
g['m2'] = Gx.mistake_card('m2', 2, 'TOO FAST,\nTOO SOON', 'GET CLEAN TAKEOFF TIMING FIRST')
g['m3'] = Gx.mistake_card('m3', 3, 'STARING AT YOUR\nFRONT TIRE', 'LOOK AHEAD TO THE LANDING')
g['end'] = Gx.end_card('end')
g['wm'] = Gx.watermark('wm')

O = lambda k, a=0.0, b=None: (g[k], a, b)

# ---------- shots ----------
# helpers
def J(src, ss, out, sp=1.0, z=1.0, z1=None, nat=None, ov=(), **k):
    d = dict(src=src, ss=ss, out=out, speed=sp, zoom=(z, z1 if z1 else z), track=src in ('J1', 'J2'), ov=list(ov), **k)
    d['nat'] = (sp == 1.0) if nat is None else nat
    return d
def V(src, ss, out, sp=1.0, z=1.0, z1=None, ov=(), **k):
    d = dict(src=src, ss=ss, out=out, speed=sp, zoom=(z, z1 if z1 else z), ov=list(ov), nat=(sp == 1.0), **k)
    return d
def F(src, t, dur, z=2.6, z1=None, ov=(), **k):
    k.setdefault('track', src in ('J1', 'J2'))
    d = dict(src=src, freeze=t, dur=dur, zoom=(z, z1 if z1 else z * 1.04), ov=list(ov), **k)
    return d

S = []  # list of (section_target_seconds, [shots], flex_index)

S.append((45, [
    J('J1', 0.0, 2.3, z=1.5),
    V('LIP', 0.0, 4.0, z=1.0, z1=1.08, ov=[O('q0', 0.3, 3.9)]),
    V('HIP', 0.9, 3.4, ov=[O('q1', 0.1, 2.4)]),
    J('J2', 2.3, 4.4, z=1.4, ov=[O('q2', 0.1, 2.0)]),
    V('PAN', 0.0, 4.2, z=1.0, z1=1.1, ov=[O('loc', 0.4)]),
    V('FOL', 0.0, 3.6),
    V('COMP', 0.0, 3.8, ov=[O('csc', 0.4)]),
    V('STAND', 0.0, 6.0, z=1.0, z1=1.12, ov=[O('notbrute', 0.8, 5.8)]),
    V('VPJ', 6.8, 9.7),
    J('J1', 0.3, 2.2, sp=0.5, z=2.2, ov=[O('tbh', 0.3)]),
    V('LOW', 4.4, 8.4, z=1.0, z1=1.06, ov=[O('small', 0.4)]),
    V('LOW', 9.0, 15.0, z=1.0, z1=1.08, ov=[O('title', 0.2)], flex=True),
]))
S.append((60, [
    V('POV', 2.0, 5.0, ov=[O('step1')]),
    V('ROLL', 2.3, 6.1, ov=[O('mess', 0.3)]),
    F('J2', 1.0, 12.0, z=1.0, z1=1.03, track=False, center=(.5, .5),
      ov=[O('prof0', 0.0, 3.5), O('prof1', 3.5, 7.5), O('prof2', 7.5, 11.5), O('prof3', 11.5, None)], flex=True),
    V('APPR', 3.0, 6.7, ov=[O('rollers', 0.3)]),
    V('POV', 5.0, 9.0),
    J('J2', 2.3, 3.0, sp=0.25, z=2.4),
    F('J2', 2.75, 7.0, z=2.6, ov=[O('pedals', 0.2), O('cranks', 3.0)]),
    V('LOW', 23.4, 25.6, sp=0.5, z=1.1, center=(.5, .55), ov=[O('mash', 0.3)]),
    V('FOL', 0.0, 3.6, ov=[O('momentum', 0.2)]),
    V('POV', 9.0, 12.8, ov=[O('eyes', 0.2)]),
    V('VPJ', 4.6, 9.7, ov=[O('loose_track', 0.5)]),
    J('J1', 0.0, 2.3, z=1.2),
]))
S.append((75, [
    V('LIP', 0.0, 4.0, z=1.15, z1=1.0, ov=[O('step2')]),
    J('J1', 0.5, 1.1, sp=0.25, z=2.4, ov=[O('clicks', 0.2)]),
    F('J1', 0.75, 7.0, z=2.6, ov=[O('yank', 0.8)]),
    F('J2', 3.0, 9.0, z=2.6, ov=[O('pushfeet', 0.3, 4.6), O('extend', 4.6)]),
    J('J2', 2.8, 3.7, sp=0.25, z=2.4, ov=[O('pushext', 0.3)]),
    F('J1', 0.95, 7.0, z=2.6, ov=[O('chest', 0.3)]),
    V('HIP', 0.9, 3.4, sp=0.5, ov=[O('arc', 0.4)]),
    F('J2', 1.0, 12.0, z=1.0, z1=1.03, track=False, center=(.5, .5), ov=[O('loose0', 0, 6.0), O('loose1', 6.0)], flex=True),
    V('FOL', 0.0, 3.6, sp=0.5, ov=[O('bent', 0.4)]),
    V('POV', 9.0, 12.8, ov=[O('connected', 0.2)]),
    V('COMP', 4.0, 7.4),
    V('VPJ', 7.2, 9.7, sp=0.5),
    J('J2', 2.3, 4.4, z=1.3),
]))
S.append((58, [
    F('J1', 1.25, 3.5, z=1.6, z1=1.8, ov=[O('step3')]),
    J('J1', 0.9, 1.7, sp=0.25, z=2.4, ov=[O('decided', 0.3)]),
    F('J1', 1.3, 6.0, z=2.6, ov=[O('calm', 0.3)]),
    F('J2', 3.5, 5.0, z=2.2, ov=[O('spot', 0.3)]),
    J('J2', 3.3, 4.3, sp=0.25, z=2.2, ov=[O('match', 0.3)]),
    F('J2', 1.0, 9.0, z=1.0, z1=1.03, track=False, center=(.5, .5), ov=[O('land0', 0, 6.0), O('land1', 6.0)], flex=True),
    F('J1', 1.7, 5.0, z=2.4, ov=[O('susp', 0.3)]),
    V('HIP', 2.0, 4.3, sp=0.5, ov=[O('quiet', 0.4)]),
    V('VPJ', 7.4, 9.7),
    V('COMP', 7.4, 14.9, ov=[O('harsh0', 0.2, 1.6), O('harsh1', 1.6, 3.4), O('harsh2', 3.4, 5.2), O('harsh3', 5.2, 7.3)]),
    J('J2', 2.3, 4.4, z=1.3),
]))
S.append((42, [
    V('STAND', 0.0, 3.5, z=1.1, z1=1.0, ov=[O('step4')]),
    V('HIP', 0.5, 4.3, ov=[O('onceno', 0.2)]),
    V('COMP', 4.0, 14.9, ov=[O('rep1', 0.2, 3.3), O('rep2', 3.4, 6.9), O('rep3', 7.0, 10.8), O('scr', 1.0, 10.6)]),
    F('J2', 1.0, 9.0, z=1.0, z1=1.03, track=False, center=(.5, .5),
      ov=[O('lad0', 0, 3), O('lad1', 3, 6), O('lad2', 6)], flex=True),
    V('ROLL', 2.3, 6.1, ov=[O('l1', 0.2)]),
    J('J2', 2.3, 4.4, z=1.4, ov=[O('l2', 0.1)]),
    J('J1', 0.0, 2.3, sp=0.5, z=1.8, ov=[O('consist', 0.3)]),
    V('LIP', 0.0, 4.0, z=1.0, z1=1.1, ov=[O('baseline', 0.3)]),
]))
S.append((50, [
    V('PAN', 0.0, 3.0, z=1.1, z1=1.0, ov=[O('m0', 0.1)]),
    J('J2', 2.6, 4.0, sp=0.25, z=2.4, ov=[O('m1', 0.2)]),
    V('POV', 5.0, 10.0, ov=[O('m2', 0.2)]),
    V('POV', 12.3, 13.9, sp=0.32, ov=[O('m3', 0.2)]),
    J('J1', 0.2, 2.2, z=1.4),
    V('HIP', 0.9, 3.3),
    J('J2', 2.4, 4.4, z=1.4),
    V('VPJ', 7.3, 9.7),
    V('FOL', 0.0, 3.0),
    V('COMP', 0.0, 3.5),
    V('STAND', 0.0, 11.4, z=1.0, z1=1.15, ov=[O('end', 0.6)], flex=True),
]))


def finalize():
    shots, marks, t = [], [], 0.0
    for target, sh, in [(a, b) for a, b in S]:
        fixed = sum(E.shot_dur(s) for s in sh if not s.get('flex'))
        flex = [s for s in sh if s.get('flex')][0]
        need = target - fixed
        if flex.get('freeze') is not None:
            flex['dur'] = need
        else:
            flex['speed'] = round((flex['out'] - flex['ss']) / need, 4)
            if abs(flex['speed'] - 1) > 1e-3:
                flex['nat'] = False
        if need < 2:
            raise SystemExit(f'section {len(marks)} overfull: fixed={fixed:.1f} target={target}')
        marks.append((round(t, 2), target, round(fixed, 1), round(need, 1)))
        t += sum(E.shot_dur(s) for s in sh)
        shots += sh
    return shots, marks


if __name__ == '__main__':
    shots, marks = finalize()
    for m in marks: print('section start/target/fixed/flex', m)
    print('total', sum(E.shot_dur(s) for s in shots), 'shots', len(shots))
    json.dump(shots, open('shots.json', 'w'), indent=1)
