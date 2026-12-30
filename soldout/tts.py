"""Voices: Supertonic 3 via sherpa-onnx (model: k2-fsa/sherpa-onnx release tts-models,
sherpa-onnx-supertonic-3-tts-int8-2026-05-11, unpacked next to this file).
Generation is random: listen/transcribe several takes and keep the best."""
import sherpa_onnx, soundfile as sf
M='sherpa-onnx-supertonic-3-tts-int8-2026-05-11/'
t=sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(supertonic=sherpa_onnx.OfflineTtsSupertonicModelConfig(
    **{k:M+k+'.int8.onnx' for k in('duration_predictor','text_encoder','vector_estimator','vocoder')},
    tts_json=M+'tts.json',unicode_indexer=M+'unicode_indexer.bin',voice_style=M+'voice.bin'),num_threads=4)))
for f,x,sid,lang,speed in [('f_ar1','لقد نفدت التذاكر!',3,'ar',1),('f_ar2','شكراً لكم جميعاً!',3,'ar',1),
    ('m_ar1','نفدت التذاكر!',8,'ar',1),('m_ar2','شكراً لكم جميعاً!',8,'ar',1),('en_big','Sold out!',9,'en',.72)]:
    g=sherpa_onnx.GenerationConfig();g.sid=sid;g.num_steps=14;g.speed=speed;g.extra['lang']=lang
    a=t.generate(x,g);sf.write(f+'_new.wav',a.samples,a.sample_rate)
