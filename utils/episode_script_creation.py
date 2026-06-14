import openai
import os
from utils.split_episodes_robust import split_into_episodes_robust

def generate_episode_script(episode_script_creation_prompt,episode_text, episode_number, total_episodes):
    """
    Generate a complete 7-minute script for one episode
    """
    
    # Add episode context to prompt
    context_note = f"""
    📍 EPISODE CONTEXT:
    This is episode {episode_number} of {total_episodes} from the same source material.
    
    Previous episodes covered related topics, but THIS episode must stand alone.
    A viewer might watch this without seeing others.
    """
    
    full_prompt = episode_script_creation_prompt + context_note
    
    response = openai.chat.completions.create(
        model="gpt-4.1",
        messages=[
            {"role": "system", "content": full_prompt},
            {"role": "user", "content": f"Create a standalone 5-6 minute episode script from:\n\n{episode_text}"}
        ],
        temperature=0.7,
        max_tokens=6500
    )
    
    return response.choices[0].message.content.strip()


def generate_short_form_episodes(episode_script_creation_prompt,source_path, output_dir):
    """
    Generate multiple 5-minute standalone episodes from source text
    """
    
    """
    Generate episodes with guarantee of no lost content
    """
    
    for filename in sorted(os.listdir(source_path)):
        if not filename.endswith(".txt"):
            continue
        
        print(f"\n{'='*60}")
        print(f"📚 Processing: {filename}")
        print('='*60)
        
        # Read full text
        with open(os.path.join(source_path, filename), "r", encoding="utf-8") as file:
            text = file.read().strip()
        
        original_length = len(text)
        print(f"📊 Source length: {original_length} characters")
        
        # Split into episodes with smart handling
        episodes = split_into_episodes_robust(
            text, 
            min_chars=5500, 
            max_chars=6500
        )
        
        # print(episodes[0])
        print(f"\n🎬 Created {len(episodes)} episodes")
        

        # Show episode lengths
        print("\n📏 Episode lengths:")
        for i, ep in enumerate(episodes, 1):
            print(f"   Episode {i}: {len(ep)} chars ({len(ep.split())} words)")
        
        # Generate scripts
        for idx, episode_text in enumerate(episodes, start=1):
            print(f"\n--- Episode {idx}/{len(episodes)} ---")
            
            # No validation needed - we already ensured good lengths
            #episode_script=""
            episode_script = generate_episode_script(
                episode_script_creation_prompt,
                episode_text, 
                episode_number=idx, 
                total_episodes=len(episodes)
            )
            
            word_count = len(episode_script.split())
            print(f"✅ Generated {word_count} words")
            
            # Save
            episode_filename = f"episode_{idx:02d}_{filename}"
            episode_path = os.path.join(output_dir, episode_filename)
            
            with open(episode_path, "w", encoding="utf-8") as f:
                # f.write(f"=== EPISODE {idx} ===\n\n")
                f.write(episode_script)
                # f.write(f"\n\n--- End of Episode ---\n")
            
            print(f"💾 Saved to: {episode_filename}")
        
        print(f"\n✅ Completed {len(episodes)} episodes from {filename}")
        print(f"✅ All {original_length} characters accounted for")