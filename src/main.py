import typer
from rich.console import Console
from editor.video_processor import VideoProcessor

app = typer.Typer(help="CG Automation - Creador de Contenido Automático (Edición)")
console = Console()

@app.callback()
def callback():
    """CG Automation - Creador de Contenido Automático (Edición)"""
    pass

@app.command()
def edit(
    video_path: str = typer.Argument(..., help="Ruta al video crudo"),
    brolls: str = typer.Option(None, help="Ruta opcional a la carpeta con B-Rolls"),
    silence_thresh: int = typer.Option(-40, help="Umbral de silencio en dBFS"),
    silence_pad: float = typer.Option(0.15, help="Padding en segundos para silencios"),
    min_silence: int = typer.Option(300, help="Duración mínima de silencio en ms"),
    model: str = typer.Option("small", help="Tamaño del modelo Whisper"),
    similarity: float = typer.Option(0.6, help="Umbral de similitud para tomas falsas"),
    zoom: float = typer.Option(1.15, help="Factor de zoom progresivo"),
    max_transitions: int = typer.Option(3, help="Máximo de transiciones cinéticas")
):
    """Corta los silencios, elimina tomas falsas, inserta B-rolls y aplica transiciones cinéticas."""
    console.print(f"[bold cyan]Iniciando procesamiento de {video_path}[/bold cyan]")
    
    try:
        processor = VideoProcessor(
            silence_thresh=silence_thresh,
            silence_pad=silence_pad,
            min_silence=min_silence,
            model_size=model,
            similarity_threshold=similarity,
            zoom_factor=zoom,
            max_transitions=max_transitions
        )
        
        out_path = processor.process(video_path, brolls)
        console.print(f"[bold green]¡Video final listo![/bold green] Guardado en: {out_path}")
        
    except Exception as e:
        console.print(f"[bold red]Error al procesar el video:[/bold red] {str(e)}")

if __name__ == "__main__":
    app()
