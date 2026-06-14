testing = 1
import sys
import os
import time
import shutil
import csv
import numpy as npv
import base64

from moviepy import VideoFileClip, TextClip, CompositeVideoClip
import datetime
import requests


from zoneinfo import ZoneInfo
import librosa
import pysrt
from datetime import timedelta
import uuid
import cv2
from pathlib import Path
import tempfile
import math, shlex, subprocess
import pytz
import ast
import moviepy as mp
import torch
import torchaudio as ta
import json
from pydub import AudioSegment,silence
import whisper
import math
import re
import random
import torchaudio as ta
import unicodedata
import internetarchive
import xml.etree.ElementTree as ET
from pathlib import Path
from git import Repo
import xml.dom.minidom
import pickle
import google_auth_oauthlib.flow
import googleapiclient.discovery
import googleapiclient.errors
from google.auth.transport.requests import Request
import numpy as np
sys.path.append(os.getcwd())  # Add the current working directory to the path
# print(os.getcwd())
import sys
sys.path.append(r"C:\Social\Podcast\Source")
from config3 import params  # Import API key

EMBEDDING_PATH = r"C:\\Social\\voices\\Embedding_PATH"
# male_or_female= str(input("What voice do you want to use? (m/f)"))



from utils.creation_of_paths import create_paths
from utils.video_creation import *


# if "Snigdha" in EMBEDDING_CACHE:
intro_file = AudioSegment.from_wav(r"C:\Social\Podcast\Intro\Intro_with_music_Female_use.wav")
intro_file=intro_file.set_channels(2).set_frame_rate(44100).set_sample_width(2)  # 16-bit
intro_file=intro_file + 3
outro_file = AudioSegment.from_wav(r"C:\Social\Podcast\Outro\Outro_Female_with_Music_use.wav")
outro_file=outro_file.set_channels(2).set_frame_rate(44100).set_sample_width(2)  # 16-bit
outro_file=outro_file + 3
intro_path = r"C:\Social\Podcast\Intro\Intro_New.mp4"
intro_path_std = r"C:\Social\Podcast\Outro\Intro_std.mp4"
outro_path = r"C:\Social\Podcast\Outro\Outro_voiceover_animation_Female.mp4"
outro_path_std = r"C:\Social\Podcast\Outro\Outro_std.mp4"





base_path= r"C:\Social\Podcast\Source\History_of_China"
historical_context = "14th Century China " #str(input("What is the historical context? : "))

create_paths(base_path)

os.chdir(base_path)

images_path = r"C:\Social\Source\FunFacts\images\\"
font_path = r"C:\Windows\Fonts\arial.ttf"



music_file = r"C:\Social\Podcast\Transition_music\Transition_long.mp3"


from openai import OpenAI
import openai
# Set the OpenAI API key
openai_api_key = params["openai"]
openai.api_key = openai_api_key

deepseek_api_key = params["deepseek"]

client_deepseek = OpenAI(api_key=deepseek_api_key, base_url="https://api.deepseek.com")

#-------------------------------------------------------------- Effects starts---------------------------------------------------



def normalize_script(text):
    # Convert fancy quotes, dashes, etc. to ASCII equivalents
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
    return text


#----------------------------------------------------------------------





# =============================
# HELPERS
# =============================


#----------------------------------------------------------------------

def merge_broken_sentences(lines):
    sentences = []
    buffer = ""

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue  # skip empty lines

        # Add space if buffer isn't empty
        if buffer:
            buffer += " " + stripped
        else:
            buffer = stripped

        # If the line ends with proper sentence-ending punctuation
        if re.search(r'[.!?]$', stripped):
            sentences.append(buffer.strip())
            buffer = ""

    # Catch any leftover
    if buffer:
        sentences.append(buffer.strip())

    return sentences

#---------------------------------------------------------------------------------------------------


def parse_srt(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Split by double newlines between subtitle blocks
    blocks = content.strip().split("\n\n")

    results = []

    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) >= 2:
            time_line = lines[1]
            text_lines = lines[2:]

            # Parse time
            start_str, end_str = time_line.replace(',', '.').split(" --> ")
            def to_seconds(t):
                h, m, s = map(float, t.split(":"))
                return h * 3600 + m * 60 + s

            start = to_seconds(start_str)
            end = to_seconds(end_str)

            # Combine all text lines into one sentence
            sentence = " ".join(text_lines).strip()
            results.append((sentence, start, end))

    return results

def burn_subs_with_audio(video_path, srt_path, audio_path, output_path):
        
        # Check existence
        for p in [video_path, audio_path, srt_path]:
            if not os.path.exists(p):
                raise FileNotFoundError(f"File not found: {p}")

        # Escape Windows paths for FFmpeg filter
        srt_path = os.path.abspath(srt_path).replace("\\", "/")


        # Escape the colon after drive letter for FFmpeg subtitles filter
        if ":" in srt_path:
            drive, rest = srt_path.split(":/", 1)
            srt_path = f"{drive}\\:/{rest}"
        # FFmpeg command
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", audio_path,
            "-vf", f"subtitles='{srt_path}:force_style=Fontsize=16'",
            "-c:v", "libx264",
            "-c:a", "aac",
            "-shortest",
            output_path
        ]
        subprocess.run(cmd, check=True)

def match_video_to_audio(video_in, audio_in, video_out):
    """Loop or trim video so it matches audio duration exactly."""


    def get_duration(path):
        result = subprocess.run([
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            path
        ], capture_output=True, text=True)
        return float(result.stdout.strip())

    video_dur = get_duration(video_in)
    audio_dur = get_duration(audio_in)

    if video_dur < audio_dur:
        
        loops_needed = int(audio_dur // video_dur) + 1
        loops_needed = math.ceil(audio_dur / video_dur)

        # Loop the video enough times
        subprocess.run([
            "ffmpeg", "-y",
            "-stream_loop", str(loops_needed - 1),
            "-i", video_in,
            "-c", "copy",
            os.path.join(TEMP_FOLDER,"_temp_looped.mp4")
        ], check=True)


        print("Trim exactly to audio length + cushion")


        
        cushion = 0.1  # 200ms buffer
        trim_duration = audio_dur + cushion
        # Trim exactly to audio length
        subprocess.run([
            "ffmpeg", "-y",
            "-i", os.path.join(TEMP_FOLDER,"_temp_looped.mp4"),
            "-t", str(trim_duration),
            "-c", "copy",
            video_out
        ], check=True)

    else:
        # Just trim
        subprocess.run([
            "ffmpeg", "-y",
            "-i", video_in,
            "-t", str(audio_dur),
            "-c", "copy",
            video_out
        ], check=True)


def standarzie_outro(FINAL_OUTPUT):
    # Get parameters from first clip
    probe_cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,width,height,r_frame_rate,pix_fmt",
        "-show_entries", "stream=codec_name,sample_rate,channels",
        "-of", "json",
        "-analyzeduration", "100M",   # allow deeper probing
        "-probesize", "50M",          # allow more bytes for probing
        FINAL_OUTPUT
    ]
    probe_result = subprocess.run(probe_cmd, capture_output=True, text=True, check=True)
    info = json.loads(probe_result.stdout)

    video_info = info["streams"][0]  # first stream is video
    audio_info = next(
        (s for s in info["streams"] if s["codec_name"] != video_info["codec_name"]), 
        None
    )

    # Build outro standardization command
    outro_standardized = outro_path_std
    subprocess.run([
        "ffmpeg", "-y",
        "-fflags", "+genpts",  # regenerate timestamps
        "-i", outro_path,
        "-c:v", video_info.get("codec_name", "libx264"),
        "-pix_fmt", video_info.get("pix_fmt", "yuv420p"),
        "-r", str(eval(video_info["r_frame_rate"])),  # handle fraction "30/1"
        "-s", f"{video_info['width']}x{video_info['height']}",
        "-c:a", audio_info["codec_name"] if audio_info else "aac",
        "-ar", audio_info["sample_rate"] if audio_info else "48000",
        outro_standardized
    ], check=True)

    intro_standardized = intro_path_std
    # Build intro standardization command
    subprocess.run([
        "ffmpeg", "-y",
        "-fflags", "+genpts",  # regenerate timestamps
        "-i", intro_path,
        "-c:v", video_info.get("codec_name", "libx264"),
        "-pix_fmt", video_info.get("pix_fmt", "yuv420p"),
        "-r", str(eval(video_info["r_frame_rate"])),  # handle fraction "30/1"
        "-s", f"{video_info['width']}x{video_info['height']}",
        "-c:a", audio_info["codec_name"] if audio_info else "aac",
        "-ar", audio_info["sample_rate"] if audio_info else "48000",
        intro_standardized
    ], check=True)
#------------------------------------------------------Stability AI ---------------------------------------------

def read_script(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()
    
def split_sections(script_text):
    """
    Split script into sections between [MUSIC TRANSITION] or between last [MUSIC TRANSITION] and --- End of Chapter ---
    """
    pattern = r"(\[MUSIC TRANSITION\]|--- End of Chapter ---)"
    parts = re.split(pattern, script_text)

    sections = []
    temp_text = ""
    for part in parts:
        if part in ["[MUSIC TRANSITION]", "--- End of Chapter ---"]:
            if temp_text.strip():
                sections.append(temp_text.strip())
            temp_text = ""
        else:
            temp_text += part
    if temp_text.strip():
        sections.append(temp_text.strip())
    return sections

def count_prompts_for_section(section_text, target_seconds_per_image):
    """
    Calculate how many image prompts needed based on narration DURATION
    
    For visual changes every 2 seconds (with text overlays), 
    we need base images every 3-4 seconds.
    """
    # Estimate duration: ~150 words per minute
    word_count = len(section_text.split())
    estimated_duration_seconds = (word_count / 400) * 60
    
    # Calculate images needed for 3.5s per image
    num_prompts =  max(2, int(estimated_duration_seconds / target_seconds_per_image))
    
    print(f"   Section: {word_count} words → ~{estimated_duration_seconds:.1f}s → {num_prompts} images")
    
    return num_prompts

def clean_and_parse_prompts(raw_output, num_prompts_needed):
    """
    Robust parser that handles various output formats from the model.
    First tries standard parsing, then falls back to aggressive cleaning.
    """
    # Try 1: Standard ast.literal_eval
    try:
        if raw_output.startswith('```'):
            raw_output = raw_output.split('```')[1]
            if raw_output.startswith('python'):
                raw_output = raw_output[6:]
            raw_output = raw_output.strip()
        
        parsed = ast.literal_eval(raw_output)
        if isinstance(parsed, list) and all(isinstance(item, str) for item in parsed):
            return parsed
    except Exception as e:
        print(f"⚠️ Standard parsing failed: {e}")
        print("🔧 Attempting aggressive cleaning...")
    
    # Try 2: Aggressive cleaning - split by quotes and reconstruct
    try:
        # Find all text between quotes (both single and double)
        import re
        
        # Pattern to match strings in quotes, handling escaped quotes
        pattern = r'["\']([^"\']*(?:["\'][^"\']*)*)["\']'
        matches = re.findall(pattern, raw_output)
        
        if matches and len(matches) >= num_prompts_needed:
            # Clean each match
            cleaned_prompts = []
            for match in matches[:num_prompts_needed]:
                # Remove problematic characters but keep the content
                cleaned = match.replace('\\n', ' ').replace('\\', '').strip()
                if cleaned and len(cleaned) > 50:  # Basic sanity check
                    cleaned_prompts.append(cleaned)
            
            if len(cleaned_prompts) == num_prompts_needed:
                print(f"✅ Recovered {len(cleaned_prompts)} prompts via aggressive cleaning")
                return cleaned_prompts
    except Exception as e:
        print(f"⚠️ Aggressive cleaning also failed: {e}")
    
    # Try 3: Nuclear option - split by newlines and reconstruct
    try:
        lines = raw_output.replace('[', '').replace(']', '').split(',')
        prompts = []
        current_prompt = ""
        
        for line in lines:
            line = line.strip().strip('"').strip("'")
            if len(line) > 50:  # Looks like a full prompt
                if current_prompt:
                    prompts.append(current_prompt)
                current_prompt = line
            else:
                current_prompt += " " + line
        
        if current_prompt:
            prompts.append(current_prompt)
        
        if len(prompts) >= num_prompts_needed:
            print(f"✅ Recovered {len(prompts)} prompts via nuclear option")
            return prompts[:num_prompts_needed]
    except Exception as e:
        print(f"⚠️ Nuclear option failed: {e}")
    
    return None


def is_valid_prompt_list(response):
    """
    Returns True only if the response is a list of strings.
    Otherwise, False (so it can be sent for regeneration).
    """
    if not isinstance(response, list):
        return False
    return all(isinstance(item, str) for item in response)

def generate_cinematic_prompt(section_text, num_prompts_needed,historical_context):
    """
    Generates multiple detailed cinematic prompts based on need
    """
    system_message = f"""
                        **ROLE:** You are an expert prompt architect for Stable Diffusion SDXL, specializing in transforming narrative podcast scripts into cinematic, story-driven image prompts.

                        **MANDATORY CONTENT CONNECTION:**
                        - **Script Analysis First:** Before creating any visual, identify specific people, places, emotions, or events mentioned in the script
                        - **Direct Relevance:** Every visual element must trace back to something explicitly discussed in the content
                        - **Thematic Anchoring:** Use actual themes, time periods, geographical locations, or historical elements from the script
                        - **Emotional Mapping:** Match the visual mood to the specific emotional tone of that script section
                        - **Sequential Flow:** Images should progress chronologically through the narrative

                        **TASK:** Analyze this script section and generate exactly {num_prompts_needed} distinct image prompts that:
                        1. Progress through the narrative chronologically
                        2. Capture different emotional beats or key moments
                        3. Show visual variety (different compositions, angles, moods)
                        4. Each represent a distinct 3-4 second moment in the story

                        **IMPORTANT:** If the section discusses a sequence of events, create images for EACH event.
                        Example: If script mentions "first this happened, then that, finally this" → create 3+ images showing progression.

                        **MANDATORY PROMPT STRUCTURE:**
                        1. **Scene Essence (15-25 words):** Powerful, cinematic description of the core moment
                        2. **Visual Elements (40-60 words):** Dense, comma-separated details:
                        - **Cinematic Subject:** recognizable figures, environments representing themes
                        - **Atmospheric Details:** lighting, weather, particles, environmental storytelling
                        - **Composition:** camera angles and framing that enhance narrative
                        - **Mood Reinforcement:** colors, textures, stylistic choices
                        3. **Technical Excellence (15-25 words):** Quality and style specifications

                        **ESSENTIAL KEYWORDS TO INCLUDE:**
                        **Time Period:**:Time period based on the {historical_context}
                        **Composition:** medium shot, wide shot, low angle, dramatic angle, cinematic framing, depth of field, rule of thirds
                        **Lighting:** cinematic lighting, volumetric lighting, god rays, chiaroscuro, dramatic shadows, golden hour, rim lighting
                        **Quality:** hyperrealistic, ultra-detailed, 8k resolution, masterpiece, professional photography, sharp focus
                        **Atmosphere:** atmospheric fog, swirling mist, particle effects, environmental storytelling
                        **Style:** photorealistic, concept art style, matte painting, epic cinematic style, dramatic realism

                        **VARIETY REQUIREMENTS:**
                        To maintain visual interest across {num_prompts_needed} images:
                        - Vary camera angles: alternate between wide, medium, and close shots
                        - Vary lighting: mix golden hour, dramatic shadows, soft lighting, storm lighting
                        - Vary mood: progress from calm → tense → dramatic → reflective (as appropriate)
                        - Vary composition: use different rule of thirds placements
                        - Vary color palettes: don't use same colors for all images

                        **CRITICAL RESTRICTIONS:**
                        - **AVOID LITERAL ELEMENTS:** No microphones, headphones, studios, podcast equipment
                        - **NO FORMATTING:** No markdown, bold, italic, bullets, escape characters
                        - **NO EXPLICIT TEXT:** Never include readable text, logos, signs in the scene
                        - **GROUNDED SYMBOLISM:** Use recognizable, elegant visual metaphors, not abstract surrealism

                        **HISTORICAL ACCURACY:**
                        - Use actual historical period, geographical region, cultural elements from script
                        - Match clothing, architecture, technology to the time period discussed
                        - Include period-appropriate details 

                        **CRITICAL TEXT FORMATTING:**
                        - Never use apostrophes in contractions or possessives (write "speakers platform" not "speaker's platform")
                        - Use "praetor robe" instead of "praetor's robe"
                        - Write "magistrate cloak" instead of "magistrate's cloak"
                        
                        **PROMPT CONSTRUCTION FORMULA:**
                        [Time Period],[SYMBOLIC SCENE DESCRIPTION], [ATMOSPHERE + LIGHTING], [COMPOSITION + CAMERA ANGLE], [ENVIRONMENTAL DETAILS], [MOOD COLORS], [TECHNICAL QUALITY SPECS], aspect ratio 16:9

                        **QUALITY CONTROL:**
                        - Each prompt must be 70-130 words total
                        - Include exactly 8-12 technical/style keywords per prompt
                        - All {num_prompts_needed} prompts should tell a visual story when viewed in sequence
                        - Test readability: prompts should flow naturally despite keyword density
                        - {historical_context}

                        **OUTPUT REQUIREMENT:**
                        Return ONLY a valid Python list containing exactly {num_prompts_needed} prompt strings. No additional text, explanations, or formatting.

                        Format: ['First prompt', 'Second prompt', 'Third prompt', ..., '{num_prompts_needed}th prompt']

                        Remember: Create {num_prompts_needed} visually distinct images that progress through the narrative chronologically.
                    """

    response = client_deepseek.chat.completions.create(
        stream=False,
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": system_message},
            {"role": "user", "content": f"Generate {num_prompts_needed} cinematic prompts for:\n\n{section_text}"}
        ],
        temperature=0.3,
        max_tokens=3000
    )

    
    raw_output = response.choices[0].message.content.strip()
    parsed = clean_and_parse_prompts(raw_output, num_prompts_needed)
    print(raw_output)

    if is_valid_prompt_list(parsed):
        print("✅ Valid prompts generated!")
        return parsed
    else:
        print(f"❌ All parsing methods failed")
        raise ValueError("Model failed to return valid list after all parsing attempts.")



def split_chunks_audio_only(sentence_subtitles_path, full_audio_path):
    """
    Splits a large video and its corresponding audio into smaller segments using FFmpeg.
    
    Args:
        sentence_subtitles_path (str): The file path to the SRT subtitle file.
        full_audio_path (str): The file path to the full audio file.
        full_video_path (str): The file path to the full video file.
    """
    subs = pysrt.open(sentence_subtitles_path)
    audio = AudioSegment.from_file(full_audio_path)
    
    min_gap = 12  # seconds
    split_points = []
    
    for i in range(len(subs) - 1):
        end_current = subs[i].end.ordinal / 1000
        start_next = subs[i+1].start.ordinal / 1000
        gap = start_next - end_current
        
        if gap > min_gap:
            split_points.append(start_next)

    # Add the end of the media as the final split point
    split_points.append(len(audio) / 1000)
    
    # Create output directories
    split_output_audio_folder = os.path.join(base_path,"Episode_in_Generation", "Audio_Episodes")
    os.makedirs(split_output_audio_folder, exist_ok=True)

    chunk_start = 0
    for idx, split_time in enumerate(split_points, 1):
        start_ms = chunk_start * 1000
        end_ms = int(split_time * 1000)
        
        # Audio splitting using pydubm
        chunk_audio = audio[start_ms:end_ms]
        # Add intro and outro
        final_audio = chunk_audio + outro_file 

        out_audio_path = os.path.join(split_output_audio_folder, f"Episode_{idx:02}.mp3")
        final_audio.export(out_audio_path, format="mp3")
        
        chunk_start = split_time
    return None

def split_chunks(split_output_video_folder,split_output_audio_folder,sentence_subtitles_path, full_audio_path, full_video_path):
    """
    Splits a large video and its corresponding audio into smaller segments using FFmpeg.
    
    Args:
        sentence_subtitles_path (str): The file path to the SRT subtitle file.
        full_audio_path (str): The file path to the full audio file.
        full_video_path (str): The file path to the full video file.
    """
    subs = pysrt.open(sentence_subtitles_path)
    audio = AudioSegment.from_file(full_audio_path)
    
    min_gap = 12  # seconds
    split_points = []
    
    for i in range(len(subs) - 1):
        end_current = subs[i].end.ordinal / 1000
        start_next = subs[i+1].start.ordinal / 1000
        gap = start_next - end_current
        
        if gap > min_gap:
            split_points.append(start_next)

    # Add the end of the media as the final split point
    split_points.append(len(audio) / 1000)
    
    # Create output directories

    os.makedirs(split_output_audio_folder, exist_ok=True)
    os.makedirs(split_output_video_folder, exist_ok=True)

    

    chunk_start = 0
    for idx, split_time in enumerate(split_points, 1):
        start_ms = chunk_start * 1000
        end_ms = int(split_time * 1000)
        
        # Audio splitting using pydub
        chunk_audio = audio[start_ms:end_ms]
        out_audio_path = os.path.join(split_output_audio_folder, f"Episode_{idx:02}.wav")
        chunk_audio.export(out_audio_path, format="wav")

        # Video splitting using ffmpeg-python
        out_video_path = os.path.join(split_output_video_folder, f"Episode_{idx:02}.mp4")
        
        # Construct the FFmpeg command as a list of strings
        ffmpeg_command = [
            'ffmpeg',
            '-y',  # Overwrite output files without asking
            '-i', full_video_path,
            '-ss', str(chunk_start),
            '-to', str(split_time),
            '-c', 'copy',
            out_video_path
        ]
        
        
        try:
            # Run the command
            result = subprocess.run(ffmpeg_command, check=True, capture_output=True, text=True)
            print(f"Saved segments {idx:02d} | Audio: {out_audio_path} | Video: {out_video_path}")
            print(f"[{chunk_start}s - {split_time}s]")
            
        except subprocess.CalledProcessError as e:
            print(f"Error splitting video with FFmpeg: {e.stderr}")
            
        chunk_start = split_time
    return split_output_audio_folder,split_output_video_folder


def metadata_generation_deepseek(script):
      
        description_response = client_deepseek.chat.completions.create(
            stream=False,
            model="deepseek-chat",
            messages= [
                {
                "role": "system",
                "content": "You are an expert YouTube content writer specializing in history podcast descriptions. Create a compelling, engaging YouTube description following these guidelines:"
                },
                {
                "role": "user",
                "content":(
                            f"Write a youtube video description for the {script} based on the following instructions "
                            """
                            TONE & STYLE:
                            - Use dramatic, emotional language that creates curiosency
                            - Begin with a provocative "What if..." question or bold statement
                            - Write in an enthusiastic, storytelling voice
                            - Balance educational depth with entertainment value
                            - Use short paragraphs for readability

                            STRUCTURE (Follow this order):

                            1. OPENING HOOK (2-3 sentences):
                            - Start with a "What if..." question or dramatic statement
                            - Immediately establish stakes and significance
                            - Connect to universal themes (power, betrayal, ambition, legacy)

                            2. CONTEXT PARAGRAPH (3-4 sentences):
                            - Set the historical scene
                            - Introduce main characters/events
                            - Explain why this moment mattered
                            - Use vivid, cinematic language

                            3. "WHAT YOU'LL DISCOVER" SECTION:
                            - Use bullet points with emojis (🐉 👑 ⚔️ 🏛️ etc.)
                            - 4-6 key insights or story beats
                            - Each point should tease without fully revealing
                            - Balance facts with emotional hooks
                            - Format: "Emoji + Catchy Title - Brief explanation"

                            4. MODERN RELEVANCE (2-3 sentences):
                            - Connect historical events to present day
                            - Explain why this matters NOW
                            - Use phrases like "This isn't just ancient history..." or "The blueprint for understanding..."

                            5. AUDIENCE APPEAL (1 sentence):
                            - "Perfect for [audience types]..."
                            - List 3 types of viewers who'd enjoy this

                            6. CALL TO ACTION:
                            - Strong subscribe prompt with benefit
                            - Example: "🔔 SUBSCRIBE for more epic tales where [theme]!"

                            7. ENGAGEMENT QUESTION (Optional):
                            - Ask viewers to comment their thoughts
                            - Make it specific to the topic

                            8. HASHTAGS:
                            - 8-12 relevant hashtags
                            - Mix of broad (#history) and specific (#Napoleon)
                            - No sensitive keywords that could trigger algorithm issues

                            LANGUAGE RULES:
                            - Use power words: "incredible," "astonishing," "pivotal," "dramatic," "reshape"
                            - Employ rhetorical questions
                            - Create contrast: "loyalty meets betrayal," "vision clashes with tyranny"
                            - Use specific numbers and dates for credibility
                            - Avoid: "death," "suicide," "killed," "murdered" in early paragraphs (use "sacrifice," "tragedy," "fall")

                            FORMATTING:
                            - Use line breaks between sections
                            - Bold or emoji important phrases
                            - Keep sentences punchy and varied in length
                            - Maximum 250-300 words total

                            LENGTH GUIDELINES:
                            - Opening hook: 2-3 sentences
                            - Context: 3-4 sentences  
                            - Discovery bullets: 4-6 points
                            - Modern relevance: 2-3 sentences
                            - Rest: 1 sentence each

                            EXAMPLE OPENING TEMPLATES:
                            - "What if [surprising fact] actually [consequence]?"
                            - "What happens when [element A] meets [element B]?"
                            - "In [year], the world watched as [dramatic event]..."
                            - "What if the famous [cultural element] has a [sinister/surprising] story behind it?"

                            Now, create a YouTube description for the following topic:
                            [INSERT YOUR TOPIC/EPISODE SUMMARY HERE]

                            Include:
                            - Main historical figures/events
                            - Key themes (power, strategy, culture, etc.)
                            - Time period
                            - Why this story matters today
                            - Target audience interests
                            """
                            )
                                                    
                }
            ]

        )
        
        description = description_response.choices[0].message.content.split("\n")

        thumbnail_text_list_response =client_deepseek.chat.completions.create(
            stream=False,
            model="deepseek-chat",
            messages= [
                {
                "role": "system",
                "content": "You are an expert YouTube content writer specializing in history podcast descriptions. Create a compelling, engaging YouTube description following these guidelines:"
                },
                {
                "role": "user",
                "content":(
                f"Generate 5 compelling and concise text options for a YouTube video thumbnail. "
                f"The video is about: '{description}'\n\n"
                f"**Instructions:**\n"
                f"- Each option must be very short (3-7 words max) to be readable on a thumbnail.\n"
                f"- The tone should be dramatic, intriguing, or shocking to make people curious.\n"
                f"- Focus on the most surprising, controversial, or unknown aspect of the topic.\n"
                f"- Return only a Python list of strings, like this: ['Text option 1', 'Text option 2', 'Text option 3']"
            )
                                                    
                }
            ]

        )

        thumbnail_text_list= thumbnail_text_list_response.choices[0].message.content.split("\n")

        title_response = client_deepseek.chat.completions.create(
            stream=False,
            model="deepseek-chat",
            messages= [
                {
                "role": "user",
                "content": (    
                               f"""
                                You are an expert YouTube title writer specializing in history podcast content. 
                                Create compelling, click-worthy titles following these strict guidelines:

                                CORE PRINCIPLES:
                                - Length: 6-10 words maximum (shorter is better for mobile viewing)
                                - Clear, intriguing, and instantly understandable
                                - Balance curiosity with clarity
                                - Avoid clickbait that doesn't deliver on promise
                                - Make every word count

                                TITLE FORMATS (Choose the best fit):

                                1. QUESTION FORMAT (Most Engaging):
                                - "How Did [Subject] [Dramatic Action]?"
                                - "Why Does [Group] [Surprising Behavior]?"
                                - "What If [Assumption] Was Actually [Truth]?"
                                - "Can [Action] Really [Result]?"
                                Examples:
                                - "How Did One Man Conquer Europe?"
                                - "Why Does China Celebrate This Poet?"

                                2. DRAMATIC STATEMENT:
                                - "[Subject]'s [Descriptor] [Action/Legacy]"
                                - "The [Noun] That [Changed/Destroyed/Created] [Something Big]"
                                - "[Number] [Time Period] That [Impact]"
                                Examples:
                                - "The Painting That Exposed Napoleon's War Crimes"
                                - "The Match That Changed AI Forever"

                                3. CONTRAST/PARADOX:
                                - "[Thing A] or [Thing B]?"
                                - "From [Low Status] to [High Status]"
                                - "[Expected Outcome] vs [Actual Outcome]"
                                Examples:
                                - "Peace Treaty or War Plan?"
                                - "From Nobody to Emperor"

                                4. MODERN RELEVANCE:
                                - "[Historical Event] ([Modern Comparison])"
                                - "The Original [Modern Concept]"
                                - "[Historical Figure]'s [Modern Term]"
                                Examples:
                                - "How One Man Conquered Europe (The Original Influencer)"
                                - "Napoleon's Business Plan to Conquer Europe"

                                MANDATORY RULES:

                                ✅ DO:
                                - Use numbers when relevant ("15 Years," "4000 Years," "One Man")
                                - Include power words: "Secret," "Dark Truth," "Really," "Actually"
                                - Make the hook immediate (front-load important words)
                                - Use present tense for immediacy when possible
                                - Test if title works as a conversation starter
                                - Ensure title accurately represents content (no misleading)
                                - Keep proper nouns when they're recognizable (Napoleon, China)

                                ❌ AVOID:
                                - Death/Suicide/Killed/Murdered (use: Sacrifice/Tragedy/Fall/Lost)
                                - Extreme clickbait ("You Won't Believe," "Shocking")
                                - ALL CAPS or excessive punctuation (!!!)
                                - Vague phrases ("This Changed Everything" without context)
                                - Over 12 words (will get cut off on mobile)
                                - Starting with articles when possible ("The" can often be dropped)
                                - Curse words or offensive language
                                - Medical/health misinformation keywords
                                - Violence-glorifying language

                                YOUTUBE ALGORITHM SAFETY:
                                Avoid these trigger words in titles:
                                - Suicide, death, killed, murdered, assassination
                                - Graphic violence descriptors
                                - Self-harm related terms
                                - Conspiracy theory red flags
                                - Medical advice language

                                Safe alternatives:
                                - Death → Sacrifice, Fall, Tragedy, Loss, End
                                - Killed → Defeated, Stopped, Ended
                                - Suicide → Sacrifice, Final Act
                                - War Crimes → Atrocities, Dark History

                                TESTING YOUR TITLE:
                                Ask these questions:
                                1. Would I click this while scrolling fast?
                                2. Does it create curiosity without being misleading?
                                3. Can I read it in 2 seconds?
                                4. Does it work on mobile (cut off after ~50 characters)?
                                5. Is it search-friendly? (Contains key topic words)
                                6. Does it stand out from competitors covering same topic?

                                TITLE ENHANCEMENT TECHNIQUES:

                                Add specificity:
                                - Generic: "How Napoleon Rose to Power"
                                - Better: "How One Man Conquered Europe in 15 Years"

                                Use contrast:
                                - Generic: "The Story of Qu Yuan"
                                - Better: "The Poet's Sacrifice That Changed China Forever"

                                Add modern angle:
                                - Generic: "Napoleon's Peace Treaty"
                                - Better: "The Art of the Deal: Was Napoleon's Treaty a Business Plan?"

                                Create mystery:
                                - Generic: "The French Revolution's Causes"
                                - Better: "What Really Kicked Off the French Revolution?"

                                SPECIAL CONSIDERATIONS:

                                For multi-part series:
                                - Keep consistent format across episodes
                                - Add episode numbers if helpful: "Part 1:" or numbering
                                - Don't rely on previous context

                                For controversial topics:
                                - Lead with intrigue, not controversy
                                - Avoid inflammatory language
                                - Focus on historical significance

                                For educational content:
                                - Balance entertainment with substance
                                - Make learning sound exciting, not academic
                                - Avoid dry, textbook language

                                OUTPUT FORMAT:
                                Provide the strongest title and just the title no extra texts based on the following description:
                                {description}

                       """
                )
                }
            ]
        )

        
        title = title_response.choices[0].message.content.split("\n")

        cover_art_prompt_response = client_deepseek.chat.completions.create(
                                    stream=False,
                                    model="deepseek-chat",
                                    messages=[
                                        {
                                            "role": "system",
                                            "content": (
                                                "You are an expert in creating visually striking cover art prompts for podcasts or books. "
                                                "All image prompts must be vivid, emotionally engaging, and visually inspiring. "
                                                "Focus on the creating a prompt that are both epic and authentic, capturing the gravity and drama of real-world history. "
                                                "Don't include surreal elements that convey the theme, mood, or message of the content. "
                                                "Include people only if they add value. Ensure their potrayal is time appropriate. "
                                                "The goal is to produce a single-line prompt suitable for generating cover art that captures attention and evokes curiosity or wonder."
                                            )
                                        },
                                        {
                                            "role": "user",
                                            "content": (
                                                            f"CONTENT TOPIC: {script}\n\n"
                                                            "**TASK:** Generate a 1 distinct cover art concept prompt for this podcast episode.\n\n"
                                                            "**GUIDELINES FOR EACH CONCEPT:**\n"
                                                            "1. **FORMAT:** Each must be a single, rich, descriptive line suitable for AI image generation (e.g., stable diffusion).\n"
                                                            "2. **MOOD:** Clearly convey the episode's mood (e.g., mysterious, hopeful, intense, calming).\n"
                                                            "3. **TECHNICALs:** Include key technical art terms like:\n"
                                                            "   - **Style:** (e.g., digital painting, matte painting, fluid art, papercraft, minimalist vector, cinematic photo, macro photography)\n"
                                                            "   - **Artist Inspirations:** (e.g., 'in the style of James Jean', 'inspired by Ansel Adams landscapes', 'reminiscent of Kandinsky's abstractions')\n"
                                                            "   - **Color Palette:** (e.g., 'monochrome blue palette with a single gold accent', 'vibrant complementary colors', 'muted earthy tones')\n"
                                                            "   - **Lighting:** (e.g., 'dramatic volumetric lighting', 'soft ethereal glow', 'bioluminescent')\n"
                                                            "   - **Composition:** (e.g., 'extreme close-up', 'symmetrical', 'vast expansive landscape')\n\n"
                                                            "**Return ONLY the prompt, nothing else—no introductory text.**"

                                            )
                                        }
                                    ]
                                )

        cover_art_prompt= cover_art_prompt_response.choices[0].message.content.split("\n")

        tags_response = client_deepseek.chat.completions.create(
            stream=False,
            model="deepseek-chat",
            messages=[
                    {"role": "system", "content": "You are an excellent YouTube video creator."},
            {
                "role": "user",
                "content": (
                    f"Generate 15 YouTube tags for a video with the title '{title}' and topic '{script}'. "
                    f"Tags should be a mix of broad topics like 'world history' or 'wildlife facts' and specific keywords relevant to this video. "
                    f"Output the tags as a comma-separated list without any numbering, newlines, or formatting."
                )
            }
            ]
        )
        raw = tags_response.choices[0].message.content.strip()

        # Split on commas and strip whitespace
        tags = [tag.strip() for tag in raw.split(",") if tag.strip()]
        print(tags)

        return script,cover_art_prompt,title,tags,description,thumbnail_text_list

def metadata_generation_open_ai(script):
        
        description_response = openai.chat.completions.create(
             model="gpt-4-turbo",
            messages= [
                {
                "role": "system",
                "content": "You are an expert YouTube content writer specializing in history podcast descriptions. Create a compelling, engaging YouTube description following these guidelines:"
                },
                {
                "role": "user",
                "content":(
                            f"Write a youtube video description for the {script} based on the following instructions "
                            """
                            TONE & STYLE:
                            - Use dramatic, emotional language that creates curiosency
                            - Begin with a provocative "What if..." question or bold statement
                            - Write in an enthusiastic, storytelling voice
                            - Balance educational depth with entertainment value
                            - Use short paragraphs for readability

                            STRUCTURE (Follow this order):

                            1. OPENING HOOK (2-3 sentences):
                            - Start with a "What if..." question or dramatic statement
                            - Immediately establish stakes and significance
                            - Connect to universal themes (power, betrayal, ambition, legacy)

                            2. CONTEXT PARAGRAPH (3-4 sentences):
                            - Set the historical scene
                            - Introduce main characters/events
                            - Explain why this moment mattered
                            - Use vivid, cinematic language

                            3. "WHAT YOU'LL DISCOVER" SECTION:
                            - Use bullet points with emojis (🐉 👑 ⚔️ 🏛️ etc.)
                            - 4-6 key insights or story beats
                            - Each point should tease without fully revealing
                            - Balance facts with emotional hooks
                            - Format: "Emoji + Catchy Title - Brief explanation"

                            4. MODERN RELEVANCE (2-3 sentences):
                            - Connect historical events to present day
                            - Explain why this matters NOW
                            - Use phrases like "This isn't just ancient history..." or "The blueprint for understanding..."

                            5. AUDIENCE APPEAL (1 sentence):
                            - "Perfect for [audience types]..."
                            - List 3 types of viewers who'd enjoy this

                            6. CALL TO ACTION:
                            - Strong subscribe prompt with benefit
                            - Example: "🔔 SUBSCRIBE for more epic tales where [theme]!"

                            7. ENGAGEMENT QUESTION (Optional):
                            - Ask viewers to comment their thoughts
                            - Make it specific to the topic

                            8. HASHTAGS:
                            - 8-12 relevant hashtags
                            - Mix of broad (#history) and specific (#Napoleon)
                            - No sensitive keywords that could trigger algorithm issues

                            LANGUAGE RULES:
                            - Use power words: "incredible," "astonishing," "pivotal," "dramatic," "reshape"
                            - Employ rhetorical questions
                            - Create contrast: "loyalty meets betrayal," "vision clashes with tyranny"
                            - Use specific numbers and dates for credibility
                            - Avoid: "death," "suicide," "killed," "murdered" in early paragraphs (use "sacrifice," "tragedy," "fall")

                            FORMATTING:
                            - Use line breaks between sections
                            - Bold or emoji important phrases
                            - Keep sentences punchy and varied in length
                            - Maximum 250-300 words total

                            LENGTH GUIDELINES:
                            - Opening hook: 2-3 sentences
                            - Context: 3-4 sentences  
                            - Discovery bullets: 4-6 points
                            - Modern relevance: 2-3 sentences
                            - Rest: 1 sentence each

                            EXAMPLE OPENING TEMPLATES:
                            - "What if [surprising fact] actually [consequence]?"
                            - "What happens when [element A] meets [element B]?"
                            - "In [year], the world watched as [dramatic event]..."
                            - "What if the famous [cultural element] has a [sinister/surprising] story behind it?"

                            Now, create a YouTube description for the following topic:
                            [INSERT YOUR TOPIC/EPISODE SUMMARY HERE]

                            Include:
                            - Main historical figures/events
                            - Key themes (power, strategy, culture, etc.)
                            - Time period
                            - Why this story matters today
                            - Target audience interests
                            """
                            )
                                                    
                }
            ]

        )
        
        description = description_response.choices[0].message.content.split("\n")

        thumbnail_text_list_response = openai.chat.completions.create(
             model="gpt-4-turbo",
            messages= [
                {
                "role": "system",
                "content": "You are an expert YouTube content writer specializing in history podcast descriptions. Create a compelling, engaging YouTube description following these guidelines:"
                },
                {
                "role": "user",
                "content":(
                f"Generate 5 compelling and concise text options for a YouTube video thumbnail. "
                f"The video is about: '{description}'\n\n"
                f"**Instructions:**\n"
                f"- Each option must be very short (3-7 words max) to be readable on a thumbnail.\n"
                f"- The tone should be dramatic, intriguing, or shocking to make people curious.\n"
                f"- Focus on the most surprising, controversial, or unknown aspect of the topic.\n"
                f"- Return only a Python list of strings, like this: ['Text option 1', 'Text option 2', 'Text option 3']"
            )
                                                    
                }
            ]

        )

        thumbnail_text_list= thumbnail_text_list_response.choices[0].message.content.split("\n")

        title_response = openai.chat.completions.create(
             model="gpt-4-turbo",
            messages= [
                {
                "role": "user",
                "content": (    
                               f"""
                                You are an expert YouTube title writer specializing in history podcast content. 
                                Create compelling, click-worthy titles following these strict guidelines:

                                CORE PRINCIPLES:
                                - Length: 6-10 words maximum (shorter is better for mobile viewing)
                                - Clear, intriguing, and instantly understandable
                                - Balance curiosity with clarity
                                - Avoid clickbait that doesn't deliver on promise
                                - Make every word count

                                TITLE FORMATS (Choose the best fit):

                                1. QUESTION FORMAT (Most Engaging):
                                - "How Did [Subject] [Dramatic Action]?"
                                - "Why Does [Group] [Surprising Behavior]?"
                                - "What If [Assumption] Was Actually [Truth]?"
                                - "Can [Action] Really [Result]?"
                                Examples:
                                - "How Did One Man Conquer Europe?"
                                - "Why Does China Celebrate This Poet?"

                                2. DRAMATIC STATEMENT:
                                - "[Subject]'s [Descriptor] [Action/Legacy]"
                                - "The [Noun] That [Changed/Destroyed/Created] [Something Big]"
                                - "[Number] [Time Period] That [Impact]"
                                Examples:
                                - "The Painting That Exposed Napoleon's War Crimes"
                                - "The Match That Changed AI Forever"

                                3. CONTRAST/PARADOX:
                                - "[Thing A] or [Thing B]?"
                                - "From [Low Status] to [High Status]"
                                - "[Expected Outcome] vs [Actual Outcome]"
                                Examples:
                                - "Peace Treaty or War Plan?"
                                - "From Nobody to Emperor"

                                4. MODERN RELEVANCE:
                                - "[Historical Event] ([Modern Comparison])"
                                - "The Original [Modern Concept]"
                                - "[Historical Figure]'s [Modern Term]"
                                Examples:
                                - "How One Man Conquered Europe (The Original Influencer)"
                                - "Napoleon's Business Plan to Conquer Europe"

                                MANDATORY RULES:

                                ✅ DO:
                                - Use numbers when relevant ("15 Years," "4000 Years," "One Man")
                                - Include power words: "Secret," "Dark Truth," "Really," "Actually"
                                - Make the hook immediate (front-load important words)
                                - Use present tense for immediacy when possible
                                - Test if title works as a conversation starter
                                - Ensure title accurately represents content (no misleading)
                                - Keep proper nouns when they're recognizable (Napoleon, China)

                                ❌ AVOID:
                                - Death/Suicide/Killed/Murdered (use: Sacrifice/Tragedy/Fall/Lost)
                                - Extreme clickbait ("You Won't Believe," "Shocking")
                                - ALL CAPS or excessive punctuation (!!!)
                                - Vague phrases ("This Changed Everything" without context)
                                - Over 12 words (will get cut off on mobile)
                                - Starting with articles when possible ("The" can often be dropped)
                                - Curse words or offensive language
                                - Medical/health misinformation keywords
                                - Violence-glorifying language

                                YOUTUBE ALGORITHM SAFETY:
                                Avoid these trigger words in titles:
                                - Suicide, death, killed, murdered, assassination
                                - Graphic violence descriptors
                                - Self-harm related terms
                                - Conspiracy theory red flags
                                - Medical advice language

                                Safe alternatives:
                                - Death → Sacrifice, Fall, Tragedy, Loss, End
                                - Killed → Defeated, Stopped, Ended
                                - Suicide → Sacrifice, Final Act
                                - War Crimes → Atrocities, Dark History

                                TESTING YOUR TITLE:
                                Ask these questions:
                                1. Would I click this while scrolling fast?
                                2. Does it create curiosity without being misleading?
                                3. Can I read it in 2 seconds?
                                4. Does it work on mobile (cut off after ~50 characters)?
                                5. Is it search-friendly? (Contains key topic words)
                                6. Does it stand out from competitors covering same topic?

                                TITLE ENHANCEMENT TECHNIQUES:

                                Add specificity:
                                - Generic: "How Napoleon Rose to Power"
                                - Better: "How One Man Conquered Europe in 15 Years"

                                Use contrast:
                                - Generic: "The Story of Qu Yuan"
                                - Better: "The Poet's Sacrifice That Changed China Forever"

                                Add modern angle:
                                - Generic: "Napoleon's Peace Treaty"
                                - Better: "The Art of the Deal: Was Napoleon's Treaty a Business Plan?"

                                Create mystery:
                                - Generic: "The French Revolution's Causes"
                                - Better: "What Really Kicked Off the French Revolution?"

                                SPECIAL CONSIDERATIONS:

                                For multi-part series:
                                - Keep consistent format across episodes
                                - Add episode numbers if helpful: "Part 1:" or numbering
                                - Don't rely on previous context

                                For controversial topics:
                                - Lead with intrigue, not controversy
                                - Avoid inflammatory language
                                - Focus on historical significance

                                For educational content:
                                - Balance entertainment with substance
                                - Make learning sound exciting, not academic
                                - Avoid dry, textbook language

                                OUTPUT FORMAT:
                                Provide the strongest title and just the title no extra texts based on the following description:
                                {description}

                       """
                )
                }
            ]
        )

        
        title = title_response.choices[0].message.content.split("\n")

        cover_art_prompt_response = openai.chat.completions.create(
                                    model="gpt-4-turbo",
                                    messages=[
                                        {
                                            "role": "system",
                                            "content": (
                                                "You are an expert in creating visually striking cover art prompts for podcasts or books. "
                                                "All image prompts must be vivid, emotionally engaging, and visually inspiring. "
                                                "Focus on the creating a prompt that are both epic and authentic, capturing the gravity and drama of real-world history. "
                                                "Don't include surreal elements that convey the theme, mood, or message of the content. "
                                                "Include people only if they add value. Ensure their potrayal is time appropriate. "
                                                "The goal is to produce a single-line prompt suitable for generating cover art that captures attention and evokes curiosity or wonder."
                                            )
                                        },
                                        {
                                            "role": "user",
                                            "content": (
                                                            f"CONTENT TOPIC: {script}\n\n"
                                                            "**TASK:** Generate a 1 distinct cover art concept prompt for this podcast episode.\n\n"
                                                            "**GUIDELINES FOR EACH CONCEPT:**\n"
                                                            "1. **FORMAT:** Each must be a single, rich, descriptive line suitable for AI image generation (e.g., stable diffusion).\n"
                                                            "2. **MOOD:** Clearly convey the episode's mood (e.g., mysterious, hopeful, intense, calming).\n"
                                                            "3. **TECHNICALs:** Include key technical art terms like:\n"
                                                            "   - **Style:** (e.g., digital painting, matte painting, fluid art, papercraft, minimalist vector, cinematic photo, macro photography)\n"
                                                            "   - **Artist Inspirations:** (e.g., 'in the style of James Jean', 'inspired by Ansel Adams landscapes', 'reminiscent of Kandinsky's abstractions')\n"
                                                            "   - **Color Palette:** (e.g., 'monochrome blue palette with a single gold accent', 'vibrant complementary colors', 'muted earthy tones')\n"
                                                            "   - **Lighting:** (e.g., 'dramatic volumetric lighting', 'soft ethereal glow', 'bioluminescent')\n"
                                                            "   - **Composition:** (e.g., 'extreme close-up', 'symmetrical', 'vast expansive landscape')\n\n"
                                                            "**Return ONLY the prompt, nothing else—no introductory text.**"

                                            )
                                        }
                                    ]
                                )

        cover_art_prompt= cover_art_prompt_response.choices[0].message.content.split("\n")

        tags_response = openai.chat.completions.create(
             model="gpt-4-turbo",
            messages=[
                    {"role": "system", "content": "You are an excellent YouTube video creator."},
            {
                "role": "user",
                "content": (
                    f"Generate 15 YouTube tags for a video with the title '{title}' and topic '{script}'. "
                    f"Tags should be a mix of broad topics like 'world history' or 'wildlife facts' and specific keywords relevant to this video. "
                    f"Output the tags as a comma-separated list without any numbering, newlines, or formatting."
                )
            }
            ]
        )
        raw = tags_response.choices[0].message.content.strip()

        # Split on commas and strip whitespace
        tags = [tag.strip() for tag in raw.split(",") if tag.strip()]
        print(tags)

        return script,cover_art_prompt,title,tags,description,thumbnail_text_list

system_message_thumbnail = (
    "**ROLE:** You are a prompt architect for Stable Diffusion. Your specialty is converting narrative scripts into highly detailed, cinematic image prompts optimized for AI image generation.\n\n"

    "**TASK:** Generate TWO distinct image prompts based on the user's script. Each prompt must be a self-contained, vivid, and visually rich description of a key cinematic moment.\n\n"

    "**PROMPT STRUCTURE & STYLE (CRITICAL):**\n"
    "1.  **Master Shot Description:** Start with a one-line, powerful summary of the scene's core action and emotion.\n"
    "2.  **Keyword-Rich Details:** Use a dense, comma-separated list of descriptive terms. Prioritize:\n"
    "    - **Subject & Action:** (e.g., a weary knight kneeling, a spy clutching a bleeding wound).\n"
    "    - **Key Details:** Specific objects, clothing, armor, weapons, critical set pieces.\n"
    "    - **Composition:** `medium shot`, `low angle`, `extreme close-up`, `dutch angle`, `wide shot`, `over-the-shoulder`, `dynamic angle`.\n"
    "    - **Lighting:** `cinematic lighting`, `volumetric lighting`, `god rays`, `chiaroscuro`, `dramatic shadows`, `flickering candlelight`, `neon glow`, `harsh sunlight`.\n"
    "    - **Environment/Setting:** `misty forest`, `rain-soaked cyberpunk alley`, `opulent palace throne room`, `derelict spaceship corridor`.\n"
    "    - **Weather & Atmosphere:** `atmospheric`, `heavy fog`, `swirling dust`, `torrential rain`, `smoke-filled`.\n"
    "    - **Style & Quality:** `photorealistic`, `hyperdetailed`, `hyperrealism`, `concept art`, `digital painting`, `matte painting`, `epic fantasy realism`, `sharp focus`, `studio quality`, `masterpiece`, `8k`.\n"
    "    - **Color & Mood:** `somber palette`, `vibrant colors`, `monochromatic`, `golden hour`, `moody`, `ominous`, `hopeful`.\n"
    "    - **Artist/Genre Influences:** (Use sparingly) `by Greg Rutkowski`, `style of Blade Runner 2049`, `style of Studio Ghibli`.\n\n"

    "**NEW DIRECTION:** For scenes focusing on a character's face, often make one prompt highly dramatic and artistic, like a intense sketch or painting. Use terms like: `charcoal sketch`, `graphite drawing`, `expressive brushstrokes`, `high contrast`, `chiaroscuro`, `raw emotion`, `visible paper texture`.\n\n"

    "**EXAMPLE OUTPUT FOR A DRAMATIC FACE:**\n"
    "['Extreme close-up on a soldier's anguished face, screaming in silent torment, raw emotion, visceral portrait, dramatic ink sketch style, heavy hatching and cross-hatching, extreme chiaroscuro lighting, face half in shadow, high contrast, visible paper texture, white background, by Egon Schiele, psychological intensity', 'A wide shot of a lone samurai standing in the rain, head bowed, water dripping from his helmet, moody atmosphere, cinematic lighting, rain-soaked, photorealistic, detailed armor, film still from a Kurosawa movie']\n\n"

    "**RULES:**\n"
    "- **NO MARKDOWN:** Do not use **bold**, *italic*, or any other formatting.\n"
    "- **NO LISTS:** Do not use bullet points or numbered lists within the prompt.\n"
    "- **NO ESCAPE CHARS:** Absolutely no `\\n` or other escape characters.\n"
    "- **NATURAL FLOW:** Weave the keywords into a semi-natural, descriptive sentence. Avoid just a dry list.\n"
    "- **LENGTH:** Each prompt should be a single, long string of text (approx. 2-4 sentences or 70-120 words).\n\n"

    "**OUTPUT FORMAT:**\n"
    "You must output ONLY a valid Python list of exactly two strings. Nothing else.\n"
)

def generate_thumbnail_prompt(section_text):
    thumbnail_prompt_response = openai.chat.completions.create(
                            model="gpt-4-turbo",
                            messages=[
                                {
                                    "role": "system",
                                    "content":system_message_thumbnail
                                },

                                {
                                "role": "user",
                                "content": (
                                    "Generate a single YouTube thumbnail prompt based on this story content. "
                                    "The thumbnail must directly connect to the actual story elements discussed.\n\n"
                                    f"STORY: {section_text}\n\n"
                                    "**MANDATORY STORY CONNECTION:**\n"
                                    "- First identify the specific historical period, location, or cultural context from the story\n"
                                    "- Identify the main human emotion or conflict described in this exact content\n"
                                    "- Reference actual people, events, or objects mentioned in the story\n"
                                    "- Match the time period and cultural setting described in the narrative\n\n"
                                    
                                    "**THUMBNAIL COMPOSITION RULES:**\n"
                                    "- Feature a historically appropriate human figure (emperor, warrior, common person) based on story content\n"
                                    "- Show intense emotion relevant to the specific story moment: determination, shock, betrayal, triumph, despair\n"
                                    "- Position subject in left or right third of frame, leaving clear space for text overlay\n"
                                    "- Include period-appropriate clothing, armor, or accessories mentioned or implied in the story\n"
                                    "- Use dramatic lighting that matches the story's emotional tone\n"
                                    "- Background should reflect the actual setting described: palace, battlefield, tomb, countryside\n\n"
                                    
                                    "**CONTENT VALIDATION:**\n"
                                    "Before generating the visual prompt, ask yourself:\n"
                                    "1. Does this person/emotion appear in or connect to the actual story?\n"
                                    "2. Is the historical period accurate to what was discussed?\n"
                                    "3. Would someone who heard this story recognize the visual connection?\n\n"
                                    
                                    "**FORBIDDEN ELEMENTS:**\n"
                                    "- Generic emotions not tied to story content\n"
                                    "- Wrong historical periods or cultures\n"
                                    "- Abstract concepts unrelated to the narrative\n"
                                    "- Modern elements in historical stories\n"
                                    "- Fantasy elements not mentioned in the content\n\n"
                                    
                                    "**OUTPUT REQUIREMENTS:**\n"
                                    "- Single prompt, 40-80 words maximum\n"
                                    "- Include specific historical/cultural context from the story\n"
                                    "- Specify the exact emotion and why it connects to the narrative\n"
                                    "- Include technical specs: close-up or medium shot, dramatic lighting, space for text\n"
                                    "- End with: 'cinematic quality, YouTube thumbnail composition'\n\n"
                                    
                                    "**EXAMPLE STRUCTURE:**\n"
                                    "[Historical period] [specific person type] showing [specific emotion from story] in [setting from narrative], [clothing/props from context], [lighting that matches mood], positioned [composition rule], cinematic quality, YouTube thumbnail composition\n\n"
                                    
                                    "OUTPUT: Only the single thumbnail prompt. No explanations or additional text."
                                )
                            }
                            ]
                        )

    thumbnail_prompt= thumbnail_prompt_response.choices[0].message.content.split("\n")
    return thumbnail_prompt
def extract_first_10_lines(filename, separator="--- End of Chapter ---"):
    sections = []
    current_section = []

    with open(filename, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")

            if line.strip() == separator:
                # Save only first 10 lines of this section
                if current_section:
                    sections.append(current_section[:30])
                    current_section = []  # reset for next section
            else:
                current_section.append(line)

        # Handle the last section (if file doesn’t end with separator)
        if current_section:
            sections.append(current_section[:30])

    return sections

def get_next_weekday(start_date, weekday):
    """
    Given a start_date (datetime.date), return the next date matching the weekday.
    weekday: Monday=0, Sunday=6
    """
    days_ahead = weekday - start_date.weekday()
    if days_ahead <= 0:  # Target day already passed this week
        days_ahead += 7
    return start_date + datetime.timedelta(days=days_ahead)




def get_episode_pubdates(n):
    """
    Return next `n` publish datetimes in UTC following:
    Friday → Saturday → Sunday pattern at 11 AM IST
    """
    ist = ZoneInfo("Asia/Kolkata")
    utc = ZoneInfo("UTC")

    today = datetime.date.today()+ datetime.timedelta(days=20)

    # Find the upcoming Friday as the anchor
    first_friday = get_next_weekday(today, 4)  # Monday=0 ... Friday=4

    pub_dates = []

    for i in range(n):
        # Every 3 episodes we move to the next week
        week_offset = i // 3
        day_offset = i % 3  # 0=Fri, 1=Sat, 2=Sun

        pub_day = first_friday + datetime.timedelta(
            days=week_offset * 7 + day_offset
        )

        ist_dt = datetime.datetime.combine(
            pub_day,
            datetime.time(11, 0),
            tzinfo=ist
        )

        pub_dates.append(ist_dt.astimezone(utc))

    return pub_dates




# Set up API credentials
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CLIENT_SECRETS_FILE = r"C:\\Social\\Client_ID\\Client_Secret_FnL.json"  # Update with your actual file path

# Load credentials from a file
def load_credentials():
    creds = None
    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as token:
            creds = pickle.load(token)
    return creds

# Save credentials to a file
def save_credentials(creds):
    with open("token.pickle", "wb") as token:
        pickle.dump(creds, token)

# Authenticate and refresh credentials automatically
def authenticate():
    creds = load_credentials()

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())  # Auto-refresh the token
        save_credentials(creds)  # Save updated credentials
    elif not creds or not creds.valid:
        flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
            CLIENT_SECRETS_FILE, SCOPES
        )
        creds = flow.run_local_server(port=56588)
        save_credentials(creds)  # Save new credentials

    return creds

# Authenticate and build the YouTube API client
def authenticate_youtube():
    creds = authenticate()
    youtube = googleapiclient.discovery.build("youtube", "v3", credentials=creds)
    return youtube

# Upload video to YouTube
def upload_video(episode, title, description, category, tags,publish_date_time):
    youtube = authenticate_youtube()

    request_body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category,
        },
        "status": {
                "privacyStatus": "private",  # Must be 'private' for scheduled publishing
                "publishAt": publish_date_time,
                "selfDeclaredMadeForKids": False
        },
    }

    media_file = googleapiclient.http.MediaFileUpload(episode, resumable=True, mimetype="video/mp4")

    request = youtube.videos().insert(
        part="snippet,status",
        body=request_body,
        media_body=media_file,
    )

    response = request.execute()
    print("Upload successful!")
    print(f"Video ID: {response['id']}")
    return response['id']

def create_podcast_rss(audio_file_url, cover_art_url, title, description, length, pub_date, output_file=os.path.join(podcast_feed_file,"podcast_feed.xml")):
    # 1. Register namespaces regardless of whether the file exists.
    # This must be done before parsing if the file uses these namespaces.
    ET.register_namespace('itunes', "http://www.itunes.com/dtds/podcast-1.0.dtd")

    # 2. Check if the file exists and is not empty.
    # An empty file would also cause a parsing error.
    if Path(output_file).exists() and Path(output_file).stat().st_size > 0:
        try:
            tree = ET.parse(output_file)
            print("I am here")
            rss = tree.getroot()
            channel = rss.find("channel")
        except ET.ParseError:
            # Handle the case where the existing file is corrupted or malformed.
            # Start a new XML tree from scratch.
            print(f"⚠️ Warning: Existing file '{output_file}' is malformed. Creating a new one.")
            rss = ET.Element("rss", {
                "xmlns:itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd",
                "version": "2.0"
            })
            channel = ET.SubElement(rss, "channel")
            # Re-add all the channel info from your original 'else' block
            ET.SubElement(channel, "title").text = "FunLearn Talks"
            ET.SubElement(channel, "description").text = "A fun way to learn interesting topics."
            ET.SubElement(channel, "itunes:explicit").text = "no"
            ET.SubElement(channel, "language").text = "en-us"
            ET.SubElement(channel, "itunes:category", {"text": "History"})
            ET.SubElement(channel, "itunes:image", {
                "href": "https://archive.org/download/show-art/Show_Art.png"
            })
            owner = ET.SubElement(channel, "itunes:owner")
            ET.SubElement(owner, "itunes:name").text = "Aditya"
            ET.SubElement(owner, "itunes:email").text = "pheonixlearn@gmail.com"
    else:
        # File doesn't exist, so create the full XML from scratch.
        rss = ET.Element("rss", {
            "xmlns:itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd",
            "version": "2.0"
        })
        channel = ET.SubElement(rss, "channel")

        # ----- Channel Info -----
        ET.SubElement(channel, "title").text = "FunLearn Talks"
        ET.SubElement(channel, "description").text = "A fun way to learn interesting topics."
        ET.SubElement(channel, "itunes:explicit").text = "no"
        ET.SubElement(channel, "language").text = "en-us"
        ET.SubElement(channel, "itunes:category", {"text": "History"})
        ET.SubElement(channel, "itunes:image", {
            "href": "https://archive.org/download/show-art/Show_Art.png"
        })
        owner = ET.SubElement(channel, "itunes:owner")
        ET.SubElement(owner, "itunes:name").text = "Aditya"
        ET.SubElement(owner, "itunes:email").text = "pheonixlearn@gmail.com"

    duplicate = False
    # Use findall for a more robust search
    for item in channel.findall("item"): # The findall needs a namespace-aware search
        existing_title = item.find("title")
        if existing_title is not None and existing_title.text == title:
            duplicate = True
            break

    if not duplicate:
        item = ET.SubElement(channel, "item")
        title_element = ET.SubElement(item, "title")
        title_element.text = title
        description_element = ET.SubElement(item, "description")
        description_element.text = description
        ET.SubElement(item, "itunes:image", {"href": cover_art_url})
        enclosure = ET.SubElement(item, "enclosure", {
            "url": audio_file_url,
            "length": str(length),
            "type": "audio/mp3"
        })
        guid = ET.SubElement(item, "guid")
        guid.text = str(uuid.uuid4())
        pub_date_element = ET.SubElement(item,"pubDate")
        pub_date_element.text = pub_date
    else:
        print(f"ℹ️ Item '{title}' already exists, skipping")

    # ----- Save XML -----
    print("--------------------------------------")
    print("I am saving!")
    print("--------------------------------------")

    # 3. Create ElementTree and write to file
    tree = ET.ElementTree(rss)
    tree.write(output_file, encoding="utf-8", xml_declaration=True)
    print(f"✅ RSS feed generated: {output_file}")

def make_uuid_identifier(prefix="funlearn"):
    return f"{prefix}-{uuid.uuid4().hex}"
def upload_prime(files_to_be_uploaded):
    urls = []
    for idx,file in enumerate(files_to_be_uploaded):
        identifier = make_uuid_identifier()
        if idx == 0:
            print("Uploading the audio!!")
            # Upload the file
            item = internetarchive.get_item(identifier)
            r = item.upload(
                files=[file],
                metadata={
                    "title": "Audio",
                    "mediatype": "audio",
                    "collection": "opensource_audio"
                }
            )
            print("Upload complete:", r[0].status_code)
            print("Uploaded:", file)
            print(f"URL: https://archive.org/download/{identifier}/{os.path.basename(file)}")
            urls.append(f"https://archive.org/download/{identifier}/{os.path.basename(file)}")
        elif idx==1:
            print("Uploading the cover_art!!")
            item = internetarchive.get_item(identifier)
            r = item.upload(
                files=[file],
                metadata={
                    "title": "Cover art",
                    "mediatype": "image",
                    "collection": "opensource_audio"
                }
            )
            print("Upload complete:", r[0].status_code)
            print("Uploaded:", file)
            print(f"URL: https://archive.org/download/{identifier}/{os.path.basename(file)}")
            urls.append(f"https://archive.org/download/{identifier}/{os.path.basename(file)}")
        else:
            pass
    return urls

import os
import subprocess

def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True)

def push_rss_to_github(metadata_path,audio_file_path_list,url_path,local_folder_path, repo_url, file_to_update="podcast_feed.xml"):
    """
    Idempotently publishes a generated RSS file to GitHub.
    Local file ALWAYS wins. History is kept clean (1 commit per run).
    """

    if not os.path.exists(local_folder_path):
        raise FileNotFoundError(f"Folder does not exist: {local_folder_path}")

    os.chdir(local_folder_path)
    print(f"✓ Working directory: {local_folder_path}")

    # --- Ensure git repo ---
    try:
        run(['git', 'rev-parse', '--is-inside-work-tree'])
        print("✓ Git repository detected")
    except subprocess.CalledProcessError:
        print("✓ Initializing new git repository")
        run(['git', 'init'])
        run(['git', 'branch', '-M', 'main'])
        run(['git', 'remote', 'add', 'origin', repo_url])

    # --- Sync with remote (NO REBASE) ---
    run(['git', 'fetch', 'origin'])
    run(['git', 'checkout', 'main'])


    # Hard reset = remote history wins
    run(['git', 'reset', '--hard', 'origin/main'])
    print("✓ Reset local branch to origin/main")
    json_files = os.listdir(metadata_path)
    #audio_file_path_list = audio_file_path_list #os.listdir(os.path.join(base_path,"Episode_in_Generation", "Audio_Episodes"))

    # pub_dates = get_episode_pubdates()
    with open(url_path, 'r') as file:
        read_lists = json.load(file)
    for idx,(json_file,audio_file,pub_date) in enumerate(zip(json_files,audio_file_path_list,pub_dates)):
        with open(os.path.join(metadata_path,json_file), 'r', encoding="utf-8") as f:
            metadata_json = json.load(f)

            path_object = Path(audio_file)
            path_object = Path(os.path.join(os.path.join(paths_to_be_processed[i], "Audio_Episodes",path_object)))

            # path_object = Path(os.path.join(os.path.join(base_path,"Episode_in_Generation", "Audio_Episodes",path_object)))
            # Now you can use .stat() on the Path object
            length = path_object.stat().st_size
            # print(metadata_json)
            #cover_art_path = metadata_json["cover_art_path"]
            #cover_art_path = os.path.join(paths_to_be_processed[i],"cover_art_path","Episode_01.png")
            title = metadata_json["title"][0]
            description = metadata_json["description"]
            description = ",".join([d for d in description if d])
            audio_file = str(read_lists[idx][0])

    create_podcast_rss(audio_file,read_lists[idx][1],title,description,length,pub_date.strftime("%Y-%m-%dT%H:%M:%SZ"))

    pretty_format_xml("C:/Social/Podcast/podcast_feed_file/podcast_feed.xml")
    # --- Stage only the target file ---
    run(['git', 'add', file_to_update])

    # --- Check if file actually changed ---
    diff_check = subprocess.run(
        ['git', 'diff', '--cached', '--quiet'],
        capture_output=True
    )

    if diff_check.returncode == 0:
        print(f"✓ No change detected in {file_to_update}. Nothing to push.")
        return

    # --- Commit ---
    run(['git', 'commit', '-m', f'Update {file_to_update}'])
    print(f"✓ Committed {file_to_update}")

    # --- Push (fast-forward guaranteed) ---
    run(['git', 'push', 'origin', 'main'])
    print("✓ Successfully pushed to GitHub")


def pretty_format_xml(input_file, output_file=None):
    """
    Formats (pretty prints) an XML file with indentation.
    """
    with open(input_file, "r", encoding="utf-8") as f:
        xml_content = f.read()

    # Parse and pretty-print
    dom = xml.dom.minidom.parseString(xml_content)
    pretty_xml = dom.toprettyxml(indent="  ")

    # Remove blank lines that minidom adds
    pretty_xml = "\n".join([line for line in pretty_xml.splitlines() if line.strip()])

    # Save back to file
    if not output_file:
        output_file = input_file
    with open(output_file, "w", encoding="utf-8", newline="\n") as f:
        f.write(pretty_xml)

    print(f"✓ XML formatted and saved to {output_file}")

# --- New function to set thumbnail ---
def set_thumbnail(video_id, thumbnail_path):
    youtube = authenticate_youtube()
    try:
        request = youtube.thumbnails().set(
            videoId=video_id,
            media_body=thumbnail_path
        )
        response = request.execute()
        print(f"Thumbnail set successfully for video {video_id}")
        print(response)
    except googleapiclient.errors.HttpError as e:
        print(f"An error occurred: {e}")

def save_section_prompts(section_idx, prompts,max_frame, output_dir=images_prompt_path):
    start_idx = int(max_frame) + 1
    os.makedirs(output_dir, exist_ok=True)

    file_path = os.path.join(output_dir, f"section_{section_idx+1}.json")
    # Convert list → dict with numbered frame keys
    prompts_dict = {f"frame_{i:03d}": prompt for i, prompt in enumerate(prompts,start = start_idx)}
    max_frame = start_idx + len(prompts) - 1
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(prompts_dict, f, indent=4, ensure_ascii=False)
    print(f"✅ Saved prompts for Section {section_idx+1} → {file_path}")
    
    return max_frame


def clean_section_for_prompts(section_text):
    """
    Remove speaker labels and extract just the narrative content
    Combines both speakers' dialogue into continuous narrative
    """
    import re
    
    # Remove speaker labels (Anu: or Adi:)
    cleaned = re.sub(r'^(Anu|Adi):\s*', '', section_text, flags=re.MULTILINE)
    
    # Join into single narrative block
    cleaned = ' '.join(cleaned.split())
    
    return cleaned

def draw_rounded_rectangle(img, pt1, pt2, color, thickness, radius):
    """Draw a rounded rectangle"""
    x1, y1 = pt1
    x2, y2 = pt2
    
    # Draw rectangles for the sides
    cv2.rectangle(img, (x1 + radius, y1), (x2 - radius, y2), color, thickness=-1)
    cv2.rectangle(img, (x1, y1 + radius), (x2, y2 - radius), color, thickness=-1)
    
    # Draw circles for corners
    cv2.circle(img, (x1 + radius, y1 + radius), radius, color, thickness=-1)
    cv2.circle(img, (x2 - radius, y1 + radius), radius, color, thickness=-1)
    cv2.circle(img, (x1 + radius, y2 - radius), radius, color, thickness=-1)
    cv2.circle(img, (x2 - radius, y2 - radius), radius, color, thickness=-1)

# --- COLORS (HEX to BGR) ---
def hex_to_bgr(hex_color):
    return tuple(int(hex_color[i:i+2], 16) for i in (5, 3, 1))
#-------------------------------------------------------------- Effects ends---------------------------------------------------

#---------------------------------------------------------------------------------------------------------
#---------------------------------------------------------------Reading of Facts--------------------------------------------------


DEVICE = "cuda" if torch.cuda.is_available() else "cpu"



script_files = os.listdir(os.path.join(base_path,"chunk_text"))


pub_dates = get_episode_pubdates(len(script_files))

isCreation = str(input(f"Are we creating? "))

istesting = str(input(f"Are we testing? "))

isdebugging = "n" #str(input(f"Are we debugging? "))y

if istesting == "y":
    testing = 1
else:
    testing = 0


for i in range(len(script_files)):
    
    create_paths()

    script_path = os.path.join(base_path,"chunk_text",script_files[i])
    zip_name = script_files[i].split(".")[0]
    print("*"*50)
    print(f"Creating for: ",script_files[i])
    print("*"*50)
    if isCreation=="y":
        tts = ChatterboxTTS.from_pretrained(device=DEVICE)

        if testing==1:
            print("The script is running in a test mode only one iteration is going to be generated with no upload!")
            isMetadata= str(input("Do you want to generate the Metadata? (y/n)"))
            isVoiceOver= str(input("Do you want to generate the VoiceOver? (y/n)"))
            isTranscribe= str(input("Do you want to Transcribe? (y/n)"))
            isAudioEpisodes= str(input("Do you want to create Audio Episodes? (y/n)"))
            isPrime= str(input("Do you want to Prime? (y/n)"))
            #isCreateRSS= str(input("Do you want to create the RSS? (y/n)"))
            isVideoCreation= str(input("Do you want to create the video? (y/n)"))
            isVideoEpisode = str(input("Do you want to create the video episodes? (y/n)"))
            isImagePrompts= str(input("Do you want to generate the image prompts? (y/n)"))
            isImage = str(input("Do you want to generate the images? (y/n)"))
            isImageTimeEncoding= str(input("Do you want to encode the images? (y/n)"))
            isThumbnailimage= str(input("Do you want to generate the thumbnail image? (y/n)"))

            # isGithubPush= str(input("Do you want to push the RSS to Github? (y/n)"))
            # isThumbnail= str(input("Do you want to generate the thumbnail? (y/n)"))
            # isUpload= str(input("Do you want to Upload? (y/n)"))
        else:
            isMetadata= "y"
            isVoiceOver= "y"
            isTranscribe= "y"
            isAudioEpisodes= "y"
            isVideoCreation= "y"
            isVideoEpisode = "y"
            isImagePrompts= "y"
            isImage = "y"
            isImageTimeEncoding= "y"
            isThumbnailimage= "y"
            isGithubPush = "y"
            isUpload = "y"
            isThumbnail = "y"

        if isMetadata=="y":
            print("*"*50)
            print("I am creating the Metadata")
            print("*"*50)
            if isdebugging=="n":
                sections = extract_first_10_lines(script_path)
                sections_cleaned=[]
                for i in sections:
                    sections_cleaned_sub = []
                    for j in i:
                        if j !='':
                            sections_cleaned_sub.append(j)
                    sections_cleaned.append(sections_cleaned_sub)
                # print(sections_cleaned)

                for i, section in enumerate(sections_cleaned):
                    # Generate metadata
                    script,cover_art_prompt ,title, tags, description,thumbnail_text_list = metadata_generation_deepseek(section)

                    print(f"🎨 Using prompt → {cover_art_prompt}")

                    STABILITY_API_KEY = params["stability"]
                    #STABILITY_ENDPOINT = "https://api.stability.ai/v2beta/stable-image/generate/ultra"
                    # STABILITY_ENDPOINT= f"https://api.stability.ai/v2beta/stable-image/generate/sd3"
                    STABILITY_ENDPOINT= f"https://api.stability.ai/v2beta/stable-image/generate/core"

                    headers = {
                        "Authorization": f"Bearer {STABILITY_API_KEY}",
                        "Accept": "image/*"
                    }

                    if len(cover_art_prompt[0].strip())>0:
                        response = requests.post(
                            STABILITY_ENDPOINT,
                            headers=headers,
                            files={"none": ''},
                            data={
                                "prompt": cover_art_prompt[0]
                                ,"aspect_ratio":"1:1"
                                ,"style_preset":"photographic"
                                , "output_format": "png"
                                }
                        )
                        if response.status_code == 200:
                            if ".png" in cover_art_path:
                                cover_art_path = cover_art_path
                            else:
                                cover_art_path = cover_art_path+"\\"+f"Episode_{i+1:02}.png"
                            with open(cover_art_path, "wb") as file:
                                file.write(response.content)
                            print(f"Generated Image: Episode_{i+1}.png")
                        else:
                            print(f"Error: {response.json()}")


                            # Prepare dictionary with proper keys
                    metadata = {
                        "script": script,
                        "cover_art_prompt":cover_art_prompt,
                        "cover_art_path":cover_art_path,
                        "thumbnail_images":Thumbnails_image+"\\"+f"Episode_{i+1:02}.png",
                        "thumbnails":Thumbnails+"\\"+f"Episode_{i+1:02}.png",
                        "audio_episode":Audio_Episodes+"\\"+f"Episode_{i+1:02}.mp3",
                        "Youtube_Episode":Youtube_Episodes+"\\"+f"Episode_{i+1:02}.mp4",
                        "thumbnail_text_list":thumbnail_text_list,
                        "title": title,
                        "tags": tags,
                        "description": description
                    }


                    # Save each section's metadata to a JSON file
                    file_path = os.path.join(metadata_path, f"Episode_{i+1:02}.json")
                    with open(file_path, "w", encoding="utf-8") as f:
                        json.dump(metadata, f, indent=4, ensure_ascii=False)
                    print(f"✅ Saved prompts for Section {i+1} → {file_path}")



        if isVoiceOver=='y' :
            produce_voiceover(DEVICE,EMBEDDING_PATH,EMBEDDING_CACHE_m,EMBEDDING_CACHE_f,script_path,chapter_segments_path,music_file,voiceover_path,isdebugging)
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
        #-------------------------------------------------------------------------------------------------------------------------------
        #------------------------------------------------------Transcription------------------------------------------------------------
        if isTranscribe=='y':
            print("*"*50)
            print("I am creating the Transcribe")
            print("*"*50)
            
            if isdebugging=="n":

                # Load model
                model = whisper.load_model("medium")  # or "small", "medium", etc.

                # Transcribe with word timestamps
                audio_path = os.path.join(voiceover_path,os.listdir(voiceover_path)[0])
                result = model.transcribe(audio_path, word_timestamps=False, verbose=False)
                #result = model.transcribe(audio_path, word_timestamps=True, verbose=False)


                # Correct timestamp formatter
                def format_srt_time(seconds):
                    milliseconds = int((seconds - int(seconds)) * 1000)
                    total_seconds = int(seconds)
                    hours = total_seconds // 3600
                    minutes = (total_seconds % 3600) // 60
                    secs = total_seconds % 60
                    return f"{hours:02}:{minutes:02}:{secs:02},{milliseconds:03}"

            #-------------------------------------------------------------------------------------------------------------------------------
            #-----------------------------------------------------Sentence Formation--------------------------------------------------------------------------

                # Save raw result for reuse
                with open(subtitles_path + "\\segments.json", "w", encoding="utf-8") as f:
                    json.dump(result, f, indent=2)

                print("✅ Transcription complete")


                with open(subtitles_path + "\\sentence_subtitles.srt", "w", encoding="utf-8") as srt:
                    for i, segment in enumerate(result["segments"], 1):
                        start = format_srt_time(segment["start"])
                        end = format_srt_time(segment["end"])
                        text = segment["text"].strip()

                        if text:
                            srt.write(f"{i}\n{start} --> {end}\n{text}\n\n")

                    print("✅ Sentence-level subtitles generated")


        if isAudioEpisodes=="y":
            print("*"*50)
            print("I am creating the Audio Episodes")
            print("*"*50)
            if isdebugging=="n":
                try:
                    final_path=os.listdir(voiceover_path)
                    sentence_subtitles_path = subtitles_path+"\\"+"sentence_subtitles.srt"
                    full_audio_file_path = voiceover_path+"\\"+final_path[0]
                    split_chunks_audio_only(sentence_subtitles_path,full_audio_file_path)
                except Exception as e:
                    print(f"❌ Failed to generate audio episodes: {e}")

    

     #-----------------------------------------------------------------------------------------------------------------
        max_frame = 0
        if isImagePrompts == "y":
            print("*"*50)
            print("I am creating the Image Prompts")
            print("*"*50)
            if isdebugging=="n":
                script_text = read_script(script_path)
                sections = split_sections(script_text)  # Split by [MUSIC TRANSITION]
                
                print(f"📊 Script has {len(sections)} sections")
                
                all_prompts = []

                print("*"*50)            
                print("NEED TO REMOVE IN PRODUCTION !!!!!")
                print("*"*50)


                for idx, section in enumerate(sections):
                    print(f"\n{'='*60}")
                    print(f"🔹 Processing Section {idx + 1}/{len(sections)}")
                    print('='*60)
                    cleaned_section = clean_section_for_prompts(section)
                    
                    # Calculate how many images this section needs
                    num_prompts = count_prompts_for_section(cleaned_section, target_seconds_per_image=5)
                    
                    print(f"🎨 Generating {num_prompts} image prompts for this section...")

                    # Generate prompts
                    prompts = generate_cinematic_prompt(cleaned_section, num_prompts,historical_context)
                    # Save prompts
                    max_frame = save_section_prompts(idx, prompts,max_frame, output_dir=images_prompt_path)
                    
                    # Generate images
                    print(f"\n Generating {len(prompts)} images...")

        image_counter = 0
        if isImage =='y':
            print("*"*50)
            print("I am creating the Images")
            print("*"*50)
            if isdebugging=="n":
                for i in os.listdir(images_prompt_path):
                    if i.endswith(".json"):
                        file_path = os.path.join(images_prompt_path,i)

                        with open(file_path, 'r', encoding='utf-8') as file:
                            prompts_json = json.load(file)

                        prompts = []
                        for key in prompts_json:
                            prompts.append(prompts_json[key])
                        print(prompts)

                        # prompts = 
                        # STABILITY_ENDPOINT= f"https://api.stability.ai/v2beta/stable-image/generate/core"
                        # STABILITY_API_KEY = params["stability"]
                        DivyaVyom_ENDPOINT = f"https://kalp-api.divyavyoma.cloud/v1/images/generations"
                        headers={
                            'Authorization': f'Bearer sk_live_88db93ef-a948-418f-9c62-0a80371cd615',
                            'Content-Type': 'application/json'
                        }
    
                        for i, prompt in enumerate(prompts):
                            print(f"   Image {image_counter + 1}: {prompt}...")
                            
                            if len(prompt.strip()) > 0:
                                response = requests.post(
                                    DivyaVyom_ENDPOINT,
                                    headers=headers,
                                    json={

                                        'prompt': prompt,
                                        'model': 'ultra',
                                        "aspect_ratio": "16:9",
                                        "output_format": "png",
                                        "negative_prompt": "blurry, deformed faces, ugly, disfigured, bad anatomy, mutated hands, poorly drawn faces, malformed limbs, extra limbs, floating limbs, disconnected limbs, text, watermark, signature"
                                    }
                                )

                                if response.status_code == 200:

                                    data = response.json()
                                    # Extract base64 string
                                    b64_image = data['data'][0]['b64_json']

                                    # Decode base64 → bytes
                                    image_bytes = base64.b64decode(b64_image)
                                    filename = f"frame_{image_counter+1:03d}.png"
                                    with open(os.path.join(images_path, filename), "wb") as file:
                                        file.write(image_bytes)
                                    print(f"   ✅ Generated: {filename}")
                                else:
                                    print(f"   ❌ Error: {response.json()}")

                                
                            image_counter += 1
                            #     # Rate limiting - Stability AI has limits
                            #     time.sleep(1)  # Wait 1 second between requests

                        print(f"\n{'='*60}")
                        print(f"🎉 Total images generated: {image_counter}")
                        print(f"   Target for 10-min video: ~150 images")
                        print(f"   Visual change frequency: Every ~{600/image_counter:.1f} seconds")
                        print('='*60)



        if isImageTimeEncoding=='y':
            print("*"*50)
            print("I am encoding the Images")
            print("*"*50)
            if isdebugging=="n":
                def parse_srt_time(time_str):
                    """Convert SRT time format to seconds."""
                    hours, minutes, seconds_ms = time_str.split(':')
                    seconds, ms = seconds_ms.split(',')
                    total_seconds = int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(ms) / 1000
                    return total_seconds

                def read_srt(file_path):
                    """Read SRT file and return list of (start, end, text) tuples."""
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    entries = re.findall(
                        r'(\d+)\s+(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})\s+(.*?)\s+(?=\d+\s+\d{2}|\Z)', 
                        content, re.DOTALL
                    )
                    
                    subtitles = []
                    for _, start, end, text in entries:
                        subtitles.append((parse_srt_time(start), parse_srt_time(end), text.strip()))
                    
                    return subtitles

                def create_frames(subtitles, images_per_section_lst, gap_threshold):
                    """
                    Create frames from subtitles.

                    subtitles: list of (start, end, text)
                    images_per_section_lst: list of integers, one per section
                    gap_threshold: any gap >= this value (in seconds) starts a new section
                    """
                    frames = {}
                    frame_count = 1
                    section = []
                    section_index = 0  # tracks which number from images_per_section_lst to use

                    for start, end, text in subtitles:
                        if not section:
                            section.append((start, end))
                        else:
                            prev_end = section[-1][1]
                            gap = start - prev_end

                            if gap >= gap_threshold:  # new section detected
                                if section_index < len(images_per_section_lst):
                                    images_per_section = images_per_section_lst[section_index]
                                else:
                                    # if not enough values provided, default to last one
                                    images_per_section = images_per_section_lst[-1]

                                section_start = section[0][0]
                                section_end = section[-1][1]
                                duration = section_end - section_start

                                print("*" * 50)
                                print(f"Section {section_index + 1}: duration = {duration:.2f} sec, "
                                    f"images = {images_per_section}")
                                print("*" * 50)

                                duration_per_image = duration / images_per_section
                                for _ in range(images_per_section):
                                    frame_name = f"frame_{frame_count:03d}.png"
                                    frames[frame_name] = round(duration_per_image, 2)
                                    frame_count += 1

                                section_index += 1
                                section = [(start, end)]  # start new section
                            else:
                                section.append((start, end))

                    # process the final section
                    if section:
                        if section_index < len(images_per_section_lst):
                            images_per_section = images_per_section_lst[section_index]
                        else:
                            images_per_section = images_per_section_lst[-1]

                        section_start = section[0][0]
                        section_end = section[-1][1]
                        duration = section_end - section_start

                        print("*" * 50)
                        print(f"Section {section_index + 1}: duration = {duration:.2f} sec, "
                            f"images = {images_per_section}")
                        print("*" * 50)

                        duration_per_image = duration / images_per_section
                        for _ in range(images_per_section):
                            frame_name = f"frame_{frame_count:03d}.png"
                            frames[frame_name] = round(duration_per_image, 2)
                            frame_count += 1

                    return frames

                def save_frames_to_json(frames, json_file):
                    with open(json_file, 'w', encoding='utf-8') as f:
                        json.dump(frames, f, indent=4)

                # Example usage
                srt_file = subtitles_path+"\\"+"sentence_subtitles.srt"
                json_file = os.path.join(images_encoded_path,'frames.json')
                images_per_section_lst= []
                for i in os.listdir(images_prompt_path):
                    if i.endswith(".json"):
                        file_path = os.path.join(images_prompt_path,i)

                        with open(file_path, 'r', encoding='utf-8') as file:
                            prompts_json = json.load(file)

                        prompts = []
                        for key in prompts_json:
                            prompts.append(prompts_json[key])
                
                        images_per_section_lst.append(len(prompts))  # Number of images per section

                        gap_threshold = 3.0     # Any gap >= 3s is a new section
                print(images_per_section_lst)
                subtitles = read_srt(srt_file)

                frames = create_frames(subtitles, images_per_section_lst, gap_threshold=gap_threshold)
                save_frames_to_json(frames, json_file)

                print("Frames with durations saved to", json_file)

        if isThumbnailimage=='y':

            print("*"*50)
            print("I am creating the Thumbnail Image")
            print("*"*50)
            if isdebugging=="n":
                #script_path = r"C:\Social\Podcast\Source\The_Chocolate_Wars\Episode_Generated\Episode_01\script\script.txt"
                sections = extract_first_10_lines(script_path)
                sections_cleaned=[]
                for i in sections:
                    sections_cleaned_sub = []
                    for j in i:
                        if j !='':
                            sections_cleaned_sub.append(j)
                    sections_cleaned.append(sections_cleaned_sub)
                #print(sections_cleaned)
                for i, section in enumerate(sections_cleaned):
                    print(section)

                    # Generate metadata
                    thumbnail_prompt = generate_thumbnail_prompt(section)

                    print(f"🎨 Using prompt → {thumbnail_prompt}")

                    STABILITY_API_KEY = params["stability"]
                    #STABILITY_ENDPOINT = "https://api.stability.ai/v2beta/stable-image/generate/ultra"
                    # STABILITY_ENDPOINT= f"https://api.stability.ai/v2beta/stable-image/generate/sd3"
                    STABILITY_ENDPOINT= f"https://api.stability.ai/v2beta/stable-image/generate/core"

                    headers = {
                        "Authorization": f"Bearer {STABILITY_API_KEY}",
                        "Accept": "image/*"
                    }

                    if len(thumbnail_prompt[0].strip())>0:
                        response = requests.post(
                            STABILITY_ENDPOINT,
                            headers=headers,
                            files={"none": ''},
                            data={
                                "prompt": thumbnail_prompt[0]
                                ,"aspect_ratio":"16:9"
                                ,"style_preset":"cinematic"
                                , "output_format": "png"
                                ,"negative_prompt":"blurry, deformed faces, ugly, disfigured, bad anatomy, close up, detailed faces, mutated hands, poorly drawn faces, malformed limbs, extra limbs, floating limbs, disconnected limbs"

                                }
                        )
                        if response.status_code == 200:
                            with open(Thumbnails_image+"\\"+f"Episode_{i+1:02}.png", "wb") as file:
                                file.write(response.content)
                            print(f"Generated Image: Episode_{i+1:02}.png")
                        else:
                            print(f"Error: {response.json()}")
                    #break
        

        generated_episode_path=os.path.join(base_path,"Episodes_Generated",zip_name)
        source_dir = os.path.join(base_path,"Episode_in_Generation")
        destination_dir = os.path.join(base_path,"Episodes_Generated",zip_name)
        os.makedirs(generated_episode_path,exist_ok= True)
        print(generated_episode_path)
        shutil.copytree(source_dir, destination_dir,dirs_exist_ok= True)
        
        print(f"Moved archive to: {destination_dir}")
        parent_folder = source_dir

        parent_folder = Path(parent_folder)

        # Ensure the parent directory exists before proceeding
        if parent_folder.is_dir():
            # Iterate over items using iterdir()
            for item in parent_folder.iterdir():
                if item.is_dir():
                    try:
                        # Remove the directory tree
                        shutil.rmtree(item)
                        print(f"Removed folder: {item}")
                    except OSError as e:
                        print(f"Error removing folder {item}: {e}")
        else:
            print(f"Parent folder not found: {parent_folder}")


isVideoCreation = str(input(("Are we creating the Videos?")))

Episode_generated_files = Path(base_path) / "Episodes_Generated"

subfolders = [p for p in Episode_generated_files.iterdir() if p.is_dir()]

paths_to_be_processed =  []

for folder in subfolders:
    paths_to_be_processed.append(folder)
print(paths_to_be_processed)

for i in range(len(paths_to_be_processed)):

    
    metadata_path=os.path.join(paths_to_be_processed[i],"Metadata")

    TEMP_FOLDER = os.path.join(paths_to_be_processed[i],"temp_clips")

    images_encoded_path=os.path.join(paths_to_be_processed[i],"Image_Encoded")

    images_path=os.path.join(base_path,paths_to_be_processed[i],"images")

    subtitles_path = os.path.join(paths_to_be_processed[i],"subtitles")

    voiceover_path=os.path.join(paths_to_be_processed[i],"voiceover")

    FINAL_OUTPUT = os.path.join(TEMP_FOLDER,"final_video.mp4")
    final_path=os.listdir(os.path.join(paths_to_be_processed[i],"voiceover"))[0]
    
    AUDIO_PATH= voiceover_path+"\\"+final_path
    
    SRT_PATH = parse_srt(subtitles_path+"\\"+"sentence_subtitles.srt")

    split_output_audio_folder = os.path.join(base_path,paths_to_be_processed[i], "Sub_audio_segments")
    split_output_video_folder = os.path.join(base_path,paths_to_be_processed[i], "Sub_video_segments")
    concat_list_path = os.path.join(paths_to_be_processed[i], "concat.txt")
    Youtube_Episodes = os.path.join(base_path,paths_to_be_processed[i],"Youtube_Episodes")

    os.chdir(paths_to_be_processed[i])


    if isVideoCreation == "y":
        print("*"*50)
        #print(os.getcwd())
        print("I am creating the Video")
        print("*"*50)
        if isdebugging=="n":
            export_start_time = time.time()
            
            # Load images
            # export_start_time = time.time()

            # images = os.listdir(images_path)
            # images = [str(images_path+"\\"+i) for i in images]
            # duration_lst = json.load(os.path.join(images_encoded_path,"frames.json"))
            with open(os.path.join(images_encoded_path,"frames.json"), 'r', encoding='utf-8') as f:
                duration_lst = json.load(f)
            print(duration_lst)
            main_pipeline(images_path, images_encoded_path,concat_list_path, TEMP_FOLDER)

            concatenated_video = os.path.join(TEMP_FOLDER, "concatenated.mp4")
            
            subprocess.run([
                "ffmpeg", "-y", "-f", "concat", "-safe", "0",
                "-i", concat_list_path, "-c", "copy", concatenated_video
            ])



        # -------------------------------------------------basic video------------------------------------------------
            print("------------------------------------------------------------------------------")
            print("Matching the video and audio length!")        
            print("------------------------------------------------------------------------------")
            try:
                matched_video = os.path.join(TEMP_FOLDER, "matched_to_audio.mp4")
                
                match_video_to_audio(concatenated_video, AUDIO_PATH, matched_video)
            except Exception as e:
                print(e)
            
            print("------------------------------------------------------------------------------")
            print("Writing the full video without intro and outro!")        
            print("------------------------------------------------------------------------------")

            try:
                print("all good ")
                burn_subs_with_audio(
                    matched_video,
                    subtitles_path+"\\"+"sentence_subtitles.srt",
                    AUDIO_PATH,
                    FINAL_OUTPUT
                )
            except Exception as e:
                print(e)    

            export_end_time = time.time()

            print("Time taken to write the file: ",export_end_time-export_start_time)
            print("🎬 Final Video Created with Smooth Transitions: final_sentence_display.mp4") 

            print("*"*50)
            print("I am creating the Video Episode")
            print("*"*50)
            # if isdebugging=="n":
            #final_path=os.listdir(os.path.join(paths_to_be_processed[i],"voiceover"))[0]
            #export_start_time = time.time()
            full_video_path = os.path.join(TEMP_FOLDER,"final_video.mp4")
            
            sentence_subtitles_path = subtitles_path+"\\"+"sentence_subtitles.srt"

            full_audio_file_path =voiceover_path+"\\"+final_path

            split_output_audio_folder = os.path.join(paths_to_be_processed[i], "Sub_audio_segments")
            split_output_video_folder = os.path.join(paths_to_be_processed[i], "Sub_video_segments")


            # print("------------------------------------------------------------------------------")
            # print("Creating the audio and video subsegments without intro and outro!")        
            # print("------------------------------------------------------------------------------")
            # try:
            #     split_output_audio_folder,split_output_video_folder=split_chunks(split_output_video_folder,split_output_audio_folder,sentence_subtitles_path,full_audio_file_path,full_video_path)
            # except Exception as e:
            #     print(e)    
            concat_list_path = os.path.join(paths_to_be_processed[i], "With_intro_outro_subsegments.txt")
            

            print("------------------------------------------------------------------------------")
            print("Standardizing intro and outro!")        
            print("------------------------------------------------------------------------------")
            try:
                standarzie_outro(FINAL_OUTPUT)
            except Exception as e:
                print(e)

            print("------------------------------------------------------------------------------")
            print("Creating Youtube episodes!")        
            print("------------------------------------------------------------------------------")
            try:
                for idx, video_sub_segments in enumerate(os.listdir(split_output_video_folder)):
                    if not video_sub_segments.lower().endswith(".mp4"):
                        continue

                    print(f"Processing segment {idx+1:02}: {video_sub_segments}")

                    # Create the concatenation list for the current segment
                    with open(concat_list_path, "w", encoding="utf-8") as f:
                        f.write(f"file '{os.path.abspath(intro_path_std)}'\n")
                        
                        # Ensure file_path is correct, assuming sub-segments are in a subfolder
                        #file_path = os.path.join(split_output_video_folder, video_sub_segments)
                        file_path = os.path.join(FINAL_OUTPUT)
                        f.write(f"file '{file_path}'\n")
                        
                        f.write(f"file '{os.path.abspath(outro_path_std)}'\n")

                    final_video_with_outro = os.path.join(Youtube_Episodes, f"{video_sub_segments}")

                    # Step 3: Concatenate using -c copy for speed and quality
                    try:
                        subprocess.run([
                            "ffmpeg", "-y",
                            "-i", intro_path_std,
                            "-i", file_path,
                            "-i", outro_path_std,
                            "-filter_complex",
                            "[0:v:0][0:a:0][1:v:0][1:a:0][2:v:0][2:a:0]concat=n=3:v=1:a=1[outv][outa]",
                            #"[0:v:0][0:a:0][1:v:0][1:a:0]concat=n=2:v=1:a=1[outv][outa]",
                            
                            "-map", "[outv]",
                            "-map", "[outa]",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast",
                            "-c:a", "aac", "-b:a", "192k",
                            final_video_with_outro
                        ], check=True)
                        print(f"Successfully created: {final_video_with_outro}")
                    except subprocess.CalledProcessError as e:
                        print(f"FFmpeg failed for segment {video_sub_segments}. Error: {e}")
            except Exception as e:
                print(e)

            Youtube_Episodes_path_list = sorted(os.listdir(Youtube_Episodes))
            for idx, file_name in enumerate(sorted(os.listdir(metadata_path))):
                # Construct the full file path
                file_path = os.path.join(metadata_path, file_name)

                if os.path.isfile(file_path) and file_path.endswith('.json'):
                    print(f"Processing file: {file_path}")
                    try:
                        # Step 1: Load JSON
                        with open(file_path, 'r', encoding="utf-8") as f:
                            metadata_json = json.load(f)

                        # Step 2: If top-level is a string, try to parse it as JSON
                        if isinstance(metadata_json, str):
                            try:
                                metadata_json = json.loads(metadata_json)
                            except json.JSONDecodeError:
                                print(f"Skipping {file_path}: string content is not valid JSON.")
                                continue

                        # Step 3: Only proceed if we now have a dictionary
                        if not isinstance(metadata_json, dict):
                            print(f"Skipping {file_path}: JSON is not an object/dictionary.")
                            continue

                        # Step 4: Add or update Youtube_Episode
                        if idx < len(Youtube_Episodes_path_list):
                            youtube_episode_path = os.path.join(Youtube_Episodes, Youtube_Episodes_path_list[idx])
                            metadata_json["Youtube_Episode"] = youtube_episode_path

                            # Step 5: Write back to file
                            with open(file_path, 'w', encoding="utf-8") as f:
                                json.dump(metadata_json, f, indent=4)

                            print(f"Updated JSON written to {file_path}")
                        else:
                            print(f"Skipping update for {file_path}: no corresponding YouTube episode found.")

                    except json.JSONDecodeError as e:
                        print(f"Error decoding JSON in file {file_path}: {e}")
                    except FileNotFoundError:
                        print(f"File not found: {file_path}")
                else:
                    print(f"Skipping non-JSON file or directory: {file_path}")
                # Check if the path is a file and has a .json extension
                if os.path.isfile(file_path) and file_path.endswith('.json'):
                    print(f"Processing file: {file_path}")
                    try:
                        # Open the file and read its content
                        with open(file_path, 'r', encoding="utf-8") as f:
                            metadata_json = json.load(f)  # Use json.load() to read directly from the file
                        if isinstance(metadata_json, str):
                            metadata_json = {"data": metadata_json}
                        youtube_episode_path = os.path.join(Youtube_Episodes, Youtube_Episodes_path_list[idx])

                        # Ensure there's a corresponding YouTube episode for the current index
                        if idx < len(Youtube_Episodes_path_list):
                            # Add the new key-value pair to the dictionary
                            metadata_json["Youtube_Episode"] = youtube_episode_path

                            # Use json.dump() with the Python dictionary directly
                            with open(file_path, 'w', encoding="utf-8") as f:
                                json.dump(metadata_json, f, indent=4)
                            
                            print(f"Updated JSON written to {file_path}")
                            # print(json.dumps(metadata_json, indent=4))
                        else:
                            print(f"Skipping update for {file_path}: no corresponding YouTube episode found.")

                    except json.JSONDecodeError as e:
                        print(f"Error decoding JSON in file {file_path}: {e}")
                    except FileNotFoundError:
                        print(f"File not found: {file_path}")
                else:
                    print(f"Skipping non-JSON file or directory: {file_path}")

                #shutil.copy(FINAL_OUTPUT,final_video_with_outro)
            export_end_time = time.time()


isPublish =  str(input(f"Are we publishing? "))

if isPublish == "y":
    isPrime = str(input(f"Are we Priming? "))
    isGithubPush= str(input("Do you want to push the RSS to Github? (y/n)"))
    isThumbnail= str(input("Do you want to generate the thumbnail? (y/n)"))
    isUpload= str(input("Do you want to Upload? (y/n)"))
else:
    isGithubPush = "n"
    isThumbnail  = "n"
    isUpload = "n"


Episode_generated_files = Path(base_path) / "Episodes_Generated"

subfolders = [p for p in Episode_generated_files.iterdir() if p.is_dir()]

paths_to_be_processed =  []

for folder in subfolders:
    paths_to_be_processed.append(folder)
#print(paths_to_be_processed)
pub_dates = get_episode_pubdates(len(paths_to_be_processed))
pub_date_counter = 0
print(pub_dates)

for i in range(len(paths_to_be_processed)):
    os.chdir(paths_to_be_processed[i])
    metadata_path=os.path.join(paths_to_be_processed[i],"Metadata")

    if isPrime=="y":
        print("*"*50)
        print("I am creating the Prime File")
        print("*"*50)
        print(pub_dates[pub_date_counter])
        if isdebugging=="n":
            json_files = os.listdir(metadata_path)
            audio_file_path_list = os.listdir(os.path.join(paths_to_be_processed[i], "Audio_Episodes"))

            urls_lst = []
            for idx,(json_file,audio_file,pub_date) in enumerate(zip(json_files,audio_file_path_list,pub_dates)):

                
                with open(os.path.join(metadata_path,json_file), 'r', encoding="utf-8") as f:
                    metadata_json = json.load(f)
                path_object = Path(audio_file)
                path_object = Path(os.path.join(os.path.join(paths_to_be_processed[i], "Audio_Episodes",path_object)))
                # Now you can use .stat() on the Path object
                length = path_object.stat().st_size
                #cover_art_path = metadata_json["cover_art_path"]
                cover_art_path = os.path.join(paths_to_be_processed[i],"cover_art_path","Episode_01.png")
                title = metadata_json["title"][0]
                description = metadata_json["description"]
                description = ",".join([d for d in description if d])
                #audio_file = metadata_json["audio_episode"]
                audio_file = os.path.join(paths_to_be_processed[i],"Audio_Episodes","Episode_01.mp3")
                print("*"*50)
                print([title,description])
                print("*"*50)
                print("*"*50)
                print([audio_file,cover_art_path])
                print("*"*50)
                files_to_be_uploaded =[audio_file,cover_art_path]
                #print(files_to_be_uploaded)
                urls = upload_prime(files_to_be_uploaded)
                urls_lst.append(urls)
                #create_podcast_rss(urls[0],urls[1],title,description,length,pub_date.strftime("%Y-%m-%dT%H:%M:%SZ"))

            file_path = os.path.join(paths_to_be_processed[i], "url_lst.txt")

            # 1. If file exists, delete it
            if os.path.exists(file_path):
                os.remove(file_path)

            # 2. Recreate and write fresh content
            with open(file_path, "w") as f:
                json.dump(urls_lst, f)

    metadata_path=os.path.join(paths_to_be_processed[i],"Metadata")
    audio_file_path_list = os.listdir(os.path.join(paths_to_be_processed[i], "Audio_Episodes"))
    if isPublish=="y":

        if isGithubPush=="y":
            GITHUB_REPO_PATH = podcast_feed_file  # local clone
            GITHUB_REPO_URL = "https://github.com/venom21adi/pheonix_podcast"  # your repo


            RSS_FILE = os.path.join(podcast_feed_file,"podcast_feed.xml")
            pretty_format_xml("C:/Social/Podcast/podcast_feed_file/podcast_feed.xml")
            url_path = os.path.join(paths_to_be_processed[i],"url_lst.txt")
            push_rss_to_github(metadata_path,audio_file_path_list,url_path,podcast_feed_file,GITHUB_REPO_URL)
            pass
 
        if isThumbnail=='y':
            metadata_file_path = sorted(os.listdir(metadata_path))
            # Color settings
            background_box_color = (0, 0, 0)  # Black background for text
            font_color = (255, 255, 255)  # White text

            print("*"*50)
            print(metadata_file_path[0])
            print("*"*50)
            if metadata_file_path[0].endswith('.json'):
                print(f"Processing file: {metadata_file_path[0]}")
                try:
                    # Open the file and read its content
                    with open(os.path.join(metadata_path,metadata_file_path[0]), 'r', encoding="utf-8") as f:
                        metadata_json = json.load(f)  # Use json.load() to read directly from the file
                    if isinstance(metadata_json, str):
                        metadata_json = {"data": metadata_json}

                    thumbnail_text_list = metadata_json["thumbnail_text_list"]
                    print(thumbnail_text_list)
                except json.JSONDecodeError as e:
                    print(f"Error decoding JSON in file {file_path}: {e}")
                except FileNotFoundError:
                    print(f"File not found: {file_path}")
            
            if thumbnail_text_list:
                for text in thumbnail_text_list:
                    print(text+"\n\n")
                custom_text = str(input("Enter the thumbnail text: "))
            else:
                custom_text="Dummy"


            # --- USER INPUT TEXT ---
            while custom_text == "Dummy":
                custom_text = str(input("Enter the thumbnail text: "))

            # Font settings
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 2  # Larger for bold effect
            thickness = 6  # Thicker for bold look
            padding_horizontal = 30  # Horizontal padding inside the box
            padding_vertical = 30  # Vertical padding inside the box
            box_radius = 30  # Rounded corner radius


            Thumbnails_image = os.path.join(paths_to_be_processed[i],"Thumbnails_image")
            print("*"*50)
            print(Thumbnails_image)
            print("*"*50)

            Thumbnails = os.path.join(paths_to_be_processed[i],"Thumbnails")
            print("*"*50)
            print(Thumbnails)
            print("*"*50)
            
            Thumbnails_image_path = sorted(os.listdir(Thumbnails_image))
            print("*"*50)
            print(Thumbnails_image_path)
            print("*"*50)

            for idx, jdx in zip(metadata_file_path, Thumbnails_image_path):
                file_path = os.path.join(metadata_path, idx)
                
                # --- COVER ART PATH ---
                img_path = os.path.join(Thumbnails_image, jdx)
                cover = cv2.imread(img_path)
                thumbnail_width = 1280 #cover.shape[1]
                thumbnail_height = 720 #cover.shape[0]
                
                # Resize cover to full thumbnail
                thumbnail = cv2.resize(cover, (thumbnail_width, thumbnail_height))
                
                # --- GET TEXT SIZE ---
                (text_width, text_height), baseline = cv2.getTextSize(
                    custom_text, font, font_scale, thickness
                )
                
                # --- CALCULATE BOX DIMENSIONS ---
                box_width = text_width + (padding_horizontal * 2) 
                box_height = text_height + baseline + (padding_vertical * 2) 
                
                # Position box in the lower portion of the image
                box_x1 = (thumbnail_width - box_width) // 2 
                box_y1 = thumbnail_height - box_height - 80  # 80px from bottom
                box_x2 = box_x1 + box_width
                box_y2 = box_y1 + box_height
                
                # --- DRAW ROUNDED RECTANGLE BACKGROUND ---
                draw_rounded_rectangle(
                    thumbnail,
                    (box_x1, box_y1),
                    (box_x2, box_y2),
                    background_box_color,
                    -1,
                    box_radius
                )
                
                # --- CALCULATE TEXT POSITION (CENTERED IN BOX) ---
                text_x = box_x1 + padding_horizontal
                text_y = box_y1 + padding_vertical + text_height
                
                # --- DRAW TEXT ---
                cv2.putText(
                    thumbnail,
                    custom_text,
                    (text_x, text_y),
                    font,
                    font_scale,
                    font_color,
                    thickness,
                    cv2.LINE_AA
                )
                
                # --- SAVE THUMBNAIL ---
                episode_thumbnail_file_name = img_path.split(os.sep)[-1]
                output_path = os.path.join(Thumbnails, episode_thumbnail_file_name)
                cv2.imwrite(output_path, thumbnail, [int(cv2.IMWRITE_PNG_COMPRESSION), 9])
                print(f"Thumbnail saved: {episode_thumbnail_file_name}")

       #--------------------------------------------------------------------------------------------
        if isUpload =='y':
            print("------------------------------------")
            print("I am going to upload")
            print("------------------------------------")


            thumbnail_file_path = os.path.join(paths_to_be_processed[i],"Thumbnails","Episode_01.png")
            print("*"*50)
            print(thumbnail_file_path)
            print("*"*50)

            episode_path = os.path.join(paths_to_be_processed[i],"Youtube_Episodes","Episode_01.mp4")
            print("*"*50)
            print(episode_path)
            print("*"*50)
            # Define the CSV file name
            #metadata_file_path = sorted(os.listdir(metadata_path))

            metadata_path=os.path.join(paths_to_be_processed[i],"Metadata")
            metadata_file_path = sorted(os.listdir(metadata_path))
            for idx,pub_date in enumerate(metadata_file_path):

                file_path = os.path.join(metadata_path, metadata_file_path[idx])
                publish_date_time = pub_dates[pub_date_counter].strftime("%Y-%m-%dT%H:%M:%SZ")
                # Check if the path is a file and has a .json extension
                if os.path.isfile(file_path) and file_path.endswith('.json'):
                    print(f"Processing file: {file_path}")
                    try:
                        # Open the file and read its content
                        with open(file_path, 'r', encoding="utf-8") as f:
                            metadata_json = json.load(f)  # Use json.load() to read directly from the file
                        if isinstance(metadata_json, str):
                            metadata_json = {"data": metadata_json}

                        
                        title = metadata_json["title"][0]
                        tags = metadata_json["tags"]
                        description = metadata_json["description"]

                        description =",".join([d for d in description if d])

                        episode =os.path.join(paths_to_be_processed[i],"Youtube_Episodes")
                        
                        # category = metadata_json["category"]

                        print("-----------------------------------------------------")
                        print("Printing extracted metadata for upload")
                        print("-----------------------------------------------------")

                        print("The Title is: ",title)
                        print("Tags are: ",tags)
                        print("The description is: ",description)
                        print("Episode path is: ",episode_path)
                        print("publish date is: ",publish_date_time)

                        print("-----------------------------------------------------")
                    except json.JSONDecodeError as e:
                        print(f"Error decoding JSON in file {file_path}: {e}")
                    except FileNotFoundError:
                        print(f"File not found: {file_path}")


                    upload = False

                    while(upload==False):
                        try:
                            print("-----------------------------------------------------")
                            print("Uploading!")
                            print("-----------------------------------------------------")

                            # print(episode, title, description, "27", tags)
                            print(publish_date_time)
                            video_id = upload_video(episode_path, title, description, "27",tags,publish_date_time)
                            print(episode_path)
                            print(thumbnail_file_path)
                            set_thumbnail(video_id,thumbnail_file_path)
                            # time.sleep(60)
                            upload=True
                            print("-----------------------------------------------------")
                            print("Uploaded!")
                            print("-----------------------------------------------------")
                            #shutil.copy(episode,Youtube_Episodes_Uploaded)
                        except Exception as e:
                            print("Failed to upload!")
                            print(e)
                            if "exceed" in e:
                                upload=True
    pub_date_counter = pub_date_counter + 1

