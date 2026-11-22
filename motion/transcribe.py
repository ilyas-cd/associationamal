import json, sys, whisper, torch
torch.set_num_threads(4)
model_name, audio, out = sys.argv[1], sys.argv[2], sys.argv[3]
m = whisper.load_model(model_name)
r = m.transcribe(audio, language="ar", word_timestamps=True, temperature=0, condition_on_previous_text=False,
                 initial_prompt="جمعية صناع الأمل، الناظور، تطوع، العمل الجمعوي، عائشة، أمينة")
json.dump(r, open(out, "w"), ensure_ascii=False, indent=1)
for s in r["segments"]:
    print(f"{s['start']:6.2f}-{s['end']:6.2f}  {s['text']}")
