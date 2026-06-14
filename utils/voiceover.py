import torch
import re
from chatterbox.tts import ChatterboxTTS
from pydub import AudioSegment
tts = ChatterboxTTS.from_pretrained(device=DEVICE)

if isVoiceOver=='y' :
    print("*"*50)
    print("I am creating the VoiceOver")
    print("*"*50)


if isdebugging=="n":

    with open(script_path, "r", encoding="utf-8") as file:
        script = file.read()
    
    # # Directory to store intermediate WAVs
    # os.makedirs(chapter_segments_path,"chapter_segments", exist_ok=True)

    # Final list of all audio segments
    audio_segments = []
    segment_idx = 0


    # Iterate over each section
    print("\n🎤 Processing full script as plain text")

    # Split script by paragraphs (double newlines or clean single newlines)
    lines = [
            line.strip()
            for line in re.split(r'(?<=[.?!])|\n', script.strip())
            if line.strip()
        ]

    for line in lines:
        # print(line)
        if line != "“" or line != "”" or line!="." :

            if line.startswith("Adi"):
                speaker= "Adi"
                tts.conds = torch.load(EMBEDDING_PATH+"\\"+EMBEDDING_CACHE_m)
                EMBEDDING_CACHE = EMBEDDING_CACHE_m
                line = line.split(":")[1]
                print(f"🔊 Generating segment {segment_idx + 1}: {line}")
            elif line.startswith("Anu"):
                speaker= "Anu"
                tts.conds = torch.load(EMBEDDING_PATH+"\\"+EMBEDDING_CACHE_f)
                EMBEDDING_CACHE = EMBEDDING_CACHE_f
                line = line.split(":")[1]
                print(f"🔊 Generating segment {segment_idx + 1}: {line}")
            # else:
            #     print(f"🔊 Generating segment {segment_idx + 1}: {line}")
            try:

                if "[MUSIC TRANSITION]" in line.upper():  # case-insensitive check
                    print("🎵 Inserting transition music...")
                    segment = AudioSegment.from_file(music_file)
                    filename = f"segment_{segment_idx:03d}.wav"
                    segment.export(chapter_segments_path+"\\"+filename, format="wav")  # Save to disk
                    audio_segments.append(segment)
                    segment_idx += 1

                else:
                    if speaker== "Anu":
                        print("*"*50)
                        print(f"{speaker} is speaking")
                        print("*"*50)
                        audio = tts.generate(line,cfg_weight=0.3,exaggeration=0.9).squeeze().cpu().numpy()
                    else:
                        print("*"*50)
                        print(f"{speaker} is speaking")
                        print("*"*50)
                        audio = tts.generate(line).squeeze().cpu().numpy()

                    audio_tensor = torch.from_numpy(audio).unsqueeze(0)
                    filename = chapter_segments_path+"\\"+f"segment_{segment_idx:03d}.wav"
                    ta.save(filename, audio_tensor, tts.sr)
                    print(f"Saved the audio segment at segment_{segment_idx:03d}.wav")
                    # Convert to AudioSegment for merging later
                    segment = AudioSegment.from_wav(filename)
                    audio_segments.append(segment)
                    segment_idx += 1
            except Exception as e:
                print(f"❌ Failed to generate audio for line: {e}")

    # Combine all segments into one
    if audio_segments:
        final_audio = sum(audio_segments, AudioSegment.silent(duration=0))
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        final_path = f"Chapter1_final_{timestamp}.wav"
        final_audio.export(voiceover_path+"\\"+final_path, format="wav")
        print(f"\n✅ Audio generation complete. Saved as {final_path}")
    else:
        print("\n⚠️ No audio segments were generated. Please check for earlier errors.")