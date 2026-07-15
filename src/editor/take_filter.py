import os
import difflib
import re

try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None

class TakeFilter:
    def __init__(self, model_size="small", compute_type="int8"):
        if WhisperModel is None:
            raise ImportError("faster-whisper no está instalado. Ejecuta: pip install faster-whisper")
        print(f"Cargando modelo de IA para análisis de audio ({model_size})...")
        self.model = WhisperModel(model_size, device="cpu", compute_type=compute_type)
        self.full_audio_segments = []

    def transcribe_full_audio(self, audio_path: str):
        """Transcribe el audio completo una sola vez, guardando timestamps por palabra."""
        print(f"Transcribiendo audio completo de {audio_path}...")
        segments, _ = self.model.transcribe(
            audio_path,
            beam_size=1,
            word_timestamps=True
        )
        self.full_audio_segments = []
        for segment in segments:
            for word in segment.words:
                self.full_audio_segments.append({
                    "text": word.word.strip(),
                    "start": word.start,
                    "end": word.end
                })
        print(f"Transcripción completa. Se encontraron {len(self.full_audio_segments)} palabras.")

    def _get_text_for_clip(self, clip_start: float, clip_end: float) -> str:
        """Extrae el texto de las palabras que caen dentro del rango del clip."""
        words = []
        for w in self.full_audio_segments:
            # Tolerancia de 0.1s en los bordes
            if w["start"] >= clip_start - 0.1 and w["start"] <= clip_end + 0.1:
                words.append(w["text"])
        return " ".join(words).strip()

    def _calculate_word_overlap(self, text_a: str, text_b: str) -> float:
        words_a = [w for w in re.findall(r'\b\w+\b', text_a.lower()) if len(w) > 2]
        words_b = [w for w in re.findall(r'\b\w+\b', text_b.lower()) if len(w) > 2]
        
        if not words_a or not words_b:
            return 0.0
            
        matcher = difflib.SequenceMatcher(None, words_a, words_b)
        return matcher.ratio()

    # Eliminada la funcion _is_filler_take por ser demasiado agresiva

    def remove_bad_takes(self, clips: list, original_durations: list, similarity_threshold: float = 0.75):
        """
        original_durations: list of tuples (clip_start_in_original, clip_end_in_original)
        """
        print(f"Analizando {len(clips)} tomas con IA para detectar repeticiones...")
        if not clips or not self.full_audio_segments:
            return clips, [""] * len(clips)
            
        texts = []
        for i, (clip_start, clip_end) in enumerate(original_durations):
            text = self._get_text_for_clip(clip_start, clip_end)
            texts.append(text)
            
        bad_takes = set()
        lookahead = 4
        
        i = 0
        while i < len(clips):
            if i in bad_takes:
                i += 1
                continue
                
            text_a = texts[i].lower().strip()
            clip_dur = original_durations[i][1] - original_durations[i][0]
            
            # Protección de clips (>4s)
            if clip_dur > 4.0:
                i += 1
                continue

            if len(text_a) < 2:
                print(f"Toma {i+1} descartada por no contener texto reconocible.")
                bad_takes.add(i)
                i += 1
                continue
                
            for j in range(i + 1, min(i + 1 + lookahead, len(clips))):
                clip_j_dur = original_durations[j][1] - original_durations[j][0]
                if clip_j_dur > 4.0:
                    continue # No comparar contra clips que seguro son buenos

                text_b = texts[j].lower().strip()
                if len(text_b) < 2:
                    continue
                    
                overlap = self._calculate_word_overlap(text_a, text_b)
                
                if overlap >= similarity_threshold:
                    print(f"Toma {i+1} coincide con Toma {j+1} (Overlap: {overlap:.2f}). Descartando intento fallido.")
                    for k in range(i, j):
                        bad_takes.add(k)
                    break
            i += 1
                
        filtered_clips = []
        filtered_texts = []
        for i, clip in enumerate(clips):
            if i not in bad_takes:
                filtered_clips.append(clip)
                filtered_texts.append(texts[i])
            else:
                pass # No hacer clip.close() porque comparten el mismo archivo base y corrompe los demas
                
        print(f"Se eliminaron {len(bad_takes)} tomas fallidas. Quedan {len(filtered_clips)} clips.")
        return filtered_clips, filtered_texts
