import os
from pathlib import Path
from moviepy import concatenate_videoclips
from .silence_remover import SilenceRemover
from .dynamic_editor import DynamicEditor
from .broll_engine import BRollEngine
from .take_filter import TakeFilter
from .color_grader import ColorGrader

class VideoProcessor:
    def __init__(
        self,
        silence_thresh=-40,
        silence_pad=0.15,
        min_silence=300,
        model_size="small",
        similarity_threshold=0.6,
        zoom_factor=1.15,
        max_transitions=3
    ):
        self.silence_remover = SilenceRemover(
            min_silence_len=min_silence,
            silence_thresh=silence_thresh,
            padding=silence_pad
        )
        self.dynamic_editor = DynamicEditor(
            zoom_factor=zoom_factor,
            max_transitions=max_transitions
        )
        self.broll_engine = BRollEngine()
        self.take_filter = TakeFilter(model_size=model_size)
        self.color_grader = ColorGrader()
        
        self.similarity_threshold = similarity_threshold
        
        self.output_dir = Path(__file__).parent.parent.parent / "output" / "edited"
        os.makedirs(self.output_dir, exist_ok=True)
        
    def process(self, input_video: str, brolls_dir: str = None):
        input_path = Path(input_video)
        if not input_path.exists():
            raise FileNotFoundError(f"No se encuentra {input_video}")
            
        output_name = f"{input_path.stem}_edited{input_path.suffix}"
        output_path = self.output_dir / output_name
        
        # 1. Cortar silencios → lista de clips
        clips = self.silence_remover.get_clips(str(input_path))
        
        # 2. Filtrar tomas repetidas + obtener transcripciones de cada clip bueno
        clips, clip_texts = self.take_filter.remove_bad_takes(
            clips,
            similarity_threshold=self.similarity_threshold
        )
        
        # 3. Insertar B-Rolls con contexto (usando transcripción para keyword matching)
        broll_engine = BRollEngine(brolls_dir) if brolls_dir else self.broll_engine
        clips = broll_engine.apply_brolls(clips, clip_texts)
        
        # 4. Jump cuts dinámicos: zoom progresivo + fades + flash cuts
        clips = self.dynamic_editor.apply_jump_cuts(clips)
        
        # 5. Color grade sutil al video completo
        print("Aplicando color grade...")
        clips = [self.color_grader.apply(c) for c in clips]
        
        # 6. Concatenar y renderizar
        print("Concatenando y renderizando video final...")
        final_video = concatenate_videoclips(clips)
        
        final_video.write_videofile(
            str(output_path),
            codec="libx264",
            audio_codec="aac",
            temp_audiofile="temp-audio.m4a",
            remove_temp=True
        )
        print("Renderizado completado exitosamente.")
        
        final_video.close()
        for c in clips:
            c.close()
            
        return str(output_path)
