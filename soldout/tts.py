import glob,wave
from piper_tts import PiperVoice,SynthesisConfig
ar=PiperVoice.load(glob.glob('vits-piper-ar*/*.onnx')[0]);en=PiperVoice.load(glob.glob('vits-piper-en*/*.onnx')[0])
for n,v,x,l in [('ar1',ar,'نَفِدَتِ التَّذاكِرْ!',1.2),('ar2',ar,'شُكْراً لَكُمْ!',1.2),('en_big',en,'Sold out!',1.6)]:
    with wave.open(n+'.wav','wb') as w: v.synthesize_wav(x,w,syn_config=SynthesisConfig(length_scale=l))
    w=wave.open(n+'.wav');print(n,v.phonemize(x),w.getnframes()/w.getframerate())
