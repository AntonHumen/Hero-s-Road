
DESIGN_W, DESIGN_H = 1920, 1080

FRAME_MARGIN_X = 0.015
FRAME_MARGIN_Y = 0.02
FRAME_FRAC_W = 1 - 2 * FRAME_MARGIN_X
FRAME_FRAC_H = 1 - 2 * FRAME_MARGIN_Y
FRAME_DESIGN_LEFT = 185
FRAME_DESIGN_RIGHT = 1735

PANEL_DESIGN_W = 310
PANEL_DIVIDER_DESIGN_Y = 392


class Layout:
    def __init__(self, width, height):
        self.width = max(1, int(width))
        self.height = max(1, int(height))
        self.scale = min(self.width / DESIGN_W, self.height / DESIGN_H)

        fw = round(self.width * FRAME_FRAC_W)
        fh = round(self.height * FRAME_FRAC_H)
        fx = (self.width - fw) // 2
        fy = (self.height - fh) // 2
        self.frame = (fx, fy, fw, fh)
        self.panel = (fx, fy, self.px(PANEL_DESIGN_W), fh)
        self.line = max(2, round(3 * self.scale))


    def px(self, value):
        return max(1, round(value * self.scale))

    def pt(self, x, y, anchor="center"):
        s = self.scale
        fx, _, fw, _ = self.frame
        if anchor == "left":
            px = fx + (x - FRAME_DESIGN_LEFT) * s
        elif anchor == "right":
            px = fx + fw - (FRAME_DESIGN_RIGHT - x) * s
        else:
            px = self.width / 2 + (x - DESIGN_W / 2) * s
        py = self.height / 2 + (y - DESIGN_H / 2) * s
        return round(px), round(py)

    def rect(self, x, y, w, h, anchor="center"):
        px, py = self.pt(x, y, anchor)
        return px, py, self.px(w), self.px(h)

    @property
    def viewport(self):
        fx, fy, fw, fh = self.frame
        pw = self.panel[2]
        return fx + pw, fy, fw - pw, fh

    @property
    def center(self):
        return self.width // 2, self.height // 2

    @property
    def divider_y(self):
        return self.pt(0, PANEL_DIVIDER_DESIGN_Y)[1]
