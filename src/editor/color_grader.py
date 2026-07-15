import numpy as np

class ColorGrader:
    """
    Aplica un color grade sutil: aumenta contraste y saturación
    para que el video se vea más producido sin exagerar.
    """
    def __init__(self, contrast=1.15, saturation=1.1, brightness=0.0):
        self.contrast = contrast
        self.saturation = saturation
        self.brightness = brightness

    def _grade_frame(self, frame):
        """Aplica contraste, brillo y saturación a un frame numpy (H, W, 3)."""
        frame = frame.astype(np.float32)
        
        # Contraste y brillo: output = contrast * input + brightness_offset
        mid = 128.0
        frame = self.contrast * (frame - mid) + mid + self.brightness
        
        # Saturación: mezcla el frame con su versión en escala de grises
        gray = 0.299 * frame[:, :, 0] + 0.587 * frame[:, :, 1] + 0.114 * frame[:, :, 2]
        gray = gray[:, :, np.newaxis]  # Expandir dimensión para broadcast
        frame = self.saturation * frame + (1 - self.saturation) * gray
        
        # Clamp a [0, 255]
        frame = np.clip(frame, 0, 255).astype(np.uint8)
        return frame

    def apply(self, clip):
        """Retorna el clip con el filtro de color aplicado."""
        return clip.image_transform(self._grade_frame)
