import sys, json, re, subprocess, numpy as np
from faster_whisper import WhisperModel
fin = sys.argv[1]
raw = subprocess.run(['ffmpeg','-v','error','-i',fin,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout
a = np.frombuffer(raw, np.float32)
m = WhisperModel('base.en', device='cpu', compute_type='int8')
segs, _ = m.transcribe(a, word_timestamps=True)
words = [w for s in segs for w in s.words]
ref = json.load(open('/tmp/w/words.json'))['words']
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
hyp = [norm(w.word) for w in words]; R = [norm(w['w']) for w in ref]
# word error rate (Levenshtein)
D = np.zeros((len(R)+1, len(hyp)+1), int); D[:,0]=range(len(R)+1); D[0,:]=range(len(hyp)+1)
for i in range(1,len(R)+1):
    for j in range(1,len(hyp)+1): D[i,j]=min(D[i-1,j]+1,D[i,j-1]+1,D[i-1,j-1]+(R[i-1]!=hyp[j-1]))
wer = D[-1,-1]/len(R)
# timing: first and last word of the mix vs the script timings
dt0 = words[0].start - ref[0]['t']; dt1 = words[-1].end - ref[-1]['end']
print(json.dumps({'wer': round(wer,3), 'first_word_offset': round(dt0,2), 'last_word_offset': round(dt1,2), 'text': ' '.join(w.word.strip() for w in words)}))
