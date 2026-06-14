def split_into_episodes_robust(text, min_chars, max_chars):
    """
    Intelligently split text ensuring NO content is lost, 
    safely handling oversized paragraphs.
    """
    # Step 1: Pre-split by paragraphs, but break down oversized paragraphs by single newlines
    raw_chunks = text.split('\n\n')
    paragraphs = []
    
    for chunk in raw_chunks:
        if len(chunk) <= max_chars:
            paragraphs.append(chunk)
        else:
            # If a double-newline block is too big, break it down by single lines
            sub_chunks = [line.strip() for line in chunk.split('\n') if line.strip()]
            for sub_chunk in sub_chunks:
                # If a single line is STILL too big, force-split it by character limit
                if len(sub_chunk) > max_chars:
                    print(f"⚠️ Warning: Force-splitting ultra-long line ({len(sub_chunk)} chars)")
                    for i in range(0, len(sub_chunk), max_chars):
                        paragraphs.append(sub_chunk[i:i+max_chars])
                else:
                    paragraphs.append(sub_chunk)

    raw_episodes = []
    current_episode = ""
    
    # First pass: bundle chunks into target size
    for para in paragraphs:
        # Check if adding this paragraph exceeds the max limit
        if len(current_episode) + len(para) + 2 <= max_chars:
            current_episode += (para + "\n\n")
        else:
            if current_episode.strip():
                raw_episodes.append(current_episode.strip())
            current_episode = para + "\n\n"
            
    if current_episode.strip():
        raw_episodes.append(current_episode.strip())
    
    # Second pass: Merge under-filled chunks, but strictly respect max limits
    final_episodes = []
    
    for i, episode in enumerate(raw_episodes):
        episode_len = len(episode)

        if episode_len < min_chars:
            # Check if we can merge with the previous episode without violating max_chars
            if final_episodes and (len(final_episodes[-1]) + len(episode) + 2 <= max_chars):
                print(f"   → Merging episode {i+1} ({episode_len} chars) with previous episode")
                final_episodes[-1] += "\n\n" + episode
            else:
                # If it's the first episode or previous episode is full, keep it independent
                final_episodes.append(episode)
        else:
            final_episodes.append(episode)
            
    return final_episodes