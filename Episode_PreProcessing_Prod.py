
import os
import json 
from dotenv import load_dotenv

load_dotenv()
from openai import OpenAI
from common.prompts import script_creation_prompt
from utils.episode_script_creation import generate_short_form_episodes, generate_episode_script


client = OpenAI()

#-------------------------------------------------------------------------------------
BOOK = "Brief_History_of_Roman_Empire"

#-------------------------------------------------------------------------------------

with open("config.json", "r") as f:
    config = json.load(f)

base_path = config[BOOK]["base_path"]
source_path = config[BOOK]["source_path"]


os.chdir(base_path)

os.makedirs("Episode_in_Genearation",exist_ok=True)
os.makedirs(source_path,exist_ok=True)

script_path = os.path.join(base_path,"Episode_in_Generation","script","script.txt")

os.makedirs(os.path.dirname(script_path),exist_ok=True)

output_dir = os.path.join(base_path,"Episode_in_Generation","chunk_text")

os.makedirs(output_dir,exist_ok=True)



episode_script_creation_prompt = script_creation_prompt()


generate_short_form_episodes(episode_script_creation_prompt,source_path, output_dir)