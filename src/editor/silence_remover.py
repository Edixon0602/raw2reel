import os
from pydub import AudioSegment
from pydub.silence import detect_nonsilent
from moviepy import VideoFileClip, concatenate_videoclips

class SilenceRemover:
    def __init__(self, min_silence_len=300, silence_thresh=-40, padding=0.15):
        self.min_silence_len = min_silence_len
        self.silence_thresh = silence_thresh
        self.padding = padding

    def get_clips(self, input_path: str) -> tuple[list, list]:
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"El video {input_path} no existe.")
            
        print(f"Detectando silencios en {input_path} (umbral: {self.silence_thresh}dBFS)")
        
        video = VideoFileClip(input_path)
        
        temp_audio = "temp_pydub_audio.wav"
        if video.audio is not None:
            video.audio.write_audiofile(temp_audio, logger=None)
            audio = AudioSegment.from_wav(temp_audio)
            os.remove(temp_audio)
        else:
            print("El video no tiene audio. Devolviendo el video entero.")
            return [video], [(0, video.duration)]
        
        # Encontrar intervalos con habla
        nonsilent_ranges = detect_nonsilent(
            audio,
            min_silence_len=self.min_silence_len,
            silence_thresh=self.silence_thresh,
            seek_step=1
        )
        
        video = VideoFileClip(input_path)
        
        if not nonsilent_ranges:
            print("No se encontró audio que supere el umbral. Revisa el silence_thresh.")
            return [video], [(0, video.duration)]

        # Convertir a segundos con padding
        speaking_intervals = []
        for start_ms, end_ms in nonsilent_ranges:
            start_s = max(0, (start_ms / 1000.0) - self.padding)
            end_s = (end_ms / 1000.0) + self.padding
            speaking_intervals.append((start_s, end_s))
            
        print(f"Se detectaron {len(speaking_intervals)} segmentos de voz.")
        
        clips = []
        for start, end in speaking_intervals:
            # Asegurar que el end no sobrepase la duración del video
            if end > video.duration:
                end = video.duration
            clips.append(video.subclipped(start, end))
            
        return clips, speaking_intervals
