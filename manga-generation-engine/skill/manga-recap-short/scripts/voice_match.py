"""Score candidate narration wavs against a voice profile (what the reference narrator does: pitch movement, rate, continuity, dynamics).
usage: voice_match.py [--profile voices/female-bright/profile.json] cand1.wav cand2.wav ...
Needs youtube-voice-designer (https://github.com/enescor4-code/youtube-voice-designer, MIT) cloned and installed per SKILL.md: $VOICE_LAB (default ~/repos/ytverse/tools/voice-lab) holds voice-designer/ and a .venv with praat-parselmouth + numpy.
Lower score = closer. The first column weights (how far from target, in units of tolerance): f0 median 40 Hz, f0 std 1.2 st, range 4 st, rate 0.4 syl/s, continuity 0.1, sentence end 1.5 st, dynamics 2.5 dB."""
import json, os, subprocess, sys, tempfile
args = sys.argv[1:]; prof = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'voices', 'female-bright', 'profile.json')
if args[:1] == ['--profile']: prof, args = args[1], args[2:]
T = json.load(open(prof))['target']; LAB = os.environ.get('VOICE_LAB', os.path.expanduser('~/repos/ytverse/tools/voice-lab'))
py, va = os.path.join(LAB, '.venv', 'bin', 'python'), os.path.join(LAB, 'voice-designer', 'scripts', 'voice_analyze.py')
if not (os.path.exists(py) and os.path.exists(va)): sys.exit('voice-designer not found in %s (set VOICE_LAB); see SKILL.md, "Match a reference narrator"' % LAB)
rows = []
for f in args:
    out = tempfile.mktemp(suffix='.json'); subprocess.run([py, '-I', va, f, '--json', out], capture_output=True)
    if not os.path.exists(out): print('could not measure', f); continue
    j = json.load(open(out)); j = j.get('olcumler', j); os.remove(out)
    sc = (abs(j['f0_medyan_hz'] - T['f0_medyan_hz']) / 40 + abs(j['f0_std_st'] - T['f0_std_st']) / 1.2 + abs(j['f0_aralik_st'] - T['f0_aralik_st']) / 4 + abs(j['hece_sn'] - T['hece_sn']) / .4
          + max(0, T['fonasyon_orani'] - j['fonasyon_orani']) / .1 + abs((j['cumle_sonu_dusus_st'] or 0) - T['cumle_sonu_dusus_st']) / 1.5 + abs(j['yogunluk_std_db'] - T['yogunluk_std_db']) / 2.5)
    rows.append((sc, os.path.basename(f), j['f0_medyan_hz'], j['f0_std_st'], j['f0_aralik_st'], j['hece_sn'], j['fonasyon_orani'], j['cumle_sonu_dusus_st'], j['yogunluk_std_db']))
print('score  file                      f0med  std  range  syl/s  phon  end   dynsd'); [print('%.2f  %-24s %5.0f  %.2f  %5.1f  %.2f  %.2f  %5.2f  %.1f' % r) for r in sorted(rows)]
print('target:', json.dumps({k: v for k, v in T.items() if k != 'note'}))
