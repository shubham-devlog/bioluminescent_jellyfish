"""Bioluminescence — 3D Deep-Sea Neon Jellyfish & Spores in Python.

100% procedural 3D ocean creature simulation: translucent electric-cyan &
magenta umbrella bell with pulsing hydro-propulsion wave mechanics, 6 ruffled
oral ribbons, 26 trailing filament tentacles lined with traveling nerve pulses,
and a 7.50s bioluminescent spore burst.

Run live interactive window:
    python bioluminescent_jellyfish.py [--size WxH]

Export verification snapshots:
    python bioluminescent_jellyfish.py --snapshot ./check_frames

Controls:
    Space   Pause / Resume
    R       Restart timeline from 0.0s
    C       Cycle bioluminescence spectra
    Esc/Q   Quit
"""

from __future__ import annotations

import argparse
import math
import os
import random
import time
from pathlib import Path

import numpy as np
import pygame
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 540, 960
FPS = 60
DURATION = 14.00

HOOK_END = 0.55
IDE_START = 0.55
IDE_END = 2.55
SWIM_START = 2.55
DROP_T = 7.50
QUOTE_START = 8.05
TITLE_START = 8.45

FONT_CONSOLA = r"C:\Windows\Fonts\consola.ttf"
FONT_CONSOLAB = r"C:\Windows\Fonts\consolab.ttf"
FONT_GEORGIAI = r"C:\Windows\Fonts\georgiai.ttf"
FONT_GEORGIAB = r"C:\Windows\Fonts\georgiab.ttf"

THEMES = [
    {
        "name": "Avatar Abyssal Cyan",
        "bg": (3, 5, 13),
        "bell_outer": (48, 226, 255),
        "bell_inner": (222, 74, 245),
        "oral": (255, 118, 212),
        "tentacle": (72, 186, 255),
        "spore_a": (68, 242, 255),
        "spore_b": (245, 96, 224),
        "title_fg": (196, 248, 255),
        "title_glow": (46, 212, 255),
        "quote_glow": (212, 68, 232),
    },
    {
        "name": "Golden Bioluminescence",
        "bg": (6, 5, 11),
        "bell_outer": (255, 198, 88),
        "bell_inner": (255, 86, 128),
        "oral": (255, 152, 92),
        "tentacle": (242, 168, 72),
        "spore_a": (255, 224, 118),
        "spore_b": (255, 92, 136),
        "title_fg": (255, 234, 184),
        "title_glow": (255, 168, 56),
        "quote_glow": (235, 76, 128),
    },
    {
        "name": "Emerald Deep Sea",
        "bg": (2, 7, 11),
        "bell_outer": (68, 248, 188),
        "bell_inner": (84, 158, 255),
        "oral": (146, 255, 214),
        "tentacle": (56, 206, 224),
        "spore_a": (92, 255, 204),
        "spore_b": (106, 178, 255),
        "title_fg": (212, 255, 238),
        "title_glow": (56, 236, 178),
        "quote_glow": (86, 156, 255),
    },
]

CODE_LINES = [
    ("# bioluminescent_jellyfish.py — 3D Reef", (118, 136, 164)),
    ("from abyss3d import BellMesh, Tentacles", (196, 148, 255)),
    ("", (200, 200, 200)),
    ("bell = BellMesh(ribs=32, pulse_hz=1.45)", (128, 224, 248)),
    ("arms = Tentacles(count=26, biolum=True)", (162, 232, 172)),
    ("bell.swim_upward(wave='sinusoidal')", (255, 198, 112)),
    ("bell.burst_spores(n=180, at=7.5)", (244, 112, 228)),
]


def clamp01(val: float) -> float:
    return 0.0 if val < 0.0 else (1.0 if val > 1.0 else val)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    u = clamp01((x - edge0) / max(1e-6, edge1 - edge0))
    return u * u * (3.0 - 2.0 * u)


def ease_out_cubic(u: float) -> float:
    u = clamp01(u)
    return 1.0 - (1.0 - u) ** 3


def lerp_rgb(c0: tuple[int, int, int], c1: tuple[int, int, int], u: float) -> tuple[int, int, int]:
    u = clamp01(u)
    return (
        int(round(c0[0] + (c1[0] - c0[0]) * u)),
        int(round(c0[1] + (c1[1] - c0[1]) * u)),
        int(round(c0[2] + (c1[2] - c0[2]) * u)),
    )


def load_pil_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    sz = max(10, int(round(size)))
    if Path(path).exists():
        return ImageFont.truetype(path, sz)
    return ImageFont.load_default()


def pil_to_rgb_surface(img: Image.Image) -> pygame.Surface:
    rgb = img.convert("RGB")
    return pygame.image.frombytes(rgb.tobytes(), rgb.size, "RGB")


def render_glow_text_surface(
    text: str,
    font_path: str,
    size: int,
    fg_rgb: tuple[int, int, int],
    glow_rgb: tuple[int, int, int],
    blur_radius: float = 8.5,
) -> pygame.Surface:
    font = load_pil_font(font_path, size)
    pad = max(14, int(round(blur_radius * 2.5)))
    dummy = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    bbox = ImageDraw.Draw(dummy).textbbox((0, 0), text, font=font)
    tw, th = max(1, bbox[2] - bbox[0]), max(1, bbox[3] - bbox[1])
    cw, ch = tw + pad * 2, th + pad * 2
    tx, ty = pad - bbox[0], pad - bbox[1]

    glow_l = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(glow_l).text((tx, ty), text, font=font, fill=(*glow_rgb, 240))
    glow_l = glow_l.filter(ImageFilter.GaussianBlur(blur_radius))

    fg_l = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(fg_l).text((tx, ty), text, font=font, fill=(*fg_rgb, 255))

    base = Image.new("RGBA", (cw, ch), (0, 0, 0, 255))
    comp = Image.alpha_composite(base, glow_l)
    comp = Image.alpha_composite(comp, fg_l)
    return pil_to_rgb_surface(comp)


def build_glow_pearl(sz: int, col: tuple[int, int, int]) -> pygame.Surface:
    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = sz * 0.5
    d.ellipse((c - sz * 0.36, c - sz * 0.36, c + sz * 0.36, c + sz * 0.36), fill=(*col, 140))
    im = im.filter(ImageFilter.GaussianBlur(max(1.2, sz * 0.14)))
    d = ImageDraw.Draw(im)
    d.ellipse((c - sz * 0.13, c - sz * 0.13, c + sz * 0.13, c + sz * 0.13), fill=(248, 255, 255, 245))
    base = Image.new("RGBA", (sz, sz), (0, 0, 0, 255))
    return pil_to_rgb_surface(Image.alpha_composite(base, im))


def build_ide_card_surface(scale: float) -> pygame.Surface:
    cw = int(round(472 * scale))
    ch = int(round(360 * scale))
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 255))
    draw = ImageDraw.Draw(canvas)

    draw.rounded_rectangle(
        (2, 2, cw - 3, ch - 3),
        radius=max(10, int(round(18 * scale))),
        fill=(11, 15, 26, 255),
        outline=(56, 138, 178, 255),
        width=max(2, int(round(1.6 * scale))),
    )
    hdr_h = int(round(44 * scale))
    draw.rounded_rectangle(
        (4, 4, cw - 5, hdr_h + int(round(10 * scale))),
        radius=max(8, int(round(16 * scale))),
        fill=(18, 23, 38, 255),
    )
    draw.rectangle((4, hdr_h - 4, cw - 5, hdr_h + int(round(10 * scale))), fill=(18, 23, 38, 255))
    draw.line((6, hdr_h + 4, cw - 7, hdr_h + 4), fill=(42, 56, 78, 255), width=max(1, int(round(scale))))

    dot_r = max(3, int(round(5.5 * scale)))
    dot_y = hdr_h // 2 + 1
    for i, col in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        dx = int(round((22 + i * 19) * scale))
        draw.ellipse((dx - dot_r, dot_y - dot_r, dx + dot_r, dot_y + dot_r), fill=col)

    f_tab = load_pil_font(FONT_CONSOLA, max(10, int(round(12 * scale))))
    draw.text((int(round(88 * scale)), int(round(15 * scale))), "bioluminescent_jellyfish.py", font=f_tab, fill=(192, 214, 232))

    bw = int(round(92 * scale))
    bh = int(round(26 * scale))
    bx = cw - bw - int(round(16 * scale))
    by = (hdr_h - bh) // 2 + 2
    draw.rounded_rectangle(
        (bx, by, bx + bw, by + bh),
        radius=bh // 2,
        fill=(18, 36, 48, 255),
        outline=(72, 232, 255, 255),
        width=max(1, int(round(1.5 * scale))),
    )
    f_btn = load_pil_font(FONT_CONSOLAB, max(10, int(round(11.5 * scale))))
    bbox = draw.textbbox((0, 0), "▶ Swim", font=f_btn)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((bx + (bw - tw) * 0.5 - bbox[0], by + (bh - th) * 0.5 - bbox[1]), "▶ Swim", font=f_btn, fill=(208, 252, 255))

    f_stat = load_pil_font(FONT_CONSOLA, max(9, int(round(10.5 * scale))))
    draw.text(
        (int(round(20 * scale)), ch - int(round(32 * scale))),
        "> Ready  ·  3D Bioluminescent Mesh · 180 Spores",
        font=f_stat,
        fill=(146, 174, 198),
    )
    return pil_to_rgb_surface(canvas)


class JellyfishEngine:
    """3D translucent parametric jellyfish + nerve pulse tentacles + spores."""

    def __init__(self, width: int = W, height: int = H, theme_idx: int = 0) -> None:
        self.w = int(width)
        self.h = int(height)
        self.scale = self.w / 540.0
        self.theme_idx = theme_idx % len(THEMES)

        pygame.font.init()
        self.mono_font = pygame.font.Font(
            FONT_CONSOLAB if Path(FONT_CONSOLAB).exists() else None,
            max(12, int(round(14 * self.scale))),
        )

        self._init_anatomy()
        self._init_theme_assets()
        self.ide_card = build_ide_card_surface(self.scale)
        self.ide_pos = ((self.w - self.ide_card.get_width()) // 2, int(round(self.h * 0.255)))

    def _init_anatomy(self) -> None:
        rng = random.Random(3009)
        self.n_ribs = 32
        self.n_rings = 16
        self.n_tentacles = 26
        self.tentacle_phases = [rng.uniform(0.0, math.tau) for _ in range(self.n_tentacles)]
        self.tentacle_lens = [rng.uniform(0.82, 1.18) for _ in range(self.n_tentacles)]
        self.tentacle_rads = [rng.uniform(0.62, 1.00) for _ in range(self.n_tentacles)]

        # 180 floating & bursting bioluminescent plankton spores
        self.spores = []
        for _ in range(180):
            ang = rng.uniform(0.0, math.tau)
            dist = rng.uniform(0.05, 0.48) * self.w
            y0 = rng.uniform(0.15, 0.85) * self.h
            x0 = self.w * 0.5 + math.cos(ang) * dist
            vx = math.cos(ang) * rng.uniform(14.0, 58.0) * self.scale
            vy = -rng.uniform(12.0, 46.0) * self.scale
            sz_i = rng.choice([0, 0, 1, 1, 2])
            ph = rng.uniform(0.0, math.tau)
            is_b = rng.random() < 0.42
            self.spores.append((x0, y0, vx, vy, sz_i, ph, is_b))

    def _init_theme_assets(self) -> None:
        th = THEMES[self.theme_idx]
        self.spore_a = [build_glow_pearl(max(12, int(round(s * self.scale))), th["spore_a"]) for s in (12, 18, 26)]
        self.spore_b = [build_glow_pearl(max(12, int(round(s * self.scale))), th["spore_b"]) for s in (12, 18, 26)]

        # Soft radial abyssal halo beneath umbrella bell
        h_sz = int(round(360 * self.scale))
        im = Image.new("RGBA", (h_sz, h_sz), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = h_sz * 0.5
        d.ellipse((c - h_sz * 0.38, c - h_sz * 0.34, c + h_sz * 0.38, c + h_sz * 0.34), fill=(*th["bell_inner"], 52))
        d.ellipse((c - h_sz * 0.24, c - h_sz * 0.22, c + h_sz * 0.24, c + h_sz * 0.22), fill=(*th["bell_outer"], 68))
        im = im.filter(ImageFilter.GaussianBlur(max(14, int(round(36 * self.scale)))))
        base = Image.new("RGBA", (h_sz, h_sz), (0, 0, 0, 255))
        self.aura_surf = pil_to_rgb_surface(Image.alpha_composite(base, im))

        self.badge_surf = render_glow_text_surface(
            "A B Y S S A L   P U L S E",
            FONT_GEORGIAB,
            int(round(16 * self.scale)),
            th["title_fg"],
            th["title_glow"],
            blur_radius=7.5 * self.scale,
        )
        self.quote_surf = render_glow_text_surface(
            '"Even in the deepest dark, she learned to glow."',
            FONT_GEORGIAI,
            int(round(15 * self.scale)),
            (238, 244, 252),
            th["quote_glow"],
            blur_radius=5.5 * self.scale,
        )
        self.title_surf = render_glow_text_surface(
            "B I O L U M I N E S C E N C E",
            FONT_GEORGIAB,
            int(round(20 * self.scale)),
            th["title_fg"],
            th["title_glow"],
            blur_radius=9.5 * self.scale,
        )

    def set_theme(self, idx: int) -> None:
        self.theme_idx = idx % len(THEMES)
        self._init_theme_assets()

    def _project(self, x: float, y: float, z: float, jcx: float, jcy: float, yaw: float, pitch: float) -> tuple[float, float, float]:
        """Project 3D point rotated by (yaw, pitch) onto 2D screen."""
        cy, sy = math.cos(yaw), math.sin(yaw)
        x1 = x * cy + z * sy
        z1 = -x * sy + z * cy
        cp, sp = math.cos(pitch), math.sin(pitch)
        y2 = y * cp - z1 * sp
        z2 = y * sp + z1 * cp

        fov = 680.0 * self.scale
        p = fov / max(150.0 * self.scale, fov + z2)
        return jcx + x1 * p, jcy + y2 * p, z2

    def _draw_jellyfish(self, surf: pygame.Surface, cur_t: float, alpha_u: float, surge_u: float) -> None:
        """Render 3D translucent glowing bell, inner core, ruffled oral ribbons & 26 tentacles."""
        if alpha_u <= 0.02:
            return
        th = THEMES[self.theme_idx]

        # Graceful swimming elevation + rhythmic propulsion bob
        swim_u = ease_out_cubic(clamp01((cur_t - SWIM_START) / 2.2)) if cur_t < 100 else 1.0
        pulse_phase = cur_t * 3.1
        bob_y = math.sin(pulse_phase - 0.6) * 14.0 * self.scale
        jcx = self.w * 0.5 + math.sin(cur_t * 0.75) * 14.0 * self.scale
        jcy = self.h * (0.58 - 0.24 * swim_u) + bob_y

        yaw = cur_t * 0.35
        pitch = 0.28 + 0.08 * math.sin(cur_t * 0.9)

        # Ambient abyssal glow behind bell
        aura_cp = self.aura_surf.copy()
        aura_cp.set_alpha(int(round(clamp01(alpha_u * (0.65 + 0.55 * surge_u)) * 255)))
        surf.blit(
            aura_cp,
            (int(round(jcx - aura_cp.get_width() * 0.5)), int(round(jcy - 45 * self.scale - aura_cp.get_height() * 0.5))),
            special_flags=pygame.BLEND_RGB_ADD,
        )

        # 1. Translucent 3D Dome Mesh (vertical meridian ribs + horizontal latitude rings)
        bell_r = 122.0 * self.scale
        bell_h = 92.0 * self.scale
        grid_pts: list[list[tuple[float, float, float]]] = []
        for i_ring in range(self.n_rings):
            v = i_ring / float(self.n_rings - 1)  # 0 at apex -> 1 at scalloped rim
            # Contracting swimming squeeze stronger toward rim v=1
            squeeze = 1.0 + 0.17 * math.sin(pulse_phase - v * 2.4) * (v ** 1.2)
            rad_v = bell_r * math.sin(v * math.pi * 0.52) * squeeze
            yv = -bell_h * (math.cos(v * math.pi * 0.52) - 0.28)
            row = []
            for j_rib in range(self.n_ribs):
                phi = (j_rib / float(self.n_ribs)) * math.tau
                scallop = (1.0 + 0.045 * math.sin(phi * 8.0) * (v ** 2.2))
                x3 = rad_v * scallop * math.cos(phi)
                z3 = rad_v * scallop * math.sin(phi)
                y3 = yv + 4.0 * self.scale * math.sin(phi * 8.0) * (v ** 3.0)
                row.append(self._project(x3, y3, z3, jcx, jcy, yaw, pitch))
            grid_pts.append(row)

        # Draw inner pulsing bioluminescent gonad heart crown inside upper bell
        core_r = 42.0 * self.scale
        for lobe in range(4):
            a_lobe = lobe * math.pi * 0.5 + yaw
            c_pts = []
            for k in range(28):
                u = (k / 27.0) * math.tau
                lx = core_r * (0.45 * math.cos(a_lobe) + 0.26 * math.cos(u + cur_t))
                lz = core_r * (0.45 * math.sin(a_lobe) + 0.26 * math.sin(u + cur_t))
                ly = -bell_h * 0.32 + 12.0 * self.scale * math.sin(u * 2.0 + pulse_phase)
                sx, sy, _ = self._project(lx, ly, lz, jcx, jcy, 0.0, pitch)
                c_pts.append((sx, sy))
            ic = tuple(int(c * alpha_u * (0.65 + 0.35 * surge_u)) for c in th["bell_inner"])
            pygame.draw.lines(surf, ic, True, c_pts, max(1, int(round(2.0 * self.scale))))

        # Draw bell ribs & rings sorted smoothly with depth illumination
        for i_ring in range(1, self.n_rings):
            v = i_ring / float(self.n_rings - 1)
            rim_boost = 0.55 + 0.65 * (v ** 2.5) + 0.55 * surge_u
            ring_pts = [(p[0], p[1]) for p in grid_pts[i_ring]]
            rc = lerp_rgb(th["bell_inner"], th["bell_outer"], v)
            col = tuple(min(255, int(c * alpha_u * 0.42 * rim_boost)) for c in rc)
            w_line = max(1, int(round((2.2 if i_ring == self.n_rings - 1 else 1.1) * self.scale)))
            pygame.draw.lines(surf, col, True, ring_pts, w_line)

        for j_rib in range(self.n_ribs):
            rib_pts = [(grid_pts[i][j_rib][0], grid_pts[i][j_rib][1]) for i in range(self.n_rings)]
            avg_z = sum(grid_pts[i][j_rib][2] for i in range(self.n_rings)) / self.n_rings
            depth_b = 0.28 + 0.55 * clamp01((bell_r - avg_z) / (2.0 * bell_r))
            col = tuple(min(255, int(c * alpha_u * depth_b * (1.0 + 0.55 * surge_u))) for c in th["bell_outer"])
            pygame.draw.lines(surf, col, False, rib_pts, max(1, int(round(1.2 * self.scale))))

        # 2. 6 Ruffled Oral Arms descending gracefully below center
        for arm in range(6):
            phi0 = (arm / 6.0) * math.tau + 0.3
            arm_pts = []
            for k in range(26):
                u = k / 25.0
                r_off = (14.0 + 18.0 * u * math.sin(u * 9.0 - cur_t * 3.2 + arm)) * self.scale
                x3 = r_off * math.cos(phi0 + u * 1.4)
                z3 = r_off * math.sin(phi0 + u * 1.4)
                y3 = 18.0 * self.scale + u * 215.0 * self.scale
                sx, sy, _ = self._project(x3, y3, z3, jcx, jcy, yaw, pitch)
                arm_pts.append((sx, sy))
            oc = tuple(min(255, int(c * alpha_u * (0.65 + 0.40 * surge_u))) for c in th["oral"])
            pygame.draw.lines(surf, oc, False, arm_pts, max(1, int(round(2.4 * self.scale))))

        # 3. 26 Flowing Bioluminescent Tentacles with traveling light pulses
        for ti in range(self.n_tentacles):
            phi = (ti / float(self.n_tentacles)) * math.tau
            rad_mult = self.tentacle_rads[ti]
            t_len = 250.0 * self.scale * self.tentacle_lens[ti]
            ph = self.tentacle_phases[ti]
            squeeze_rim = 1.0 + 0.17 * math.sin(pulse_phase - 2.4)
            r_anchor = bell_r * rad_mult * 0.92 * squeeze_rim

            t_pts = []
            for s in range(20):
                u = s / 19.0
                wave = (14.0 + 24.0 * u) * self.scale * math.sin(u * 5.2 - cur_t * 2.6 + ph)
                ang = phi + 0.15 * u * math.sin(cur_t + ph)
                x3 = (r_anchor + wave * 0.55) * math.cos(ang)
                z3 = (r_anchor + wave * 0.55) * math.sin(ang) + wave * 0.25
                y3 = 20.0 * self.scale + u * t_len
                sx, sy, _ = self._project(x3, y3, z3, jcx, jcy, yaw, pitch)
                t_pts.append((sx, sy))

            tc = tuple(min(255, int(c * alpha_u * 0.52)) for c in th["tentacle"])
            pygame.draw.lines(surf, tc, False, t_pts, max(1, int(round(1.1 * self.scale))))

            # Traveling luminous nerve bead down each tentacle
            bead_u = (cur_t * 0.55 + ph * 0.16) % 1.0
            bi = min(len(t_pts) - 1, int(bead_u * (len(t_pts) - 1)))
            bx, by = t_pts[bi]
            sp = self.spore_b[0] if ti % 2 == 0 else self.spore_a[0]
            ba = int(round(alpha_u * (1.0 - 0.5 * bead_u) * 210))
            if ba > 10:
                sp.set_alpha(ba)
                surf.blit(sp, (int(round(bx - sp.get_width() * 0.5)), int(round(by - sp.get_height() * 0.5))), special_flags=pygame.BLEND_RGB_ADD)
                sp.set_alpha(None)

    def _render_ide_phase(self, surf: pygame.Surface, cur_t: float) -> None:
        ix, iy = self.ide_pos
        card = self.ide_card.copy()

        type_u = clamp01((cur_t - IDE_START) / 1.45)
        total_chars = sum(max(1, len(line)) for line, _ in CODE_LINES)
        chars_left = int(round(type_u * total_chars))

        y_off = int(round(68 * self.scale))
        x_pad = int(round(22 * self.scale))
        lh = int(round(32 * self.scale))
        code_pf = pygame.font.Font(FONT_CONSOLA if Path(FONT_CONSOLA).exists() else None, max(11, int(round(12.2 * self.scale))))

        for idx, (text, col) in enumerate(CODE_LINES):
            if chars_left <= 0:
                break
            take = min(len(text), chars_left)
            chars_left -= max(1, len(text))
            sub = text[:take]
            if sub:
                card.blit(code_pf.render(sub, True, col), (x_pad, y_off + idx * lh))
            if take < len(text) and int(cur_t * 6) % 2 == 0:
                tw = code_pf.size(sub)[0]
                pygame.draw.rect(card, (72, 232, 255), (x_pad + tw + 2, y_off + idx * lh + 2, max(2, int(round(2 * self.scale))), int(round(15 * self.scale))))
                break

        if cur_t >= 1.75:
            cu = ease_out_cubic(clamp01((cur_t - 1.75) / 0.45))
            cx0, cy0 = 210 * self.scale, 260 * self.scale
            cx1, cy1 = card.get_width() - 60 * self.scale, 24 * self.scale
            mx, my = cx0 + (cx1 - cx0) * cu, cy0 + (cy1 - cy0) * cu
            cs = 0.82 if 2.20 <= cur_t <= 2.34 else 1.0
            pts = [
                (mx, my),
                (mx, my + int(round(16 * self.scale * cs))),
                (mx + int(round(4.5 * self.scale * cs)), my + int(round(12.5 * self.scale * cs))),
                (mx + int(round(11 * self.scale * cs)), my + int(round(11.5 * self.scale * cs))),
            ]
            pygame.draw.polygon(card, (248, 244, 236), pts)
            pygame.draw.polygon(card, (18, 18, 28), pts, max(1, int(round(self.scale))))
            if cur_t >= 2.22:
                pr = int(round((cur_t - 2.22) * 160 * self.scale))
                if 2 < pr < int(round(46 * self.scale)):
                    pygame.draw.circle(card, (72, 232, 255), (int(cx1), int(cy1)), pr, max(1, int(round(1.5 * self.scale))))

        alpha_u = 1.0 - smoothstep(2.28, IDE_END, cur_t)
        if alpha_u > 0.02:
            card.set_alpha(int(round(alpha_u * 255)))
            surf.blit(card, (ix, iy))

    def _draw_spores(self, surf: pygame.Surface, cur_t: float, burst_u: float) -> None:
        if burst_u <= 0.02:
            return
        dt_s = max(0.0, cur_t - DROP_T) if cur_t >= DROP_T else cur_t
        for x0, y0, vx, vy, sz_i, ph, is_b in self.spores:
            px = (x0 + vx * dt_s + math.sin(cur_t * 2.1 + ph) * 12.0 * self.scale) % self.w
            py = (y0 + vy * dt_s) % (self.h * 0.84) + 0.06 * self.h
            tw = 0.45 + 0.55 * math.sin(cur_t * 3.4 + ph)
            sp = self.spore_b[sz_i] if is_b else self.spore_a[sz_i]
            ba = int(round(burst_u * tw * 225))
            if ba <= 6:
                continue
            sp.set_alpha(ba)
            surf.blit(sp, (int(round(px - sp.get_width() * 0.5)), int(round(py - sp.get_height() * 0.5))), special_flags=pygame.BLEND_RGB_ADD)
            sp.set_alpha(None)

    def render_frame(self, surf: pygame.Surface, cur_t: float) -> None:
        t = cur_t % DURATION
        th = THEMES[self.theme_idx]
        surf.fill(th["bg"])

        # 1. Opening 0.55s visual hook flash
        if t < HOOK_END:
            fade = 1.0 - smoothstep(0.32, HOOK_END, t)
            self._draw_jellyfish(surf, 10.5 + t, fade, 0.55)
            self._draw_spores(surf, 10.5 + t, fade * 0.75)
            tp = self.title_surf.copy()
            tp.set_alpha(int(round(fade * 240)))
            surf.blit(tp, ((self.w - tp.get_width()) // 2, int(round(self.h * 0.82))), special_flags=pygame.BLEND_RGB_ADD)

        # 2. IDE Card phase
        if IDE_START <= t <= IDE_END:
            self._render_ide_phase(surf, t)

        # 3. Main Deep-Sea Swim + 7.50s Bioluminescent Spore Burst
        if t >= 2.35:
            ja = smoothstep(2.35, 2.85, t)
            surge_u = math.exp(-2.8 * (t - DROP_T)) if t >= DROP_T else 0.0
            self._draw_jellyfish(surf, t, ja, surge_u)

            spore_u = smoothstep(DROP_T, DROP_T + 0.45, t) if t >= DROP_T else 0.14 * ja
            self._draw_spores(surf, t, spore_u)

            # Expanding neon pulse shockwave at 7.50s
            if DROP_T <= t <= DROP_T + 0.95:
                su = (t - DROP_T) / 0.95
                sr = int(round(self.w * (0.08 + 0.55 * ease_out_cubic(su))))
                sa = (1.0 - su) ** 1.3
                scol = tuple(int(c * sa) for c in th["bell_outer"])
                pygame.draw.circle(surf, scol, (int(round(self.w * 0.5)), int(round(self.h * 0.34))), sr, max(1, int(round(2.4 * self.scale * sa))))

            hdr_y = int(round(self.h * 0.10))
            if t < DROP_T + 0.15:
                hf = ja * (1.0 - smoothstep(DROP_T - 0.10, DROP_T + 0.15, t))
                if hf > 0.03:
                    lbl = "DEEP ABYSS  ·  3D MEDUSA MESH"
                    ts = self.mono_font.render(lbl, True, tuple(int(c * hf) for c in (198, 240, 255)))
                    surf.blit(ts, ((self.w - ts.get_width()) // 2, hdr_y - ts.get_height() // 2))

            if t >= DROP_T - 0.05:
                ba = smoothstep(DROP_T - 0.05, DROP_T + 0.40, t)
                bs = self.badge_surf.copy()
                bs.set_alpha(int(round(ba * 245)))
                surf.blit(bs, ((self.w - bs.get_width()) // 2, hdr_y - bs.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

        # 4. Quote & title cleanly below tentacle sweep (y=79.5% & 85.2%)
        if t >= QUOTE_START:
            qa = smoothstep(QUOTE_START, QUOTE_START + 0.65, t)
            qc = self.quote_surf.copy()
            qc.set_alpha(int(round(qa * 245)))
            surf.blit(qc, ((self.w - qc.get_width()) // 2, int(round(self.h * 0.79))), special_flags=pygame.BLEND_RGB_ADD)

        if t >= TITLE_START:
            ta = smoothstep(TITLE_START, TITLE_START + 0.65, t)
            tc = self.title_surf.copy()
            tc.set_alpha(int(round(ta * 255)))
            surf.blit(tc, ((self.w - tc.get_width()) // 2, int(round(self.h * 0.85))), special_flags=pygame.BLEND_RGB_ADD)


def parse_size(s: str) -> tuple[int, int]:
    parts = s.lower().split("x")
    return int(parts[0]), int(parts[1])


def run_snapshots(out_dir: Path, width: int, height: int) -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    out_dir.mkdir(parents=True, exist_ok=True)
    engine = JellyfishEngine(width=width, height=height)
    surf = pygame.Surface((width, height))

    times_s = [0.20, 1.80, 3.60, 5.60, 7.35, 7.80, 9.50, 11.50]
    thumbs: list[Image.Image] = []
    ms_list: list[float] = []

    for ts in times_s:
        t0 = time.perf_counter()
        engine.render_frame(surf, ts)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        ms_list.append(dt_ms)

        im = Image.frombytes("RGB", (width, height), pygame.image.tobytes(surf, "RGB"))
        fname = out_dir / f"frame_{ts:.2f}s.png"
        im.save(fname, "PNG")
        thumbs.append(im.resize((270, 480), Image.Resampling.LANCZOS))
        print(f"Snapshot t={ts:5.2f}s -> {fname.name} ({dt_ms:5.2f} ms)")

    sheet = Image.new("RGB", (270 * 4, 480 * 2), (10, 10, 16))
    for i, th_im in enumerate(thumbs):
        sheet.paste(th_im, ((i % 4) * 270, (i // 4) * 480))
    sheet_path = out_dir / "contact_sheet.png"
    sheet.save(sheet_path, "PNG")
    print(f"Saved contact sheet: {sheet_path} | Avg render: {sum(ms_list)/len(ms_list):.2f} ms (max {max(ms_list):.2f} ms)")
    pygame.quit()


def run_live_preview(width: int, height: int) -> None:
    pygame.init()
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("3. Bioluminescent 3D Jellyfish")
    engine = JellyfishEngine(width=width, height=height)
    clock = pygame.time.Clock()

    cur_t = 0.0
    paused = False
    running = True
    while running:
        dt = min(0.05, clock.tick(FPS) / 1000.0)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif ev.key == pygame.K_SPACE:
                    paused = not paused
                elif ev.key == pygame.K_r:
                    cur_t = 0.0
                elif ev.key == pygame.K_c:
                    engine.set_theme(engine.theme_idx + 1)

        if not paused:
            cur_t = (cur_t + dt) % DURATION
        engine.render_frame(screen, cur_t)
        pygame.display.flip()
    pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Bioluminescent 3D Jellyfish")
    parser.add_argument("--size", default=f"{W}x{H}", help="Window size WxH")
    parser.add_argument("--snapshot", type=Path, help="Output directory for diagnostic snapshots")
    args = parser.parse_args()
    width, height = parse_size(args.size)

    if args.snapshot:
        run_snapshots(args.snapshot, width, height)
    else:
        run_live_preview(width, height)


if __name__ == "__main__":
    main()
