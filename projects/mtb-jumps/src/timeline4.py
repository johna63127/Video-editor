"""v4: voice-led long-form. Each script sentence owns its shots; real speed by default,
one slow-mo breakdown per step, real-speed breathers between steps, on-camera clips in full."""
import json
import gfx2 as X
import engine as E
from timeline2 import J, V, F, SYNC, RAMP

g = {}
for k in ('title', 'end'): g[k] = getattr(X, k)(k)
g['loc'] = X.location('loc')
g['wm'] = X.watermark('wm')
g['ch1'] = X.chapter('ch1', '01', 'Speed & pumping')
g['ch2'] = X.chapter('ch2', '02', 'Attacking the lip')
g['ch3'] = X.chapter('ch3', '03', 'Air & landing')
g['ch4'] = X.chapter('ch4', 'THE RULE', 'Progression')
g['ch5'] = X.chapter('ch5', 'BEFORE YOU GO', '3 biggest mistakes')
g['m1'] = X.mistake('m1', 1, 'Pulling with your arms', 'ride through your feet and legs')
g['m2'] = X.mistake('m2', 2, 'Too fast, too soon', 'get clean takeoff timing first')
g['m3'] = X.mistake('m3', 3, 'Staring at your front tire', 'look ahead to the landing')
g['t_pedals'] = X.tag('t_pedals', [dict(pt=(994, 668), at=(1260, 820), label='Pedals level')])
g['t_feet'] = X.tag('t_feet', [dict(pt=(913, 690), at=(1180, 820), label='Push your feet into the transition')])
g['t_grip'] = X.tag('t_grip', [dict(pt=(786, 429), at=(1150, 300), label='Firm grip, not a death grip')])
g['t_angle'] = X.tag('t_angle', [dict(pt=(586, 755), at=(900, 900), label='Match the landing angle')])
for n in (1, 2, 3): g[f'run{n}'] = X.run_tag(f'run{n}', n)
O = lambda k, a=0.0, b=None: (g[k], a, b)
UP = dict(mus='up')
WPS = 2.6   # relaxed teaching read

# (section, VO line or None, shots). Picture for a line starts when the line starts.
B = [
 # ---------------- HOOK ----------------
 ('hook', None, [J('J2', 1.0, 4.4, z=1.3, natvol=0.9), V('HIP', 0.9, 4.3, natvol=0.9)]),   # cold open, real sound, "Good one."
 ('hook', "If you're pulling up to jumps feeling sketchy, casing landings, or wondering why your bike feels like it's doing its own thing in the air, this video is for you.",
  [V('POV', 2.0, 5.5), V('VPJ', 6.8, 9.7), J('J1', 0.0, 2.3, z=1.3), V('FOL', 0.4, 3.4)]),
 ('hook', '[ON CAMERA] "Well today I\'m going to show you how to fix that with three quick and easy steps."',
  [SYNC('LIP', 0.0, 4.1, z=1.0, z1=1.06)]),
 ('hook', "Today we're at Westside Bike Park,",
  [V('PAN', 0.0, 4.2, z=1.0, z1=1.08, ov=[O('loc', 0.3, 3.9)])]),
 ('hook', "and in this video I'm breaking down how to get consistent, smooth and confident on MTB jumps, without just sending things blind.",
  [V('LOW', 4.4, 8.4), V('COMP', 0.0, 3.8, nat=False), V('LOW', 23.4, 25.6, z=1.1, center=(.5, .55))]),
 ('hook', "Jumping isn't about brute strength or going crazy fast on day one. It's timing, body position, and building habits on smaller features so bigger ones feel normal.",
  [V('ROLL', 2.6, 6.1), V('APPR', 3.2, 6.7), *RAMP('J1', 0.0, 0.75, 1.35, 2.3, slow=0.3, z=1.6)]),
 ('hook', "Let's get straight into it.",
  [V('LOW', 9.0, 13.5, z=1.0, z1=1.1, center=(.72, .62), ov=[O('title', 0.4, 4.2)], **UP)]),
 # ---------------- 01 SPEED ----------------
 ('01', None, [V('VPJ', 0.0, 3.2, ov=[O('ch1', 0.2, 3.0)], **UP)]),
 ('01', "First thing people mess up before they even hit the jump: speed and pumping.",
  [V('POV', 9.5, 12.3), V('COMP', 8.0, 11.0, nat=False)]),
 ('01', "Too little speed and you're coming up short or casing the knuckle. Too much speed and you're launching way past the sweet spot, before you even have the bike control for it.",
  [V('LOW', 13.5, 21.5, z=1.05, z1=1.3, center=(.72, .62)), J('J1', 0.0, 2.3, z=1.2), V('HIP', 0.9, 3.6)]),
 ('01', "Watch how I use rollers and the approach to set my speed.",
  [J('J2', 0.0, 4.4, z=1.15, natvol=0.9)]),
 ('01', "You want your pedals level, strong foot forward, cranks parallel to the ground, before you get to the transition.",
  [J('J2', 2.3, 2.75, sp=0.35, z=2.6), F('J2', 2.75, 4.6, z=2.6, ov=[O('t_pedals', 0.2)]), J('J2', 2.75, 3.4, z=2.6), J('J2', 3.4, 4.4, z=1.6)]),
 ('01', "Don't be furiously pedaling right up into the lip unless a flat run-in specifically calls for it.",
  [V('FOL', 0.0, 3.6), V('VPJ', 6.8, 9.7)]),
 ('01', "Let momentum do the work, keep your eyes up down the line, and stay loose so the bike can track straight.",
  [V('POV', 5.5, 9.5), V('FOL', 3.6, 7.8)]),
 ('01', None, [J('J1', 0.0, 2.3, z=1.0, natvol=0.9, **UP), V('HIP', 0.9, 3.0, **UP)]),     # breather, real speed
 # ---------------- 02 LIP ----------------
 ('02', None, [J('J2', 0.6, 3.4, z=1.15, ov=[O('ch2', 0.1)], **UP)]),
 ('02', '[ON CAMERA] "Now we\'re at the lip... most of them move back and yank with their arms. That\'s not what you\'re supposed to do."',
  [SYNC('STAND', 0.0, 11.4, z=1.0, z1=1.1)]),
 ('02', "Instead, think about pushing your feet through the bike into the transition, then letting your legs and body extend smoothly as the lip lifts you.",
  [J('J2', 2.6, 3.0, sp=0.5, z=2.6), F('J2', 3.0, 3.6, z=2.6, ov=[O('t_feet', 0.2)]), J('J2', 3.0, 3.8, sp=0.25, z=2.4), J('J2', 3.8, 4.4, z=2.4), V('HIP', 0.9, 2.8)]),
 ('02', "Here it is at full speed.", [J('J2', 1.6, 4.4, z=1.3, natvol=0.9)]),
 ('02', "Keep your chest up, stay centered over the bottom bracket, and let the shape of the jump guide your arc.",
  [*RAMP('J1', 0.3, 0.65, 1.5, 2.3, slow=0.3, z=1.5), J('J2', 2.3, 4.4, sp=0.5, z=1.5)]),
 ('02', "Watch how my knees and elbows stay bent through the lip. When you're stiff, every bump in the dirt pushes you off line. When your knees and elbows stay bent and active, you stay connected to the bike.",
  [V('HIP', 0.9, 3.4, sp=0.5, nat=False), V('POV', 9.5, 12.8), V('COMP', 4.0, 7.4, nat=False), V('VPJ', 6.8, 9.7)]),
 ('02', None, [V('PAN', 0.0, 4.2, z=1.12, z1=1.0, natvol=0.9, **UP)]),                   # breather
 # ---------------- 03 AIR ----------------
 ('03', None, [J('J1', 0.6, 1.4, sp=0.3, z=2.2, ov=[O('ch3', 0.2)], **UP)]),
 ('03', "Once you're in the air, the work is mostly already decided by how you left the lip, so the goal in mid-air isn't panicking or flailing.",
  [J('J1', 1.4, 2.3, sp=0.3, z=2.2), J('J2', 3.2, 4.4, sp=0.4, z=2.0), V('VPJ', 8.6, 9.7, sp=0.4, nat=False), V('HIP', 1.4, 2.4, sp=0.5, nat=False)]),
 ('03', "Stay calm, keep your grip firm but not death-gripped, and spot your landing early.",
  [F('J1', 1.3, 4.6, z=2.6, ov=[O('t_grip', 0.2)]), J('J1', 1.3, 1.5, sp=0.3, z=2.4)]),
 ('03', "As you come down toward the downslope, match the angle of the landing with your bike, and let your arms and legs act like extra suspension when you touch down.",
  [F('J1', 1.5, 3.4, z=2.4, ov=[O('t_angle', 0.2)]), J('J1', 1.5, 2.3, sp=0.3, z=2.4), V('VPJ', 8.8, 9.7, sp=0.3, nat=False), J('J1', 0.0, 2.3, z=1.2, natvol=0.9)]),
 ('03', "A quiet, smooth landing means your speed and trajectory were dialed.",
  [J('J2', 2.3, 4.4, z=1.3, natvol=1.2), V('HIP', 1.4, 4.3, natvol=1.2)]),
 ('03', "If you're slamming down flat or landing harsh, dial it back, check your speed, and re-run the feature until it feels quiet.",
  [V('LOW', 4.4, 8.4, z=1.06, z1=1.0), V('APPR', 3.2, 6.7), J('J2', 0.0, 1.6, z=1.2)]),
 ('03', None, [J('J2', 0.0, 4.4, z=1.0, natvol=0.9, **UP)]),                              # breather
 # ---------------- PROGRESSION ----------------
 ('pro', None, [V('ROLL', 2.6, 6.1, ov=[O('ch4', 0.2)], **UP)]),
 ('pro', "Here's the progression rule I stick to: don't move up just because you cleared a jump once, barely hanging on.",
  [V('FOL', 3.4, 7.8), V('COMP', 0.0, 3.8, nat=False)]),
 ('pro', "Move up when you can hit a feature multiple times in a row, looking smooth, controlled and relaxed.",
  [J('J1', 0.0, 2.3, z=1.3, ov=[O('run1', 0.1)]), J('J2', 2.3, 4.4, z=1.3, ov=[O('run2', 0.1)]), V('HIP', 0.9, 3.3, ov=[O('run3', 0.1)])]),
 ('pro', "Start with small rollers, then move to small tabletops, where a mistake doesn't punish you as hard.",
  [V('ROLL', 2.0, 6.1), V('VPJ', 6.8, 9.7)]),
 ('pro', "Focus on consistency first. Style, tricks and bigger gaps come way easier once your baseline form is locked in.",
  [V('COMP', 8.0, 14.9, nat=False)]),
 # ---------------- MISTAKES + WRAP ----------------
 ('mis', None, [V('LOW', 21.5, 23.4, ov=[O('ch5', 0.1)], **UP), V('LOW', 23.4, 25.6, z=1.1, center=(.5, .55), **UP)]),
 ('mis', "Before we wrap, quick check on the three biggest mistakes to watch out for.", [V('PAN', 0.0, 4.2), J('J2', 0.0, 1.6, z=1.2)]),
 ('mis', "One: pulling up with your arms instead of riding through your feet and legs.",
  [J('J2', 2.3, 3.8, sp=0.3, z=2.4, ov=[O('m1', 0.1)]), SYNC('STAND', 9.0, 10.6, z=1.1)]),     # callback: "That's not what you're supposed to do."
 ('mis', "Two: going too fast before you have clean takeoff timing.",
  [V('POV', 8.0, 12.0, ov=[O('m2', 0.1)])]),
 ('mis', "Three: staring right at your front tire instead of looking ahead to the landing.",
  [V('POV', 12.3, 13.9, sp=0.5, ov=[O('m3', 0.1)]), J('J1', 0.0, 2.3, z=1.3)]),
 ('mis', "Drop a comment if there's a specific jump or skill you want me to break down next, hit subscribe if you're riding and progressing too, and I'll catch you in the next one.",
  [J('J2', 1.0, 4.4, z=1.2, **UP), V('VPJ', 6.8, 9.7, **UP), V('HIP', 0.9, 3.3, **UP), V('FOL', 0.4, 2.6, **UP), J('J1', 0.0, 2.3, z=1.0, **UP)]),
 ('end', None, [V('PAN', 0.0, 4.2, z=1.0, z1=1.12, ov=[O('end', 0.5)], **UP), V('LOW', 26.0, 29.0, nat=False, **UP)]),
]


def vo_dur(line):
    if line is None or line.startswith('[ON CAMERA]'): return 0
    return len(line.split()) / WPS + 0.5


if __name__ == '__main__':
    shots, sheet, t = [], [], 0.0
    for sec, line, sh in B:
        d = sum(E.shot_dur(s) for s in sh)
        need = vo_dur(line)
        flag = '  <-- picture short by %.1fs' % (need - d) if need - d > 0.4 else ''
        sheet.append((round(t, 1), round(d, 1), sec, line, round(need, 1)))
        print(f'{int(t//60)}:{t%60:05.2f} {d:5.1f}s vo~{need:4.1f}s [{sec}] {(line or "--")[:70]}{flag}')
        t += d
        shots += sh
    print('total', round(t, 1), 'shots', len(shots))
    json.dump(shots, open('shots4.json', 'w'), indent=1)
    json.dump(sheet, open('sheet4.json', 'w'), indent=1)
