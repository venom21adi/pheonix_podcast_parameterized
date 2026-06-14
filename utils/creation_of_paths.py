import os   

def create_paths(base_path):

    print("*"*50)

    metadata_path=os.path.join(base_path,"Episode_in_Generation","Metadata")

    os.makedirs(metadata_path,exist_ok=True)

    cover_art_path=os.path.join(base_path,"Episode_in_Generation","cover_art_path")

    os.makedirs(cover_art_path,exist_ok=True)

    images_path=os.path.join(base_path,"Episode_in_Generation","images")

    os.makedirs(images_path,exist_ok=True)

    images_prompt_path=os.path.join(base_path,"Episode_in_Generation","prompt_path")

    os.makedirs(images_prompt_path,exist_ok=True)

    images_encoded_path=os.path.join(base_path,"Episode_in_Generation","Image_Encoded")

    os.makedirs(images_encoded_path,exist_ok=True)

    chapter_segments_path=os.path.join(base_path,"Episode_in_Generation","chapter_segments")

    os.makedirs(chapter_segments_path,exist_ok=True)

    voiceover_path=os.path.join(base_path,"Episode_in_Generation","voiceover")

    os.makedirs(voiceover_path,exist_ok=True)

    subtitles_path=os.path.join(base_path,"Episode_in_Generation","subtitles")

    os.makedirs(subtitles_path,exist_ok=True)

    TEMP_FOLDER = os.path.join(base_path,"Episode_in_Generation","temp_clips")

    os.makedirs(TEMP_FOLDER,exist_ok=True)

    FINAL_OUTPUT = os.path.join(TEMP_FOLDER,"final_video.mp4")

    Full_Episode_video_Output = os.path.join(base_path,"Episode_in_Generation","Full_Episode_video_Output")

    os.makedirs(Full_Episode_video_Output,exist_ok=True)

    podcast_feed_file = os.path.join(r"C:\Social\Podcast","podcast_feed_file")

    os.makedirs(podcast_feed_file,exist_ok=True)

    Youtube_Episodes = os.path.join(base_path,"Episode_in_Generation","Youtube_Episodes")

    os.makedirs(Youtube_Episodes,exist_ok=True)

    Thumbnails = os.path.join(base_path,"Episode_in_Generation","Thumbnails")

    os.makedirs(Thumbnails,exist_ok=True)

    Thumbnails_image = os.path.join(base_path,"Episode_in_Generation","Thumbnails_image")

    os.makedirs(Thumbnails_image,exist_ok=True)

    Youtube_Episodes_shorts = os.path.join(base_path,"Episode_in_Generation","Youtube_Episodes_shorts")

    os.makedirs(Youtube_Episodes_shorts,exist_ok=True)

    Youtube_Episodes_shorts_audio = os.path.join(base_path,"Episode_in_Generation","Youtube_Episodes_shorts_audio")

    os.makedirs(Youtube_Episodes_shorts_audio,exist_ok=True)

    Youtube_Episodes_Uploaded = os.path.join(base_path,"Episode_in_Generation","Uploaded_Path")

    os.makedirs(Youtube_Episodes_Uploaded,exist_ok=True)

    Audio_Episodes = os.path.join(base_path,"Episode_in_Generation", "Audio_Episodes")


    os.makedirs(Audio_Episodes,exist_ok=True)

    split_output_audio_folder = os.path.join(base_path,"Episode_in_Generation", "Sub_audio_segments")
    split_output_video_folder = os.path.join(base_path,"Episode_in_Generation", "Sub_video_segments")
    os.makedirs(split_output_audio_folder, exist_ok=True)
    os.makedirs(split_output_video_folder, exist_ok=True)

    print("*"*50)

    
    return None 


    podcast_feed_file = os.path.join(r"C:\Social\Podcast","podcast_feed_file")

    os.makedirs(podcast_feed_file,exist_ok=True)


    script_path = os.path.join(base_path,"chunk_text",script_files[i])
    zip_name = script_files[i].split(".")[0]
    print("*"*50)
    print(f"Creating for: ",script_files[i])
    print("*"*50)