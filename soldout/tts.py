import glob,wave
from piper import PiperVoice,SynthesisConfig
ar=PiperVoice.load(glob.glob('vits-piper-ar*/*.onnx')[0]);en=PiperVoice.load(glob.glob('vits-piper-en*/*.onnx')[0])
for n,v,x,l in [('ar1',ar,'نَفِدَتِتَّذاكِرْ!',1.0),('ar2',ar,'شُكْراً لَكُمْ!',1.0),('en1',en,'Sold out!',1.15),('en2',en,'Thank you!',1.0),('en3',en,'See you there!',1.0)]:
    print(n, v.phonemize(x))
    with wave.open(n+'.wav','wb') as w: v.synthesize_wav(x,w,syn_config=SynthesisConfig(length_scale=l))
    w=wave.open(n+'.wav');print(w.getnframes()/w.getframerate(),w.getframerate())
