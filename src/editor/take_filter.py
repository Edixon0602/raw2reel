import os
import difflib
from moviepy import VideoFileClip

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

    def _transcribe_clip(self, clip: VideoFileClip) -> str:
        temp_audio = "temp_filter_audio.wav"
        if clip.audio is None:
            return ""
            
        clip.audio.write_audiofile(temp_audio, logger=None)
        
        # Transcribir usando faster-whisper
        segments, info = self.model.transcribe(temp_audio, beam_size=1)
        text = " ".join([segment.text for segment in segments]).strip()
        
        if os.path.exists(temp_audio):
            os.remove(temp_audio)
            
        return text

    def _calculate_word_overlap(self, text_a: str, text_b: str) -> float:
        import re
        words_a = [w for w in re.findall(r'\b\w+\b', text_a.lower()) if len(w) > 2]
        words_b = [w for w in re.findall(r'\b\w+\b', text_b.lower()) if len(w) > 2]
        
        if not words_a:
            return 0.0
            
        match_count = sum(1 for w in words_a if w in words_b)
        return match_count / len(words_a)

    def _is_filler_take(self, text: str) -> bool:
        FILLERS = {
            'eh', 'este', 'em', 'mm', 'hmm', 'bueno', 'pues', 'o', 'a', 'y',
            'mira', 'oye', 'osea', 'o sea', 'es decir', 'o sea que',
            'básicamente', 'literalmente', 'tipo', 'como que', 'o no',
            'verdad', 'no sé', 'digamos', 'claro que', 'y bueno', 'bueno mira'
        }
        import re
        words = [w for w in re.findall(r'\b\w+\b', text.lower()) if len(w) > 1]
        
        substance_words = [w for w in words if w not in FILLERS]
        if len(substance_words) <= 3 and len(words) > 0:
            return True
        return False

    def remove_bad_takes(self, clips: list, similarity_threshold: float = 0.6):
        """
        Returns a tuple: (filtered_clips, clip_texts)
        """
        print(f"Analizando {len(clips)} tomas con IA para detectar repeticiones...")
        if not clips or len(clips) == 1:
            text = self._transcribe_clip(clips[0]) if clips else ""
            return clips, [text]
            
        texts = []
        for i, clip in enumerate(clips):
            print(f"  > Escuchando toma {i+1}/{len(clips)}...")
            text = self._transcribe_clip(clip)
            texts.append(text)
            
        bad_takes = set()
        lookahead = 4
        
        i = 0
        while i < len(clips):
            if i in bad_takes:
                i += 1
                continue
                
            text_a = texts[i].lower().strip()
            if len(text_a) < 5 or self._is_filler_take(text_a):
                print(f"Toma {i+1} descartada por ser muletilla o muy corta.")
                bad_takes.add(i)
                i += 1
                continue
                
            for j in range(i + 1, min(i + 1 + lookahead, len(clips))):
                text_b = texts[j].lower().strip()
                if len(text_b) < 5:
                    continue
                    
                overlap_ab = self._calculate_word_overlap(text_a, text_b)
                overlap_ba = self._calculate_word_overlap(text_b, text_a)
                
                if overlap_ab >= 0.6 or overlap_ba >= 0.8:
                    print(f"Toma {i+1} coincide con Toma {j+1} (Overlap AB: {overlap_ab:.2f}, BA: {overlap_ba:.2f}). Descartando intento fallido.")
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
                clip.close()
                
        print(f"Se eliminaron {len(bad_takes)} tomas fallidas. Quedan {len(filtered_clips)} clips.")
        return filtered_clips, filtered_texts
