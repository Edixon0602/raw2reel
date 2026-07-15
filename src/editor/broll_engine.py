import os
import re
import random
from pathlib import Path
from moviepy import CompositeVideoClip, VideoFileClip, ImageClip

class BRollEngine:
    def __init__(self, brolls_dir: str = None):
        if brolls_dir:
            self.brolls_dir = Path(brolls_dir)
        else:
            self.assets_dir = Path(__file__).parent.parent.parent / "assets"
            self.brolls_dir = self.assets_dir / "brolls"
            os.makedirs(self.brolls_dir, exist_ok=True)
        
    def _get_brolls(self) -> list:
        brolls = []
        if not self.brolls_dir.exists():
            return brolls
        for file in os.listdir(self.brolls_dir):
            if file.lower().endswith(('.mp4', '.png', '.jpg', '.jpeg')):
                brolls.append(self.brolls_dir / file)
        return brolls

    def _keywords_from_filename(self, path: Path) -> list:
        """Extrae keywords del nombre del archivo (separa por _, -, espacio, mayúsculas)."""
        stem = path.stem.lower()
        # Separar por guiones bajos, guiones y camelCase
        words = re.split(r'[_\-\s]+', stem)
        # Filtrar palabras muy cortas (artículos, preposiciones, etc.)
        return [w for w in words if len(w) > 2]

    def _score_match(self, clip_text: str, broll_path: Path) -> int:
        """Cuenta cuántas keywords del nombre de archivo aparecen en el texto del clip."""
        if not clip_text:
            return 0
        text_lower = clip_text.lower()
        keywords = self._keywords_from_filename(broll_path)
        return sum(1 for kw in keywords if kw in text_lower)

    def _compose_broll(self, main_clip, broll_path: Path):
        """Coloca el B-roll sobre el clip principal, adaptando su tamaño."""
        ext = broll_path.suffix.lower()
        w, h = main_clip.size
        try:
            if ext == '.mp4':
                bclip = VideoFileClip(str(broll_path)).without_audio()
                duration = min(main_clip.duration, bclip.duration)
                bclip = bclip.subclipped(0, duration).resized(new_size=(w, h))
            else:
                bclip = ImageClip(str(broll_path))
                bclip = bclip.with_duration(main_clip.duration).resized(new_size=(w, h))
            return CompositeVideoClip([main_clip, bclip.with_start(0)])
        except Exception as e:
            print(f"  Error cargando broll {broll_path.name}: {e}")
            return main_clip

    def apply_brolls(self, clips: list, clip_texts: list = None) -> list:
        broll_files = self._get_brolls()
        if not broll_files:
            print(f"No se encontraron b-rolls en {self.brolls_dir}. Saltando paso.")
            return clips

        if clip_texts is None:
            clip_texts = [""] * len(clips)

        print(f"Insertando B-Rolls con contexto ({len(broll_files)} disponibles)...")
        
        available_brolls = list(broll_files)
        used = set()
        final_clips = []

        # --- PASO 1: Prioridad alta — match por keyword ---
        assignments = {}  # {clip_index: broll_path}
        for i, (clip, text) in enumerate(zip(clips, clip_texts)):
            if clip.duration < 2.0:
                continue
            best_score = 0
            best_broll = None
            for broll in available_brolls:
                if id(broll) in used:
                    continue
                score = self._score_match(text, broll)
                if score > best_score:
                    best_score = score
                    best_broll = broll
            if best_broll and best_score > 0:
                assignments[i] = best_broll
                used.add(id(best_broll))
                print(f"  > Clip {i+1}: B-roll '{best_broll.name}' insertado (match: {best_score} keywords)")

        # --- PASO 2: Prioridad baja — fallback aleatorio en clips largos sin B-roll ---
        remaining = [b for b in available_brolls if id(b) not in used]
        random.shuffle(remaining)
        for i, clip in enumerate(clips):
            if i in assignments:
                continue
            if clip.duration > 3.5 and random.random() < 0.2 and remaining:
                assignments[i] = remaining.pop()
                
        # --- Componer todos los clips ---
        for i, clip in enumerate(clips):
            if i in assignments:
                final_clips.append(self._compose_broll(clip, assignments[i]))
            else:
                final_clips.append(clip)

        return final_clips
