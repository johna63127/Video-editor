"""Jump farther: ~5 min tutorial. Voice leads, picture answers each sentence; every technique says WHY.
Same engine and grammar as v6 (tease, music stop/drop, punch-ins, rewind gag, beat-snapped cards)."""
import json, subprocess
import gfx2 as X
import engine as E
from timeline2 import J, V, F, SYNC, RAMP

g = {}
g['title'] = X.title('f7_title', 'JUMP FARTHER', 'SPEED · PRELOAD · POP · LANDING')
g['end'] = X.end('end')
g['loc'] = X.location('loc')
for k, n, t in [('c1', '01', 'Approach speed'), ('c2', '02', 'Body position'), ('c3', '03', 'Preload'),
                ('c4', '04', 'Takeoff'), ('c5', '05', 'Air control'), ('c6', '06', 'Landing'),
                ('c7', 'FIX IT', '4 common mistakes')]:
    g[k] = X.chapter('f7_' + k, n, t)
g['m1'] = X.mistake('f7_m1', 1, 'Casing', 'a little more speed + preload and pop')
g['m2'] = X.mistake('f7_m2', 2, 'Overshooting', 'scrub speed before the run-in')
g['m3'] = X.mistake('f7_m3', 3, 'Going nose-heavy', 'heels down, hips centered, brakes off')
g['m4'] = X.mistake('f7_m4', 4, 'Riding too stiff', 'soft knees and elbows')
g['t_heels'] = X.tag('f7_t_heels', [dict(pt=(994, 668), at=(1080, 860), label='Pedals level, heels down')])
g['t_push'] = X.tag('f7_t_push', [dict(pt=(913, 690), at=(1080, 840), label='Push into the transition')])
g['t_drive'] = X.tag('f7_t_drive', [dict(pt=(913, 690), at=(1120, 840), label='Drive through your feet')])
g['t_loose'] = X.tag('f7_t_loose', [dict(pt=(786, 429), at=(1150, 300), label='Loose arms, small inputs')])
g['t_angle'] = X.tag('f7_t_angle', [dict(pt=(586, 755), at=(900, 900), label='Match the landing angle')])
for n in (1, 2, 3): g[f'run{n}'] = X.run_tag(f'run{n}', n)
O = lambda k, a=0.0, b=None: (g[k], a, b)
UP = dict(mus='up'); TZ = dict(mus='tease'); OFF = dict(mus='off')
WPS = 2.9                      # confident YouTube pace
BEAT, BAR = 0.5, 2.0           # bed is 120 BPM
STF = dict(z=1.4, center=(.47, .42))


def P(*ps, dur, **k):
    return dict(panels=[dict(src=a, ss=b) for a, b in ps], dur=dur, ov=[], **k)


B = [
 # ================= HOOK 0:00-0:20 =================
 ('tease', None, [J('J2', 2.4, 3.4, z=1.35, **TZ), J('J1', 0.5, 0.75, z=1.6, **TZ), J('J1', 0.75, 1.25, sp=0.3, z=1.6, **TZ),
                  J('J1', 1.25, 1.85, z=1.6, **TZ), P(('VPJ', 7.45), ('HIP', 0.95), ('COMP', 2.35), dur=1.5, **TZ)]),
 ('tease', None, [V('HIP', 1.2, 4.3, natvol=1.3, mus='stop', stop_at=1.0)]),
 ('hook', "Want to jump farther? Most riders think the answer is more speed. It isn't. Distance comes from how you load the bike and use the lip, and that's what we're fixing today.",
  [V('POV', 2.0, 5.5, **OFF), V('VPJ', 6.0, 9.7, **OFF), *[dict(x, **OFF) for x in RAMP('J1', 0.0, 0.75, 1.35, 2.2, slow=0.3, z=1.5)], V('FOL', 0.4, 1.8, **OFF)]),
 # ================= INTRO 0:20-1:00 =================
 ('intro', "We're at Westside Bike Park.",
  [V('PAN', 0.0, 4.2, z=1.0, z1=1.08, ov=[O('loc', 0.3, 3.9)], drop=True, **UP)]),
 ('intro', "Quick fundamentals. A jump is two curves: the takeoff sends you up and forward, the landing catches you on the way down. Leave the lip with the right speed and a centered body, and the bike follows that curve instead of fighting it.",
  [V('LOW', 4.4, 7.4), J('J2', 1.2, 4.4, z=1.15, natvol=0.9), J('J2', 2.3, 4.4, sp=0.5, z=1.5), V('COMP', 4.6, 7.2, nat=False), J('J1', 0.0, 2.3, z=1.2)]),
 ('intro', "Learn all of this on small tabletops first, where coming up short just means rolling out on the deck.",
  [V('HIP', 0.9, 2.6), V('APPR', 3.2, 6.7), V('GRASS', 19.0, 21.6)]),
 ('intro', None, [V('LOW', 9.5, 13.0, z=1.0, z1=1.1, center=(.72, .62), ov=[O('title', 0.4, 3.4)], snap=True, **UP)]),
 # ================= 01 APPROACH SPEED =================
 ('01', "Speed decides your distance more than anything else. Too slow and you case it. Too fast and you overshoot into the flat.",
  [V('VPJ', 0.0, 3.2, ov=[O('c1', 0.1, 3.0)], snap=True), J('J2', 1.2, 4.4, z=1.15, natvol=0.9), V('HIP', 0.9, 2.6)]),
 ('01', "So find it gradually. Roll the jump first, then add a little speed each run until you're landing on the backside of the deck.",
  [V('FOL', 5.5, 7.8), J('J1', 0.0, 2.3, z=1.3, ov=[O('run1', 0.1)]), J('J2', 2.3, 4.4, z=1.3, ov=[O('run2', 0.1)]), V('HIP', 0.9, 3.0, ov=[O('run3', 0.1)])]),
 ('01', "Pump the rollers instead of pedaling, so you hit every lip at the same speed. Same speed in, same distance out.",
  [V('POV', 5.0, 9.5), V('ROLL', 2.6, 6.1)]),
 ('01', "And do your braking before the run-in, not on the jump face. Braking there compresses your fork and throws your weight forward right as you leave the lip.",
  [V('POV', 9.5, 12.3), J('J2', 1.8, 3.4, sp=0.5, z=1.6), V('VPJ', 7.2, 9.7), V('GRASS', 19.0, 20.7)]),
 # ================= 02 BODY POSITION =================
 ('02', "Before takeoff, get into your attack position: pedals level, heels dropped, knees and elbows bent, hips centered over the bottom bracket.",
  [J('J2', 0.6, 2.3, z=1.15, ov=[O('c2', 0.1)], snap=True), J('J2', 2.3, 2.75, sp=0.35, z=2.6), F('J2', 2.75, 4.6, z=2.6, ov=[O('t_heels', 0.2)]), J('J2', 2.75, 3.4, z=2.6)]),
 ('02', "Why centered? The bike pitches up the lip and rotates underneath you. Weight back, the front lifts first and you can loop out. Weight forward, the rear kicks up and you nose-dive.",
  [*RAMP('J1', 0.3, 0.65, 1.5, 2.3, slow=0.3, z=1.5), J('J2', 2.3, 4.4, sp=0.5, z=1.5), V('HIP', 0.9, 2.6, sp=0.5, nat=False)]),
 ('02', "Heels down keeps your weight driving through the pedals, so the rear wheel follows the lip instead of bucking you.",
  [V('COMP', 4.0, 7.4, nat=False), V('VPJ', 7.2, 9.7), V('FOL', 0.4, 1.8)]),
 # ================= 03 PRELOAD =================
 ('03', "Now the part that actually adds distance: preload. Think about jumping off the ground. You crouch first.",
  [J('J2', 1.6, 3.4, z=1.3, ov=[O('c3', 0.1)], snap=True), V('POV', 7.9, 11.0), J('J2', 2.3, 2.75, sp=0.35, z=2.6)]),
 ('03', "On the bike, push down into the bottom of the transition with your arms and legs. You're compressing your tires and suspension.",
  [J('J2', 2.6, 3.0, sp=0.5, z=2.6), F('J2', 3.0, 4.0, z=2.6, ov=[O('t_push', 0.2)]), J('J2', 3.0, 3.8, sp=0.25, z=2.4)]),
 ('03', "Then extend as you ride up the face, so that push finishes right as your wheels reach the lip.",
  [J('J2', 3.8, 4.4, z=2.4), *RAMP('J1', 0.5, 0.75, 1.35, 2.0, slow=0.3, z=1.6), V('VPJ', 7.5, 9.7, sp=0.5, nat=False)]),
 ('03', "The curve of the ramp turns that push into lift, and your suspension rebounds with it. Too early and the energy's gone before the lip. Too late and it kicks you.",
  [J('J2', 1.6, 4.4, z=1.3, natvol=0.9), V('HIP', 1.2, 2.4, sp=0.5, nat=False), V('COMP', 2.0, 3.8, nat=False), J('J1', 0.0, 2.3, z=1.0, natvol=0.9), V('FOL', 3.6, 5.2)]),
 # ================= 04 TAKEOFF =================
 ('04', "At the lip, your pop comes from your legs, not your arms.",
  [J('J2', 2.0, 3.4, sp=0.5, z=1.6, ov=[O('c4', 0.1)], snap=True), V('VPJ', 7.6, 9.2)]),
 ('04', '[ON CAMERA] "Most of them, they move back and yank with their arms. That\'s not what you\'re supposed to do."',
  [SYNC('STAND', 5.8, 9.3, z=1.04, z1=1.1, fout=0.01), SYNC('STAND', 9.3, 10.7, fin=0.01, **STF)]),
 ('04', None, [J('J2', 2.3, 4.4, sp=3.0, z=1.3, reverse=True, nat=False)]),          # rewind the tape
 ('04', "Yanking the bars pulls your weight back and lifts the front, and that's how riders loop out. Instead, drive through your feet and let your hips rise, with your arms just following the bike up.",
  [V('HIP', 0.9, 3.4, sp=0.5, nat=False), J('J2', 2.6, 3.0, sp=0.5, z=2.6), F('J2', 3.0, 3.0, z=2.6, ov=[O('t_drive', 0.2)]), J('J2', 3.0, 3.8, sp=0.25, z=2.4), J('J2', 3.8, 4.4, z=2.4)]),
 ('04', "Done right, both wheels leave the lip on the same arc and the bike stays level. Here it is at full speed.",
  [J('J2', 1.6, 4.4, z=1.3, natvol=0.9), J('J1', 0.0, 2.3, z=1.2, natvol=0.9), V('HIP', 0.9, 3.6)]),
 # ================= 05 AIR CONTROL =================
 ('05', "In the air, relax. Bend your arms and legs and let the bike come up toward you.",
  [J('J1', 0.6, 1.4, sp=0.3, z=2.2, ov=[O('c5', 0.1)], snap=True), J('J1', 1.4, 2.3, sp=0.3, z=2.2), V('VPJ', 8.6, 9.2, sp=0.4, nat=False)]),
 ('05', "Bike and body balance each other. Push the bars forward and the nose drops. Draw them back and it comes up. Keep it small, because whatever you do to the bike, your body moves the opposite way.",
  [F('J1', 1.3, 4.5, z=2.6, ov=[O('t_loose', 0.2)]), J('J1', 1.3, 1.5, sp=0.3, z=2.4), J('J2', 3.2, 4.4, sp=0.4, z=2.0),
   V('HIP', 1.4, 2.4, sp=0.5, nat=False), V('COMP', 2.4, 3.8, sp=0.5, nat=False)]),
 ('05', "And spot your landing as early as you can. Your body follows your eyes.",
  [V('POV', 9.1, 12.3), J('J1', 0.0, 2.3, z=1.2, natvol=0.9)]),
 # ================= 06 LANDING =================
 ('06', "For the landing, match the bike to the angle of the downslope, both wheels touching together, or the rear just slightly first.",
  [J('J2', 3.6, 4.4, sp=0.4, z=2.0, ov=[O('c6', 0.1)], snap=True), F('J1', 1.5, 3.2, z=2.4, ov=[O('t_angle', 0.2)]), J('J1', 1.5, 2.3, sp=0.3, z=2.4)]),
 ('06', "Then let your arms and legs soak up the impact like extra suspension.",
  [V('VPJ', 8.8, 9.7, sp=0.3, nat=False), V('HIP', 1.8, 2.6, sp=0.4, nat=False)]),
 ('06', "Why the downslope? It turns the drop into forward speed. Land on the flat and you lose your momentum and take the whole hit through your wrists and knees.",
  [J('J2', 2.3, 4.4, z=1.3, natvol=1.2), V('HIP', 1.4, 2.6, natvol=1.2), V('COMP', 8.0, 11.0, nat=False), V('FOL', 3.6, 7.8)]),
 ('06', "Stay off the brakes until you've landed and you're rolling straight.",
  [V('LOW', 23.4, 25.6, z=1.1, center=(.5, .55)), V('GRASS', 19.0, 21.5)]),
 # ================= MISTAKES 3:45-4:35 =================
 ('fix', None, [V('LOW', 21.5, 23.4, ov=[O('c7', 0.1)], snap=True, **UP)]),
 ('fix', "Casing. You came up short, usually from too little speed or no pop. Add speed in small steps, and if you do case it, stay loose and let your legs absorb the hit.",
  [J('J2', 2.3, 3.8, sp=0.3, z=2.4, ov=[O('m1', 0.1)]), V('FOL', 0.0, 3.6), V('ROLL', 2.6, 4.6), J('J2', 0.0, 1.6, z=1.2)]),
 ('fix', "Overshooting. Too much speed, and you land in the flat. Scrub a little speed before the run-in, and back it off until you're landing on the downslope.",
  [V('COMP', 0.0, 3.8, nat=False, ov=[O('m2', 0.1)]), V('VPJ', 6.1, 9.7), V('POV', 8.0, 10.5)]),
 ('fix', "Going nose-heavy. That's your weight too far forward, or braking on the lip, so the rear wheel bucks you toward the bars. Heels down, hips centered, brakes off before the face.",
  [V('POV', 12.3, 13.9, sp=0.5, z=1.0, z1=1.7, center=(.5, .78), ov=[O('m3', 0.1)]), F('J2', 2.75, 3.0, z=2.6, ov=[O('t_heels', 0.2)]), J('J2', 2.75, 3.4, z=2.6),
   J('J1', 0.0, 2.3, z=1.3), V('HIP', 0.9, 2.9)]),
 ('fix', "Riding too stiff. Locked arms and legs pass every kick from the lip straight into your body. Keep your knees and elbows soft, and breathe out on the way up.",
  [V('HIP', 0.9, 3.4, sp=0.5, nat=False, ov=[O('m4', 0.1)]), V('POV', 9.5, 12.8), V('COMP', 4.0, 6.6, nat=False)]),
 # ================= RECAP + OUTRO 4:35-5:00 =================
 ('recap', "So: speed sets your distance, a centered body keeps the bike level, preload and pop give you lift, stay loose in the air, and match the landing.",
  [P(('FOL', 0.3), ('VPJ', 7.2), ('COMP', 4.6), dur=4.0, snap=True), J('J2', 1.6, 4.4, z=1.3), J('J1', 0.0, 2.3, z=1.2), V('GRASS', 19.0, 20.2)]),
 ('recap', "Jumping farther is something you build. Five clean runs in a row before you add speed, and only on jumps you're ready for.",
  [V('ROLL', 2.6, 6.1), V('APPR', 3.2, 6.7), J('J1', 0.0, 2.3, z=1.0, natvol=0.9)]),
 ('recap', "Drop a comment with the jump you're working on, and I'll see you on the next one.",
  [V('VPJ', 6.1, 9.7), V('PAN', 0.0, 2.6, z=1.12, z1=1.05)]),
 ('end', None, [V('HIP', 1.2, 4.3, natvol=1.3, mus='vo')]),                                 # bookend: "Good one."
 ('end', None, [V('LOW', 26.0, 32.0, z=1.0, z1=1.06, nat=False, ov=[O('end', 0.4)], **UP)]),
]


def vo_dur(line):
    if line is None or line.startswith('[ON CAMERA]'): return 0
    return len(line.split()) / WPS + 0.4


def nudge(s, dt):
    if s.get('panels') or s.get('freeze') is not None:
        s['dur'] = round(s['dur'] + dt, 4)
    else:
        s['out'] = round(s['out'] + dt * s.get('speed', 1.0), 4)


if __name__ == '__main__':
    LIM = {k: float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                   capture_output=True, text=True).stdout) - 0.05 for k, (p, o) in E.SRC.items()}
    flat = [(bi, s) for bi, (_, _, sh) in enumerate(B) for s in sh]
    shots = [s for _, s in flat]
    t, starts = 0.0, []
    for i, s in enumerate(shots):
        if s.get('drop'): T0 = t
        if s.get('snap') and i > 0:
            rel = t - T0
            tgt = round(rel / BAR) * BAR
            if abs(tgt - rel) > 0.75: tgt = round(rel / BEAT) * BEAT
            dt = round((tgt - rel) * 30) / 30
            p = shots[i - 1]
            if dt > 0 and 'out' in p and not p.get('panels') and p['out'] + dt * p.get('speed', 1.0) > LIM[p['src']]:
                tgt = (rel // BEAT) * BEAT
                dt = round((tgt - rel) * 30) / 30
            if abs(dt) > 1e-6:
                nudge(p, dt)
                t = starts[-1] + E.shot_dur(p)
        starts.append(t)
        t += E.shot_dur(s)
    TOTAL = t
    sheet, bt = [], {}
    for (bi, s), st in zip(flat, starts):
        bt.setdefault(bi, [st, 0.0]); bt[bi][1] += E.shot_dur(s)
    for bi, (sec, line, sh) in enumerate(B):
        st, d = bt[bi]
        need = vo_dur(line)
        flag = '  <-- picture short by %.1fs' % (need - d) if need - d > 0.4 else ''
        sheet.append((round(st, 2), round(d, 2), sec, line, round(need, 1)))
        print(f'{int(st//60)}:{st%60:05.2f} {d:5.1f}s vo~{need:4.1f}s [{sec}] {(line or "--")[:60]}{flag}')
    print('total', round(TOTAL, 2), 'shots', len(shots), 'T0', round(T0, 3))
    for s in shots: s.pop('snap', None)
    json.dump(dict(T0=T0, shots=shots), open('shots7.json', 'w'), indent=1)
    json.dump(sheet, open('sheet7.json', 'w'), indent=1)
