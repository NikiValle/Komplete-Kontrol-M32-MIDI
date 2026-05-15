class Color:
    def __init__(self, r=0, g=0, b=0):
        self.r = int(max(0, min(255, r)))
        self.g = int(max(0, min(255, g)))
        self.b = int(max(0, min(255, b)))

    @classmethod
    def from_rgb(cls, r, g, b):
        return cls(r, g, b)

    @classmethod
    def from_hex(cls, hex_str):
        hex_str = hex_str.lstrip('#')
        r, g, b = tuple(int(hex_str[i:i+2], 16) for i in (0, 2, 4))
        return cls(r, g, b)

    def to_bgr_int(self):
        """Il formato richiesto dall'SDK Razer."""
        return (self.b << 16) + (self.g << 8) + self.r

    # Colori statici pronti all'uso (Costanti)
    RED = property(lambda self: Color(255, 0, 0))
    GREEN = property(lambda self: Color(0, 255, 0))
    BLUE = property(lambda self: Color(0, 0, 255))