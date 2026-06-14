import os
import json
import cv2
import numpy as np
import random
import math

with open("config.json") as f:
    config_data = json.load(f)

TARGET_SIZE = config_data.get("target_size", [1920, 1080])
FPS = config_data.get("fps", 30)

def main_pipeline(images_path, images_encoded_path,concat_list_path, TEMP_FOLDER):

    os.makedirs(TEMP_FOLDER, exist_ok=True)
    #images = sorted(os.listdir(images_path))
    #images = [os.path.join(images_path, i) for i in images]

    images = sorted(
    os.path.join(images_path, f)
    for f in os.listdir(images_path)
        if f.lower().endswith(".png") and
        os.path.isfile(os.path.join(images_path, f))
        )
    with open(os.path.join(images_encoded_path, "frames.json"), 'r', encoding='utf-8') as f:
        duration_lst = json.load(f)

    clips = []
    
    main_effects = [
        ken_burns_three_phase_generator,
        color_pulse_three_phase_generator,
        #animated_vhs_three_phase_generator,
        ink_drop_three_phase_generator
        #pixelation_three_phase_generator
    ]
    
    transitions = [
        vertical_loop_transition,
        hue_shift_transition,
        glitch_transition,
        horizontal_loop_transition,
        cinematic_bars_transition
    ]

    last_main_func = None
    last_transition_func = None

    for i, img_path in enumerate(images):
        img = cv2.imread(img_path)
        if img is None:
            continue
            
        # Resize the base image once
        img = resize_frame(img)
        h, w, _ = img.shape
        fps = 30 # Assuming a constant FPS


        # --- Main Effect Generation ---
        print("*"*50)
        print(img_path)
        print("*"*50)
        print("*"*50)
        os.path.basename(img_path)
        print("*"*50)

        filename = os.path.basename(img_path)

        if filename not in duration_lst:
            #raise ValueError
            print(f"No duration found for image: {filename}")
            duration_chosen = 5
        else:
            duration_chosen = min(100, int(duration_lst.get(os.path.basename(img_path))))
        
        main_func = random.choice(main_effects)
        while main_func == last_main_func:


            main_func = random.choice(main_effects)

        last_main_func = main_func
        print("###############################################################################")
        print(main_func)
        print("###############################################################################")
        temp_video_path = os.path.join(TEMP_FOLDER, f"main_clip_{i:02}.mp4")
        
        frames_generator = main_func(img, duration=duration_chosen, fps=fps)
        write_video_from_generator(frames_generator, temp_video_path, fps, (w, h))
        clips.append(temp_video_path)
        
        # --- Transition Effect Generation ---
        if i < len(images) - 1:
            next_img_path = images[i+1]
            next_img = cv2.imread(next_img_path)
            if next_img is None:
                continue
            next_img = resize_frame(next_img)
            
            transition_func = random.choice(transitions)
            while transition_func == last_transition_func:

                transition_func = random.choice(transitions)

            last_transition_func = transition_func
            print("###############################################################################")
            print(transition_func)
            print("###############################################################################")
            transition_frames = transition_func(img, next_img, duration=4, fps=fps)
            
            transition_video_path = os.path.join(TEMP_FOLDER, f"transition_clip_{i:02}.mp4")
            
            # The transition functions still return lists, so write them as before
            write_video_from_generator(transition_frames, transition_video_path, fps, (w, h))
            clips.append(transition_video_path)

    # --- Rest of your pipeline (FFmpeg concatenation, audio, subtitles) ---
    #This part remains the same. The 'clips' list is now in the correct order.
    #concat_list_path = os.path.join(base_path,"Episode_in_Generation", "concat.txt")
    with open(concat_list_path, "w") as f:
        for clip in clips:
            f.write(f"file '{os.path.abspath(clip)}'\n")

    return None
        
def resize_frame(frame, size=TARGET_SIZE):
    return cv2.resize(frame, size, interpolation=cv2.INTER_LINEAR)

def write_video(frames, path, size=TARGET_SIZE, fps=FPS):
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(path, fourcc, fps, size)
    for f in frames:
        out.write(f)
    out.release()


def write_video_from_generator(frames_generator, output_path, fps, size):
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, size)
    
    for frame in frames_generator:
        out.write(frame)
        
    out.release()

def cinematic_bars_transition(img1, img2, duration, fps=30, end_height_ratio=0.5):
    """
    Creates a cinematic black bar transition between two images.
    The bars close over the first image and then open to reveal the second.

    Args:
        img1 (numpy.ndarray): The starting image.
        img2 (numpy.ndarray): The ending image.
        duration (float): The total duration of the transition in seconds.
        fps (int): The frames per second.
        end_height_ratio (float): The maximum height of the bars as a ratio of the image height.
    
    Returns:
        list: A list of frames for the transition.
    """
    frames = []
    total_frames = int(duration * fps)
    h, w, _ = img1.shape
    
    # Resize img2 to match img1's dimensions for a smooth transition
    img2 = cv2.resize(img2, (w, h))

    # Halve the duration for the closing and opening phases
    half_frames = total_frames // 2
    max_bar_height = int(h * end_height_ratio / 2)
    
    # Phase 1: Bars close over the first image
    for i in range(half_frames):
        # Time value for the first half of the animation
        t = i / (half_frames - 1)
        bar_height = int(max_bar_height * t)
        
        current_frame = img1.copy()
        
        cv2.rectangle(current_frame, (0, 0), (w, bar_height), (0, 0, 0), -1)
        cv2.rectangle(current_frame, (0, h - bar_height), (w, h), (0, 0, 0), -1)
        
        frames.append(current_frame)
    
    # Phase 2: Bars open to reveal the second image
    for i in range(half_frames):
        # Time value for the second half of the animation
        t = i / (half_frames - 1)
        bar_height = int(max_bar_height * (1 - t))
        
        current_frame = img2.copy()
        
        cv2.rectangle(current_frame, (0, 0), (w, bar_height), (0, 0, 0), -1)
        cv2.rectangle(current_frame, (0, h - bar_height), (w, h), (0, 0, 0), -1)
        
        frames.append(current_frame)
    
    return frames

def cinematic_bars(image, duration, fps, start_height=0, end_height=100):
    image = resize_frame(image)
    frames = []
    total_frames = int(duration * fps)
    h, w, _ = image.shape
    
    for i in range(total_frames):
        current_frame = image.copy()
        
        # Animate the height of the bars
        t = i / (total_frames - 1)
        bar_height = int(start_height + (end_height - start_height) * t)
        
        # Top bar
        cv2.rectangle(current_frame, (0, 0), (w, bar_height), (0, 0, 0), -1)
        # Bottom bar
        cv2.rectangle(current_frame, (0, h - bar_height), (w, h), (0, 0, 0), -1)
        
        frames.append(current_frame)
    
    return frames




def ink_drop_three_phase_generator(image, duration, fps):
    """
    Generates a three-phase ink drop effect: build, sustain, and dissolve.
    """
    total_frames = int(duration * fps)
    h, w, _ = image.shape
    center = (w // 2, h // 2)

    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray_image = cv2.cvtColor(gray_image, cv2.COLOR_GRAY2BGR)
    
    # Define the phases
    phase1_frames = int(total_frames * 0.3)
    phase2_frames = int(total_frames * 0.4)
    phase3_frames = total_frames - phase1_frames - phase2_frames
    
    max_radius = int(max(w, h) * 0.7)

    # --- Phase 1: Build the effect (Expand) ---
    for i in range(phase1_frames):
        t = i / (phase1_frames - 1)
        eased_t = t**2
        radius = int(max_radius * eased_t)
        
        mask = np.zeros_like(image, dtype=np.uint8)
        cv2.circle(mask, center, radius, (255, 255, 255), -1)
        
        alpha = mask.astype(np.float32) / 255.0
        frame = (image * alpha + gray_image * (1 - alpha)).astype(np.uint8)
        
        yield frame

    # --- Phase 2: Sustain the effect (Hold) ---
    for i in range(phase2_frames):
        # Image is fully revealed
        yield image

    # --- Phase 3: Dissolve the effect (Contract) ---
    for i in range(phase3_frames):
        t = i / (phase3_frames - 1)
        eased_t = 1 - t**2
        radius = int(max_radius * eased_t)
        
        mask = np.zeros_like(image, dtype=np.uint8)
        cv2.circle(mask, center, radius, (255, 255, 255), -1)
        
        alpha = mask.astype(np.float32) / 255.0
        frame = (image * alpha + gray_image * (1 - alpha)).astype(np.uint8)
        
        yield frame


def vertical_loop_transition(img1, img2, duration=1.0, fps=30):
    """
    Vertical loop-style transition between two images.
    """
    frames = []
    h, w, _ = img1.shape
    frame_count = int(duration * fps)

    # Resize both to the same size
    img2 = cv2.resize(img2, (w, h))

    for i in range(frame_count):
        # Compute alpha from 0 → 1 gradually
        alpha = i / frame_count

        # Compute vertical shift
        offset = int(alpha * h)

        # Wrap-around slices
        loop_img_v1 = np.vstack([img1[offset:], img1[:offset]])
        loop_img_v2 = np.vstack([img2[offset:], img2[:offset]])

        # Blend
        frame = cv2.addWeighted(loop_img_v1, 1 - alpha, loop_img_v2, alpha, 0)
        frames.append(frame)

    return frames

def hue_shift(image, shift_value: int):
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    hsv[..., 0] = ((hsv[..., 0].astype(np.int16) + shift_value) % 180).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)

def hue_shift_transition(img1, img2, shift_value=30, duration=3, fps=30):
    """
    Transition from img1 → img2 using hue shift effect.
    """
    frames = []
    h, w, _ = img1.shape
    img2 = cv2.resize(img2, (w, h))  # Ensure same size
    frame_count = int(duration * fps)

    for i in range(frame_count):
        alpha = i / frame_count  

        # Apply progressive hue shift on img1
        shifted_img1 = hue_shift(img1, int(alpha * shift_value))

        # Just in case resizing again to be safe
        shifted_img1 = cv2.resize(shifted_img1, (w, h))

        # Blend
        frame = cv2.addWeighted(shifted_img1, 1 - alpha, img2, alpha, 0)
        frames.append(frame)

    return frames

def horizontal_loop_transition(img1, img2, duration=1.0, fps=30):
    """
    Horizontal loop-style transition between two images.
    Both images should be numpy arrays (H, W, C).
    """
    frames = []
    h, w, _ = img1.shape
    frame_count = int(duration * fps)

    # Resize both to same size
    img2 = cv2.resize(img2, (w, h))

    for i in range(frame_count):
        # alpha from 0 → 1
        alpha = i / frame_count

        # Horizontal shift
        offset = int(alpha * w)

        # Wrap img1 horizontally
        loop_img_h1 = np.hstack([img1[:, offset:], img1[:, :offset]])
        # Wrap img2 horizontally
        loop_img_h2 = np.hstack([img2[:, offset:], img2[:, :offset]])

        # Blend with alpha
        frame = cv2.addWeighted(loop_img_h1, 1 - alpha, loop_img_h2, alpha, 0)
        frames.append(frame)

    return frames

def imageColor(image, fade_frames=90, hold_frames=30, lower_color=None, upper_color=None):
    """
    Highlights a color-based segmented object in an image with animation frames.
    """
    # First, resize the input image to the target size to ensure consistency
    image = resize_frame(image)

    # The rest of the logic remains the same
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    
    if lower_color is None or upper_color is None:
        lower_red1 = np.array([0, 70, 50])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([170, 70, 50])
        upper_red2 = np.array([180, 255, 255])
        
        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        mask = cv2.bitwise_or(mask1, mask2)
    else:
        mask = cv2.inRange(hsv, lower_color, upper_color)
        
    mask = cv2.GaussianBlur(mask, (15, 15), 0)
    
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray_bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    
    frames = []
    
    # Create fade-in animation frames
    for alpha in np.linspace(0, 1, fade_frames):
        mask_float = (mask / 255.0) * alpha
        mask_float = cv2.merge([mask_float] * 3)
        frame = (image * mask_float + gray_bgr * (1 - mask_float)).astype(np.uint8)
        frames.append(frame)
    
    # Hold final colored object
    final_mask = cv2.merge([(mask / 255.0)] * 3)
    for _ in range(hold_frames):
        frame = (image * final_mask + gray_bgr * (1 - final_mask)).astype(np.uint8)
        frames.append(frame)
        
    return frames


def ken_burns_focal_point(image, duration, fps, zoom_scale=1.75):
    """
    Creates a Ken Burns effect with a zoom and pan to a random focal point,
    restricted to the upper or central part of the image.

    Args:
        image (numpy.ndarray): The input image.
        duration (float): The total duration of the effect in seconds.
        fps (int): The frames per second.
        zoom_scale (float): The maximum zoom level to reach.

    Returns:
        list: A list of frames for the effect.
    """
    image = resize_frame(image)
    frames = []
    total_frames = int(duration * fps)
    h, w, _ = image.shape

    # 1. Define random start and end points for the pan
    # Start point remains the center
    start_point = (0.5, 0.5)
    
    # Restrict the random focal point to a specific region
    # X-coordinate: A reasonable margin from the edges
    # Y-coordinate: A restricted range for the upper/central part
    end_point_x = random.uniform(0.2, 0.8)
    end_point_y = random.uniform(0.2, 0.6)  # Restrict to the upper 40% of the image

    end_point = (end_point_x, end_point_y)

    # 2. Define random start and end zoom scales
    start_scale = 1.0
    end_scale = zoom_scale

    for i in range(total_frames):
        # Calculate interpolation factor
        t = i / (total_frames - 1)

        # 3. Animate the zoom scale
        current_scale = start_scale + (end_scale - start_scale) * t
        
        # 4. Animate the pan (center of the zoomed-in view)
        current_pan_x = start_point[0] + (end_point[0] - start_point[0]) * t
        current_pan_y = start_point[1] + (end_point[1] - start_point[1]) * t

        # Calculate the size of the zoomed image
        new_w = int(w * current_scale)
        new_h = int(h * current_scale)
        
        # Resize the image
        zoomed_image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

        # Calculate the cropping coordinates for the pan
        crop_x = int(current_pan_x * new_w) - w // 2
        crop_y = int(current_pan_y * new_h) - h // 2

        # Ensure the crop coordinates are within bounds
        crop_x = np.clip(crop_x, 0, new_w - w)
        crop_y = np.clip(crop_y, 0, new_h - h)

        # Crop the zoomed image
        cropped_frame = zoomed_image[crop_y:crop_y + h, crop_x:crop_x + w]
        
        frames.append(cropped_frame)

    return frames

def ken_burns_three_phase_generator(image, duration, fps, zoom_scale=1.25):
    """
    Generates a three-phase Ken Burns effect: zoom in, pan, and zoom out.
    """
    image = resize_frame(image)
    total_frames = int(duration * fps)
    h, w, _ = image.shape

    # Define the three phases based on the duration
    phase_frames = total_frames // 3
    
    # 1. Define pan points
    start_point = (0.5, 0.5)
    end_point_x = random.uniform(0.2, 0.8)
    end_point_y = random.uniform(0.2, 0.6)
    end_point = (end_point_x, end_point_y)
    
    # --- Phase 1: Build the effect (Zoom In) ---
    for i in range(phase_frames):
        t = i / (phase_frames - 1)
        current_scale = 1.0 + (zoom_scale - 1.0) * t
        
        new_w, new_h = int(w * current_scale), int(h * current_scale)
        zoomed_image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        
        crop_x = int(start_point[0] * new_w) - w // 2
        crop_y = int(start_point[1] * new_h) - h // 2
        
        cropped_frame = zoomed_image[crop_y:crop_y + h, crop_x:crop_x + w]
        yield cropped_frame
        
    # --- Phase 2: Pan ---
    for i in range(phase_frames):
        t = i / (phase_frames - 1)
        
        current_pan_x = start_point[0] + (end_point[0] - start_point[0]) * t
        current_pan_y = start_point[1] + (end_point[1] - start_point[1]) * t
        
        new_w, new_h = int(w * zoom_scale), int(h * zoom_scale)
        zoomed_image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        
        crop_x = int(current_pan_x * new_w) - w // 2
        crop_y = int(current_pan_y * new_h) - h // 2
        
        cropped_frame = zoomed_image[crop_y:crop_y + h, crop_x:crop_x + w]
        yield cropped_frame

    # --- Phase 3: Reverse the effect (Zoom Out and Pan Back) ---
    for i in range(total_frames - 2 * phase_frames): # Account for potential rounding
        t = i / (total_frames - 2 * phase_frames - 1)
        
        current_scale = zoom_scale + (1.0 - zoom_scale) * t
        current_pan_x = end_point[0] + (start_point[0] - end_point[0]) * t
        current_pan_y = end_point[1] + (start_point[1] - end_point[1]) * t

        new_w, new_h = int(w * current_scale), int(h * current_scale)
        zoomed_image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

        crop_x = int(current_pan_x * new_w) - w // 2
        crop_y = int(current_pan_y * new_h) - h // 2
        
        cropped_frame = zoomed_image[crop_y:crop_y + h, crop_x:crop_x + w]
        yield cropped_frame


def color_pulse_three_phase_generator(image, duration, fps, max_pulse_strength=0.2):
    """
    Generates a three-phase color pulse effect: build, sustain, and reverse.
    """
    total_frames = int(duration * fps)
    
    # Define the phases
    phase1_frames = int(total_frames * 0.3)
    phase2_frames = int(total_frames * 0.4)
    phase3_frames = total_frames - phase1_frames - phase2_frames
    
    # --- Phase 1: Build the pulse ---
    for i in range(phase1_frames):
        t = i / (phase1_frames - 1)
        pulse_strength = max_pulse_strength * t
        
        b, g, r = cv2.split(image)
        b_pulse = np.clip(b + b * pulse_strength, 0, 255).astype(np.uint8)
        g_pulse = np.clip(g + g * pulse_strength, 0, 255).astype(np.uint8)
        r_pulse = np.clip(r + r * pulse_strength, 0, 255).astype(np.uint8)
        
        frame = cv2.merge([b_pulse, g_pulse, r_pulse])
        yield frame

    # --- Phase 2: Sustain the pulse ---
    for i in range(phase2_frames):
        pulse_strength = max_pulse_strength
        
        b, g, r = cv2.split(image)
        b_pulse = np.clip(b + b * pulse_strength, 0, 255).astype(np.uint8)
        g_pulse = np.clip(g + g * pulse_strength, 0, 255).astype(np.uint8)
        r_pulse = np.clip(r + r * pulse_strength, 0, 255).astype(np.uint8)
        
        frame = cv2.merge([b_pulse, g_pulse, r_pulse])
        yield frame

    # --- Phase 3: Reverse the pulse ---
    for i in range(phase3_frames):
        t = i / (phase3_frames - 1)
        pulse_strength = max_pulse_strength * (1 - t)
        
        b, g, r = cv2.split(image)
        b_pulse = np.clip(b + b * pulse_strength, 0, 255).astype(np.uint8)
        g_pulse = np.clip(g + g * pulse_strength, 0, 255).astype(np.uint8)
        r_pulse = np.clip(r + r * pulse_strength, 0, 255).astype(np.uint8)
        
        frame = cv2.merge([b_pulse, g_pulse, r_pulse])
        yield frame


def animated_vhs_three_phase_generator(image, duration, fps, max_glitch_prob=0.1, max_grain_intensity=15):
    """
    Generates a three-phase animated VHS effect with a build, sustain, and clear phase.
    """
    total_frames = int(duration * fps)
    h, w, _ = image.shape
    
    # Define the phases (using a 30/40/30 split as a good default)
    phase1_frames = int(total_frames * 0.3)
    phase2_frames = int(total_frames * 0.4)
    phase3_frames = total_frames - phase1_frames - phase2_frames
    
    # --- Phase 1: Build the effect ---
    for i in range(phase1_frames):
        t = i / (phase1_frames - 1)
        glitch_prob = max_glitch_prob * t
        grain_intensity = max_grain_intensity * t
        
        current_frame = image.copy()
        
        # 1. Add film grain
        noise = np.random.normal(0, grain_intensity, current_frame.shape).astype('int')
        current_frame = np.clip(current_frame + noise, 0, 255).astype(np.uint8)

        # 2. Add animated scanlines
        scanline_alpha = 0.05 * math.sin(i * 0.5) + 0.1
        current_frame[::4, :] = current_frame[::4, :] * (1 - scanline_alpha)

        # 3. Random signal glitch
        if random.random() < glitch_prob:
            shift_amount = random.randint(-40, 40)
            start_row = random.randint(0, h - 50)
            end_row = start_row + random.randint(10, 50)
            if start_row < end_row < h:
                current_frame[start_row:end_row, :] = np.roll(current_frame[start_row:end_row, :], shift_amount, axis=1)

        # 4. Chromatic Aberration
        b, g, r = cv2.split(current_frame)
        b_shifted = np.roll(b, random.randint(-2, 2), axis=1)
        r_shifted = np.roll(r, random.randint(-2, 2), axis=1)
        vhs_frame = cv2.merge([b_shifted, g, r_shifted])
        
        yield vhs_frame

    # --- Phase 2: Sustain the effect ---
    for i in range(phase2_frames):
        # Keep the effect constant at maximum intensity
        glitch_prob = max_glitch_prob
        grain_intensity = max_grain_intensity

        current_frame = image.copy()
        noise = np.random.normal(0, grain_intensity, current_frame.shape).astype('int')
        current_frame = np.clip(current_frame + noise, 0, 255).astype(np.uint8)
        scanline_alpha = 0.05 * math.sin(i * 0.5) + 0.1
        current_frame[::4, :] = current_frame[::4, :] * (1 - scanline_alpha)
        if random.random() < glitch_prob:
            shift_amount = random.randint(-40, 40)
            start_row = random.randint(0, h - 50)
            end_row = start_row + random.randint(10, 50)
            if start_row < end_row < h:
                current_frame[start_row:end_row, :] = np.roll(current_frame[start_row:end_row, :], shift_amount, axis=1)
        b, g, r = cv2.split(current_frame)
        b_shifted = np.roll(b, random.randint(-2, 2), axis=1)
        r_shifted = np.roll(r, random.randint(-2, 2), axis=1)
        vhs_frame = cv2.merge([b_shifted, g, r_shifted])
        
        yield vhs_frame

    # --- Phase 3: Clear the effect ---
    for i in range(phase3_frames):
        t = i / (phase3_frames - 1)
        glitch_prob = max_glitch_prob * (1 - t)
        grain_intensity = max_grain_intensity * (1 - t)
        
        current_frame = image.copy()
        
        noise = np.random.normal(0, grain_intensity, current_frame.shape).astype('int')
        current_frame = np.clip(current_frame + noise, 0, 255).astype(np.uint8)
        scanline_alpha = 0.05 * math.sin(i * 0.5) + 0.1
        current_frame[::4, :] = current_frame[::4, :] * (1 - scanline_alpha)
        if random.random() < glitch_prob:
            shift_amount = random.randint(-40, 40)
            start_row = random.randint(0, h - 50)
            end_row = start_row + random.randint(10, 50)
            if start_row < end_row < h:
                current_frame[start_row:end_row, :] = np.roll(current_frame[start_row:end_row, :], shift_amount, axis=1)
        b, g, r = cv2.split(current_frame)
        b_shifted = np.roll(b, random.randint(-2, 2), axis=1)
        r_shifted = np.roll(r, random.randint(-2, 2), axis=1)
        vhs_frame = cv2.merge([b_shifted, g, r_shifted])
        
        yield vhs_frame



def pixelation_three_phase_generator(image, duration, fps):
    """
    Generates a three-phase pixelation effect: build, sustain, and clear.
    """
    total_frames = int(duration * fps)
    h, w, _ = image.shape
    
    # Define the phases
    phase1_frames = int(total_frames * 0.3)
    phase2_frames = int(total_frames * 0.4)
    phase3_frames = total_frames - phase1_frames - phase2_frames
    
    # --- Phase 1: Build the effect (increase pixelation) ---
    for i in range(phase1_frames):
        t = i / (phase1_frames - 1)
        block_size = int(20 * t) + 1  # Animate block size from 1 to 21
        
        downscaled = cv2.resize(image, (w // block_size, h // block_size), interpolation=cv2.INTER_LINEAR)
        pixelated = cv2.resize(downscaled, (w, h), interpolation=cv2.INTER_NEAREST)
        
        yield pixelated
        
    # --- Phase 2: Sustain the effect (max pixelation) ---
    for i in range(phase2_frames):
        block_size = 21 # Sustain at a high block size
        
        downscaled = cv2.resize(image, (w // block_size, h // block_size), interpolation=cv2.INTER_LINEAR)
        pixelated = cv2.resize(downscaled, (w, h), interpolation=cv2.INTER_NEAREST)
        
        yield pixelated

    # --- Phase 3: Clear the effect (decrease pixelation) ---
    for i in range(phase3_frames):
        t = i / (phase3_frames - 1)
        block_size = int(21 * (1 - t)) + 1 # Animate block size from 21 back to 1
        
        downscaled = cv2.resize(image, (w // block_size, h // block_size), interpolation=cv2.INTER_LINEAR)
        pixelated = cv2.resize(downscaled, (w, h), interpolation=cv2.INTER_NEAREST)
        
        yield pixelated



def fade_in_out(image, duration, fade_duration, fps=FPS):
    total_frames = int(duration * fps)
    fade_frames = int(fade_duration * fps)
    frames = []

    # Fade in
    for i in range(fade_frames):
        alpha = i / fade_frames
        frame = cv2.addWeighted(image, alpha, np.zeros_like(image), 1 - alpha, 0)
        frames.append(resize_frame(frame))

    # Hold
    for _ in range(total_frames - 2 * fade_frames):
        frames.append(resize_frame(image))

    # Fade out
    for i in range(fade_frames):
        alpha = 1 - (i / fade_frames)
        frame = cv2.addWeighted(image, alpha, np.zeros_like(image), 1 - alpha, 0)
        frames.append(resize_frame(frame))

    return frames

def cinematic_zoom_opencv(image, duration,fps=FPS, zoom_scale=2):
    frames = []
    total_frames = int(duration * fps)
    h, w = image.shape[:2]

    for i in range(total_frames):
        scale = zoom_scale - (zoom_scale - 1.0) * (i / (total_frames - 1))
        new_w, new_h = int(w * scale), int(h * scale)
        zoomed = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        x_start = (new_w - w) // 2
        y_start = (new_h - h) // 2
        cropped = zoomed[y_start:y_start + h, x_start:x_start + w]
        frames.append(resize_frame(cropped))
    return frames

def glitch_transition(image, next_image, duration=1, fps=30):
    """
    Creates a glitch-like transition between two images.
    """
    frame_count = duration * fps
    frames = []

    # Ensure both images are same size
    next_image = cv2.resize(next_image, (image.shape[1], image.shape[0]))

    for i in range(frame_count):
        alpha = i / frame_count  # fade ratio
        wave_frame = image.copy()

        # Horizontal wave/glitch effect
        for y in range(0, image.shape[0], 5):
            shift_x = int(10 * math.sin(2 * math.pi * (y / 50) + i / 5))
            wave_frame[y:y+5] = np.roll(wave_frame[y:y+5], shift_x, axis=1)

        # Blend with next image (fade + glitch)
        blended = cv2.addWeighted(wave_frame, 1 - alpha, next_image, alpha, 0)
        frames.append(blended)

    return frames