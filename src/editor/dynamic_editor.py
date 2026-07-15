import random
import numpy as np
from PIL import Image

class DynamicEditor:
    def __init__(self, zoom_factor=1.15, max_transitions=3):
        self.zoom_factor = zoom_factor
        self.max_transitions = max_transitions

    def _progressive_zoom(self, clip, factor: float):
        w, h = clip.size
        ramp_duration = min(0.3, clip.duration * 0.5)

        def make_frame(get_frame, t):
            progress = min(t / ramp_duration, 1.0) if ramp_duration > 0 else 1.0
            scale = 1.0 + (factor - 1.0) * progress
            new_w = int(w * scale)
            new_h = int(h * scale)
            frame = get_frame(t)
            if frame.dtype != np.uint8:
                frame = np.clip(frame, 0, 255).astype(np.uint8)
            img = Image.fromarray(frame).resize((new_w, new_h), Image.NEAREST)
            arr = np.array(img)
            x0 = (new_w - w) // 2
            y0 = (new_h - h) // 2
            return arr[y0:y0+h, x0:x0+w]

        return clip.transform(make_frame)

    def _horizontal_motion_blur(self, frame: np.ndarray, shift_px: int, samples: int = 4) -> np.ndarray:
        if shift_px == 0:
            return frame
        
        H, W, C = frame.shape
        result = np.zeros((H, W, C), dtype=np.float64)
        
        for i in range(samples):
            s = int(shift_px * i / (samples - 1))
            if s == 0:
                result += frame.astype(np.float64)
            elif s > 0:
                padded = np.pad(frame, ((0,0),(s,0),(0,0)), mode='edge')
                result += padded[:, :W, :].astype(np.float64)
            else:
                abs_s = -s
                padded = np.pad(frame, ((0,0),(0,abs_s),(0,0)), mode='edge')
                result += padded[:, abs_s:, :].astype(np.float64)
        
        return (result / samples).astype(np.uint8)

    def _whip_pan(self, clip_a, clip_b, duration: float = 0.25):
        MAX_SHIFT = 180
        transition_start_a = max(0.0, clip_a.duration - duration)
        
        def make_frame_a(get_frame, t):
            frame = get_frame(t)
            if frame.dtype != np.uint8:
                frame = np.clip(frame, 0, 255).astype(np.uint8)
            if t < transition_start_a:
                return frame
            progress = (t - transition_start_a) / duration
            shift = -int(MAX_SHIFT * progress)
            return self._horizontal_motion_blur(frame, shift, samples=4)
        
        new_clip_a = clip_a.transform(make_frame_a)
        
        def make_frame_b(get_frame, t):
            frame = get_frame(t)
            if frame.dtype != np.uint8:
                frame = np.clip(frame, 0, 255).astype(np.uint8)
            if t >= duration:
                return frame
            progress = t / duration
            shift = -int(MAX_SHIFT * (1.0 - progress))
            return self._horizontal_motion_blur(frame, shift, samples=4)
        
        new_clip_b = clip_b.transform(make_frame_b)
        
        return new_clip_a, new_clip_b

    def _smash_cut(self, clip_a, clip_b, duration: float = 0.10):
        W, H = clip_a.size
        trans_start_a = max(0.0, clip_a.duration - duration)
        
        def make_frame_a(get_frame, t):
            frame = get_frame(t)
            if frame.dtype != np.uint8:
                frame = np.clip(frame, 0, 255).astype(np.uint8)
            if t < trans_start_a:
                return frame
            progress = (t - trans_start_a) / duration
            scale = 1.0 + 0.6 * progress
            nW, nH = int(W * scale), int(H * scale)
            img = Image.fromarray(frame).resize((nW, nH), Image.BILINEAR)
            arr = np.array(img)
            x0, y0 = (nW - W) // 2, (nH - H) // 2
            return arr[y0:y0+H, x0:x0+W]
        
        def make_frame_b(get_frame, t):
            frame = get_frame(t)
            if frame.dtype != np.uint8:
                frame = np.clip(frame, 0, 255).astype(np.uint8)
            if t >= duration:
                return frame
            progress = t / duration
            scale = 1.6 - 0.6 * progress
            nW, nH = int(W * scale), int(H * scale)
            img = Image.fromarray(frame).resize((nW, nH), Image.BILINEAR)
            arr = np.array(img)
            x0, y0 = (nW - W) // 2, (nH - H) // 2
            return arr[y0:y0+H, x0:x0+W]
        
        new_clip_a = clip_a.transform(make_frame_a)
        new_clip_b = clip_b.transform(make_frame_b)
        return new_clip_a, new_clip_b

    def _glitch_cut(self, clip_b, duration: float = 0.083):
        def make_frame_b(get_frame, t):
            frame = get_frame(t)
            if frame.dtype != np.uint8:
                frame = np.clip(frame, 0, 255).astype(np.uint8)
            if t >= duration:
                return frame
            
            intensity = 1.0 - (t / duration)
            max_shift = 12
            shift = int(max_shift * intensity)
            
            if shift == 0:
                return frame
            
            r = frame[:, :, 0].copy()
            g = frame[:, :, 1].copy()
            b = frame[:, :, 2].copy()
            W = frame.shape[1]
            
            r_pad = np.pad(r, ((0,0),(shift,0)), mode='edge')[:, :W]
            b_pad = np.pad(b, ((0,0),(0,shift)), mode='edge')[:, shift:]
            
            return np.stack([r_pad, g, b_pad], axis=2)
        
        return clip_b.transform(make_frame_b)

    def apply_jump_cuts(self, clips: list) -> list:
        print(f"Aplicando Jump Cuts dinamicos con max {self.max_transitions} transiciones premium...")
        
        processed_clips = []
        for i, clip in enumerate(clips):
            processed = clip
            if i % 2 != 0 and clip.duration > 0.5:
                try:
                    processed = self._progressive_zoom(processed, self.zoom_factor)
                except Exception as e:
                    print(f"  Zoom fallo en clip {i+1}: {e}")
            processed_clips.append(processed)

        if len(processed_clips) < 3:
            return processed_clips

        num_cuts = len(processed_clips) - 1
        num_transitions = min(self.max_transitions, num_cuts)
        step = num_cuts // (num_transitions + 1)
        
        transition_indices = set()
        if step > 0:
            for i in range(1, num_transitions + 1):
                transition_indices.add(i * step)
                
        transition_types = ['whip_pan', 'smash_cut', 'glitch_cut']
        type_index = 0
        
        final_list = []
        for i in range(len(processed_clips)):
            if i > 0 and i in transition_indices:
                clip_a = final_list.pop()
                clip_b = processed_clips[i]
                
                t_type = transition_types[type_index % len(transition_types)]
                type_index += 1
                
                min_dur = 0.3
                
                try:
                    if t_type == 'whip_pan' and clip_a.duration > min_dur and clip_b.duration > min_dur:
                        print(f"  > Whip Pan entre clip {i} y {i+1}")
                        clip_a, clip_b = self._whip_pan(clip_a, clip_b, duration=0.25)
                        final_list.extend([clip_a, clip_b])
                        
                    elif t_type == 'smash_cut' and clip_a.duration > min_dur and clip_b.duration > min_dur:
                        print(f"  > Smash Cut entre clip {i} y {i+1}")
                        clip_a, clip_b = self._smash_cut(clip_a, clip_b, duration=0.10)
                        final_list.extend([clip_a, clip_b])
                        
                    elif t_type == 'glitch_cut':
                        print(f"  > Glitch Cut en clip {i+1}")
                        clip_b = self._glitch_cut(clip_b, duration=0.083)
                        final_list.extend([clip_a, clip_b])
                        
                    else:
                        final_list.extend([clip_a, clip_b])
                        
                except Exception as e:
                    print(f"Error aplicando transicion {t_type} en corte {i}: {e}")
                    final_list.extend([clip_a, clip_b])
            else:
                final_list.append(processed_clips[i])

        return final_list
